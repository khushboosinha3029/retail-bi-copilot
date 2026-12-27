import unittest
from datetime import date
from pathlib import Path
import json, hashlib, os, sqlite3
from types import SimpleNamespace
from unittest.mock import patch
import pandas as pd
import numpy as np
from copilot.data import EXPECTED, clean, connect, demo_data, ROOT
from copilot.analytics import Scope, kpis, customers, leaderboard, weekly, trend
from copilot.assistant import answer, route, SUGGESTIONS, llm_route
from copilot.forecast import evaluate, predict, mae

class RetailTests(unittest.TestCase):
    def setUp(self):
        raw=pd.DataFrame([
            ("I1","10001","Alpha",2,"2024-01-01",10,100,"UK"),
            ("I1","10002","Beta",1,"2024-01-01",5,100,"UK"),
            ("I2","10001","Alpha",1,"2024-01-02",10,100,"UK"),
            ("C3","10001","Alpha",-1,"2024-01-03",10,100,"UK"),
            ("I4","10001","Alpha",1,"2024-01-04",10,None,"UK"),
            ("I5","10002","Beta",3,"2024-01-03",5,101,"France"),
            ("I6","10002","Beta",0,"2024-01-03",5,101,"France"),
            ("BAD","10002","Beta",2,"invalid",5,101,"France"),
        ],columns=EXPECTED)
        self.frame,self.audit=clean(raw)
        self.db=connect(self.frame)
        self.scope=Scope("2024-01-01","2024-01-07")
    def tearDown(self):
        self.db.close()
    def test_accounting_and_dedup_by_invoice(self):
        k,_=kpis(self.db,self.scope)
        self.assertEqual(k["gross_sales"],60)
        self.assertEqual(k["returns"],10)
        self.assertEqual(k["net_sales"],50)
        self.assertEqual(k["orders"],4)
        self.assertEqual(k["known_customers"],2)
        self.assertEqual(k["identified_orders"],3)
        self.assertEqual(k["aov"],15)
    def test_audit(self):
        self.assertEqual(self.audit["input_rows"],8)
        self.assertEqual(self.audit["excluded_rows"],2)
        self.assertEqual(self.audit["unknown_customer_rows"],1)
    def test_filters(self):
        k,_=kpis(self.db,Scope("2024-01-02","2024-01-03","UK"))
        self.assertEqual(k["net_sales"],0)
        self.assertEqual(k["orders"],1)
        empty,_=kpis(self.db,Scope("2024-01-01","2024-01-07","nonexistent"))
        self.assertEqual(empty["lines"],0)
        self.assertIsNone(empty["aov"])
        self.assertIsNone(empty["return_rate"])
    def test_read_only_and_parameterized(self):
        k,_=kpis(self.db,Scope("2024-01-01","2024-01-07","UK' OR 1=1 --"))
        self.assertEqual(k["lines"],0)
        with self.assertRaises(sqlite3.OperationalError):
            self.db.execute("DELETE FROM transactions")
    def test_customer_segments(self):
        f,_=customers(self.db,self.scope)
        self.assertEqual(len(f),2)
        self.assertEqual(f.loc[f.customer=="100","orders"].item(),2)
        self.assertEqual(f.loc[f.customer=="100","segment"].item(),"Active repeat (2)")
        self.assertEqual(f.loc[f.customer=="101","segment"].item(),"Active one-time")
    def test_leaderboard_and_trend(self):
        f,_=leaderboard(self.db,self.scope,"sku")
        self.assertEqual(f.iloc[0]["item"],"10001")
        self.assertEqual(f.net_sales.sum(),50)
        t,_=trend(self.db,self.scope)
        self.assertEqual(t.net_sales.sum(),50)
    def test_complete_weeks(self):
        w,_=weekly(self.db,self.scope)
        self.assertEqual(len(w),1)
        self.assertEqual(w.iloc[0],50)
        w,_=weekly(self.db,Scope("2024-01-02","2024-01-07"))
        self.assertEqual(len(w),0)
    def test_copilot_scope_and_grounding(self):
        r=answer(self.db,self.scope,"Summarize sales performance")
        self.assertIn("£50.00",r["answer"])
        self.assertIn("WHERE day BETWEEN ? AND ?",r["sql"])
        self.assertEqual(r["parameters"],self.scope.params)
        for q in ("predict profit","delete transactions","how many orders in France","revenue in January 2024","unrelated quack"):
            self.assertIsNone(answer(self.db,self.scope,q)["intent"])
        for q in SUGGESTIONS:
            self.assertIsNotNone(route(q)[0])
    def test_llm_allowlist(self):
        class MockResponses:
            def create(self,**kwargs):
                self.kwargs=kwargs
                return SimpleNamespace(output_text="DELETE FROM transactions")
        mock=MockResponses()
        with patch.dict(os.environ,{"OPENAI_MODEL":"test-model"}):
            self.assertIsNone(llm_route("what are total sales",SimpleNamespace(responses=mock)))
        self.assertEqual(mock.kwargs["input"],"what are total sales")
        self.assertFalse(mock.kwargs["store"])
    def test_empty_scope(self):
        empty=Scope("2024-01-01","2024-01-07","Neverland")
        self.assertIn("no transaction lines",answer(self.db,empty,"Summarize sales performance")["answer"])
    def test_short_forecast_refuses(self):
        w,_=weekly(self.db,self.scope)
        with self.assertRaises(ValueError):
            evaluate(w)

class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.week=pd.Series(np.linspace(1000,3000,36),index=pd.date_range("2024-01-07",periods=36,freq="W-SUN"))
    def test_selection_and_leakage(self):
        a=evaluate(self.week)
        changed=self.week.copy()
        changed.iloc[-4:]=50000
        b=evaluate(changed)
        self.assertEqual(a["model"],b["model"])
        self.assertEqual(a["validation_mae"],b["validation_mae"])
        np.testing.assert_array_equal(a["holdout_predicted"],b["holdout_predicted"])
        self.assertNotEqual(a["holdout_mae"],b["holdout_mae"])
    def test_forecast_dates(self):
        result=evaluate(self.week)
        self.assertEqual(result["future"].index[0],self.week.index[-1]+pd.Timedelta(days=7))
        self.assertEqual(len(result["future"]),4)
        self.assertAlmostEqual(result["holdout_mae"],0,places=7)
    def test_demo_reproducible(self):
        a=demo_data(7)
        b=demo_data(7)
        pd.testing.assert_frame_equal(a,b)

class SourceTests(unittest.TestCase):
    def test_bundled_data_integrity(self):
        audit=json.loads((ROOT/"data/audit.json").read_text())
        dest=ROOT/"data/online_retail_clean.csv.gz"
        self.assertEqual(hashlib.sha256(dest.read_bytes()).hexdigest(),audit["compressed_csv_sha256"])
        self.assertEqual(audit["input_rows"],541909)
        self.assertEqual(audit["kept_rows"]+audit["excluded_rows"],audit["input_rows"])

if __name__=="__main__":
    unittest.main()
