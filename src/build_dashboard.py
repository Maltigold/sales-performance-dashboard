"""Build the interactive dashboard (docs/index.html) from the cleaned data.

The page is a single static HTML file: the cleaned order lines are embedded as
compact JSON and aggregated in the browser, so the filters work on GitHub Pages
with no server.
"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed" / "orders_clean.csv"
TEMPLATE = ROOT / "src" / "dashboard_template.html"
OUT = ROOT / "docs" / "index.html"

STATE_CODES = {
    "Alabama": "AL", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
    "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL",
    "Georgia": "GA", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA",
    "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH",
    "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
    "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
    "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN",
    "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
    "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}


def main():
    df = pd.read_csv(SRC, parse_dates=["Order Date"])
    missing = set(df["State"]) - set(STATE_CODES)
    assert not missing, f"no code for {missing}"

    dims = {c: sorted(df[c].unique().tolist()) for c in ["Region", "State", "Category", "Sub-Category", "Segment"]}
    idx = {c: {v: i for i, v in enumerate(vals)} for c, vals in dims.items()}
    order_ids = {v: i for i, v in enumerate(df["Order ID"].unique())}

    rows = [
        [
            r["Order Date"].strftime("%Y-%m"),
            idx["Region"][r["Region"]], idx["State"][r["State"]], idx["Category"][r["Category"]],
            idx["Sub-Category"][r["Sub-Category"]], idx["Segment"][r["Segment"]],
            round(r["Sales"], 2), round(r["Profit"], 2), r["Discount"], int(r["Returned"]),
            order_ids[r["Order ID"]],
        ]
        for _, r in df.iterrows()
    ]
    payload = {
        "dims": dims,
        "stateCodes": [STATE_CODES[s] for s in dims["State"]],
        "rows": rows,
    }
    html = TEMPLATE.read_text().replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":")))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size/1024:.0f} KB, {len(rows):,} rows)")


if __name__ == "__main__":
    main()
