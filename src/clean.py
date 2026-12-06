"""Clean the raw Superstore export into analysis-ready tables.

The raw CSV is three spreadsheet tabs pasted into one file:
  1. Orders   - 9,994 order lines (Row ID 1..9994)
  2. People   - the regional manager for each region
  3. Returns  - order IDs that were returned (one line per returned item, so IDs repeat)
Tabs 2 and 3 sit underneath the orders, shifted into the first two columns.

Outputs (data/processed/):
  orders_clean.csv   order lines with typed dates, ship days, margin, manager and a returned flag
  returns.csv        unique returned order IDs
  people.csv         region -> manager
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "superstore.csv"
OUT = ROOT / "data" / "processed"


def split_tabs(raw: pd.DataFrame):
    first = raw["Row ID"].astype(str)
    people_start = first.eq("Person").idxmax()
    returns_start = first.eq("Returned").idxmax()

    orders = raw.loc[: people_start - 1].copy()
    people = raw.loc[people_start + 1 : returns_start - 1, ["Row ID", "Order ID"]]
    people.columns = ["Manager", "Region"]
    returns = raw.loc[returns_start + 1 :, ["Order ID"]].drop_duplicates()
    return orders, people.reset_index(drop=True), returns.reset_index(drop=True)


def clean(path: Path = RAW):
    raw = pd.read_csv(path, encoding="latin1", dtype=str)
    orders, people, returns = split_tabs(raw)

    orders["Row ID"] = orders["Row ID"].astype(int)
    for col in ["Sales", "Discount", "Profit"]:
        orders[col] = orders[col].astype(float)
    orders["Quantity"] = orders["Quantity"].astype(int)
    orders["Order Date"] = pd.to_datetime(orders["Order Date"], format="%m/%d/%Y")
    orders["Ship Date"] = pd.to_datetime(orders["Ship Date"], format="%m/%d/%Y")
    orders["Postal Code"] = orders["Postal Code"].str.replace(r"\.0$", "", regex=True).str.zfill(5)

    orders["Ship Days"] = (orders["Ship Date"] - orders["Order Date"]).dt.days
    orders["Margin"] = orders["Profit"] / orders["Sales"]
    orders["Returned"] = orders["Order ID"].isin(returns["Order ID"])
    orders = orders.merge(people, on="Region", how="left")

    # quality checks
    assert orders["Row ID"].is_unique, "duplicate order lines"
    assert orders.drop(columns=["Postal Code"]).notna().all().all(), "unexpected missing values"
    assert (orders["Ship Days"] >= 0).all(), "shipped before ordered"
    assert set(people["Region"]) == set(orders["Region"]), "region without a manager"

    print(f"raw lines {len(raw):,} -> orders {len(orders):,}, managers {len(people)}, "
          f"returned orders {len(returns):,} ({orders['Returned'].mean():.1%} of order lines)")
    return orders.sort_values("Order Date").reset_index(drop=True), people, returns


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    orders, people, returns = clean()
    orders.to_csv(OUT / "orders_clean.csv", index=False)
    people.to_csv(OUT / "people.csv", index=False)
    returns.to_csv(OUT / "returns.csv", index=False)
    print("saved data/processed/orders_clean.csv, people.csv, returns.csv")
