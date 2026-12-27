"""Reproducible data ingestion and auditable cleaning."""
from __future__ import annotations
from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]
PRODUCTS = [
    ("P01", "Organic cotton tote", 14.0), ("P02", "Ceramic mug", 11.5),
    ("P03", "Linen cushion cover", 24.0), ("P04", "Soy candle", 18.5),
    ("P05", "Reusable bottle", 22.0), ("P06", "Desk organizer", 16.0),
    ("P07", "Woven basket", 32.0), ("P08", "Gift wrap set", 8.0),
    ("P09", "Travel pouch", 19.0), ("P10", "Notebook", 9.0),
    ("P11", "Table runner", 27.0), ("P12", "Bamboo cutlery set", 12.0),
]
COUNTRIES = ["United Kingdom", "France", "Germany", "Netherlands", "Ireland"]

def demo_data(seed: int = 42) -> pd.DataFrame:
    """Fictional UK retailer with weekly seasonality, growth and returns."""
    rng = np.random.default_rng(seed)
    rows = []
    invoice = 0
    # Controlled customer heterogeneity: a minority of frequent shoppers.
    customers = np.arange(10001, 13001)
    weights = rng.pareto(2.2, len(customers)) + .7
    weights /= weights.sum()
    customer_country = rng.choice(COUNTRIES, len(customers), p=[.65,.13,.12,.06,.04])
    for i, day in enumerate(pd.date_range("2024-01-01", "2025-02-23", freq="D")):
        seasonal = 1.45 if day.month in (11,12) else 1
        weekday = .64 if day.dayofweek >= 5 else 1
        orders = rng.poisson((19 + i * .023) * seasonal * weekday)
        for _ in range(orders):
            invoice += 1
            ci = int(rng.choice(len(customers), p=weights))
            cust = int(customers[ci]) if rng.random() > .06 else None
            country = customer_country[ci]
            for j in rng.choice(len(PRODUCTS), size=int(rng.integers(1,5)), replace=False):
                sku, desc, price = PRODUCTS[int(j)]
                price = round(price * (.9 if rng.random() < .12 else 1), 2)
                qty = int(rng.integers(1,6))
                rows.append((f"D{invoice}", sku, desc, qty, day, price, cust, country))
                if rng.random() < .035 and day + pd.Timedelta(days=3) <= pd.Timestamp("2025-02-23"):
                    rows.append((f"C{invoice}-{sku}", sku, desc, -1, day + pd.Timedelta(days=3), price, cust, country))
    return pd.DataFrame(rows, columns=EXPECTED)

def read_source(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".xlsx":
        return pd.read_excel(path, engine="openpyxl")
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, low_memory=False)
    raise ValueError("Use a CSV or XLSX file in the UCI Online Retail schema.")

def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    missing = set(EXPECTED) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    f = raw[EXPECTED].copy()
    f["InvoiceDate"] = pd.to_datetime(f["InvoiceDate"], errors="coerce")
    f["Quantity"] = pd.to_numeric(f["Quantity"], errors="coerce")
    f["UnitPrice"] = pd.to_numeric(f["UnitPrice"], errors="coerce")
    for c in ["InvoiceNo", "StockCode", "Description", "Country", "CustomerID"]:
        f[c] = f[c].astype("string").str.strip()
    f["CustomerID"] = f["CustomerID"].str.replace(r"\.0$", "", regex=True).replace("", pd.NA)
    f["Description"] = f["Description"].fillna("Unknown product").replace("", "Unknown product")
    finite = np.isfinite(f["Quantity"]) & np.isfinite(f["UnitPrice"])
    valid = (f["InvoiceDate"].notna() & finite & (f["Quantity"] != 0) &
             (f["UnitPrice"] > 0) & f["InvoiceNo"].notna() & (f["InvoiceNo"] != "") &
             f["StockCode"].notna() & (f["StockCode"] != "") & f["Country"].notna() &
             (f["Country"] != "") &
             ~(f["InvoiceNo"].str.upper().str.startswith("C", na=False) & (f["Quantity"] > 0)))
    f = f.loc[valid.fillna(False)].copy()
    # Use integer minor currency units for reliable sums. Retain duplicate lines:
    # without a line-level identifier, identical rows may be legitimate.
    f["unit_price"] = f["UnitPrice"].astype(float)
    f["net_pence"] = (f["Quantity"] * f["unit_price"] * 100).round().astype("int64")
    f["day"] = f["InvoiceDate"].dt.strftime("%Y-%m-%d")
    f = f.rename(columns={"InvoiceNo":"invoice","StockCode":"sku","Description":"description",
        "Quantity":"quantity","CustomerID":"customer","Country":"country"})
    f = f[["invoice","sku","description","quantity","unit_price","customer","country","day","net_pence"]]
    if f.empty:
        raise ValueError("No usable transaction lines remained after cleaning.")
    audit = {"input_rows":len(raw), "kept_rows":len(f), "excluded_rows":len(raw)-len(f),
             "unknown_customer_rows":int(f.customer.isna().sum()),
             "retained_identical_rows":int(f.duplicated().sum())}
    return f, audit

def connect(frame: pd.DataFrame) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:", check_same_thread=False)
    frame.to_sql("transactions", db, index=False, if_exists="replace")
    for field in ("day","country","customer"):
        db.execute(f"CREATE INDEX idx_{field} ON transactions({field})")
    db.execute("PRAGMA query_only = ON")
    return db
