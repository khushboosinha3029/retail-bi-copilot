"""Parameterized SQL analytics. All monetary results are GBP."""
from dataclasses import dataclass
from datetime import date
import sqlite3
import pandas as pd

@dataclass(frozen=True)
class Scope:
    start: str
    end: str
    country: str = "All countries"

    def __post_init__(self):
        if date.fromisoformat(self.start) > date.fromisoformat(self.end):
            raise ValueError("Start date must precede end date.")

    @property
    def params(self):
        return (self.start, self.end) if self.country == "All countries" else (self.start, self.end, self.country)

    @property
    def where(self):
        return "day BETWEEN ? AND ?" + ("" if self.country == "All countries" else " AND country = ?")

    @property
    def label(self):
        return f"{self.start} to {self.end} · {self.country}"

def query(db, sql, scope):
    return pd.read_sql_query(sql, db, params=scope.params)

def kpis(db, s):
    sql = f"""SELECT COUNT(*) AS lines,
    COALESCE(SUM(CASE WHEN quantity > 0 THEN net_pence ELSE 0 END),0)/100.0 AS gross_sales,
    COALESCE(-SUM(CASE WHEN quantity < 0 THEN net_pence ELSE 0 END),0)/100.0 AS returns,
    COALESCE(SUM(net_pence),0)/100.0 AS net_sales,
    COUNT(DISTINCT CASE WHEN quantity > 0 THEN invoice END) AS orders,
    COUNT(DISTINCT CASE WHEN quantity > 0 THEN customer END) AS known_customers,
    COUNT(DISTINCT CASE WHEN quantity > 0 AND customer IS NOT NULL THEN invoice END) AS identified_orders
    FROM transactions WHERE {s.where}"""
    result = query(db,sql,s).iloc[0].to_dict()
    result["aov"] = result["gross_sales"]/result["orders"] if result["orders"] else None
    result["return_rate"] = result["returns"]/result["gross_sales"] if result["gross_sales"] else None
    return result, sql

def trend(db,s):
    sql = f"""SELECT substr(day,1,7) AS month, SUM(net_pence)/100.0 AS net_sales,
    SUM(CASE WHEN quantity > 0 THEN net_pence ELSE 0 END)/100.0 AS gross_sales
    FROM transactions WHERE {s.where} GROUP BY month ORDER BY month"""
    f = query(db,sql,s)
    months = pd.period_range(s.start,s.end,freq="M").astype(str)
    return f.set_index("month").reindex(months,fill_value=0).rename_axis("month").reset_index(), sql

def leaderboard(db,s,dimension="sku"):
    fields = {"sku":"sku AS item, MAX(description) AS description", "country":"country AS item"}
    if dimension not in fields:
        raise ValueError("Unsupported grouping.")
    merch = " AND (substr(sku,1,5) GLOB '[0-9][0-9][0-9][0-9][0-9]' OR sku GLOB 'P[0-9][0-9]')" if dimension == "sku" else ""
    sql = f"""SELECT {fields[dimension]}, SUM(net_pence)/100.0 AS net_sales,
      SUM(CASE WHEN quantity > 0 THEN quantity ELSE 0 END) AS units_sold,
      SUM(CASE WHEN quantity < 0 THEN -quantity ELSE 0 END) AS units_returned
      FROM transactions WHERE {s.where}{merch} GROUP BY {dimension}
      ORDER BY net_sales DESC, item ASC LIMIT 10"""
    return query(db,sql,s), sql

def customers(db,s):
    sql = f"""SELECT customer,
    MAX(CASE WHEN quantity > 0 THEN day END) AS last_purchase,
    COUNT(DISTINCT CASE WHEN quantity > 0 THEN invoice END) AS orders,
    SUM(net_pence)/100.0 AS net_sales FROM transactions
    WHERE {s.where} AND customer IS NOT NULL
    GROUP BY customer HAVING COUNT(DISTINCT CASE WHEN quantity > 0 THEN invoice END) > 0"""
    f = query(db,sql,s)
    f["recency_days"] = (pd.Timestamp(s.end)-pd.to_datetime(f.last_purchase)).dt.days
    def segment(r):
        if r.recency_days > 90:
            return "Inactive >90 days"
        if r.orders >= 3:
            return "Active repeat (3+)"
        if r.orders == 2:
            return "Active repeat (2)"
        return "Active one-time"
    f["segment"] = f.apply(segment,axis=1) if len(f) else pd.Series(dtype=str)
    return f, sql

def weekly(db,s):
    """Full Monday-Sunday calendar weeks only; no incomplete boundary weeks."""
    sql = f"""SELECT day, SUM(net_pence)/100.0 AS net_sales
    FROM transactions WHERE {s.where} GROUP BY day ORDER BY day"""
    days = pd.date_range(s.start,s.end,freq="D")
    observed = query(db,sql,s)
    series = observed.set_index(pd.to_datetime(observed.day))["net_sales"].reindex(days,fill_value=0)
    start = days[0] + pd.Timedelta(days=(7-days[0].weekday())%7)
    end = days[-1] - pd.Timedelta(days=(days[-1].weekday()+1)%7)
    if start > end:
        return pd.Series(dtype=float),sql
    return series.loc[start:end].resample("W-SUN").sum(),sql
