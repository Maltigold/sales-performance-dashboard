"""Reproduce every number quoted in the dashboard's key findings and the README.

Also loads the cleaned data into SQLite and runs sql/queries.sql, so the same
answers are shown two ways (pandas and SQL).
"""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data/processed/orders_clean.csv", parse_dates=["Order Date"])
df["Year"] = df["Order Date"].dt.year
lines = []
say = lines.append

yearly = df.groupby("Year")[["Sales", "Profit"]].sum()
g = yearly.loc[2018] / yearly.loc[2015] - 1
say(f"Sales growth 2015->2018: {g.Sales:.0%}; profit growth: {g.Profit:.0%}")
say(f"Overall margin: {df.Profit.sum() / df.Sales.sum():.1%} on ${df.Sales.sum():,.0f} sales")

band = pd.cut(df.Discount, [-0.01, 0, 0.2, 0.4, 1], labels=["none", "1-20%", "21-40%", ">40%"])
b = df.groupby(band, observed=True).agg(lines=("Sales", "size"), sales=("Sales", "sum"), profit=("Profit", "sum"))
b["margin"] = b.profit / b.sales
say("Margin by discount band:\n" + b.round(3).to_string())

sub = df.groupby("Sub-Category")["Profit"].sum().sort_values()
say("Loss-making sub-categories:\n" + sub[sub < 0].round(0).to_string())

ret = df.groupby("Region")["Returned"].mean().sort_values(ascending=False)
say("Return rate by region:\n" + ret.map("{:.1%}".format).to_string())

state = df.groupby("State")["Profit"].sum().sort_values()
say("Biggest loss-making states:\n" + state.head(4).round(0).to_string())

(ROOT / "reports").mkdir(exist_ok=True)
(ROOT / "reports/insights.txt").write_text("\n\n".join(lines) + "\n")
print("\n\n".join(lines))

# --- the same questions in SQL ---
con = sqlite3.connect(":memory:")
df.assign(**{"Order Date": df["Order Date"].dt.strftime("%Y-%m-%d")}).to_sql("orders", con, index=False)
for block in (ROOT / "sql/queries.sql").read_text().split(";"):
    q = block.strip()
    if not q:
        continue
    title = q.splitlines()[0].lstrip("- ")
    print(f"\n[SQL] {title}\n" + pd.read_sql(q, con).to_string(index=False))
