"""Fetch monthly Brent and WTI spot prices from the U.S. EIA."""

import os
from pathlib import Path

import pandas as pd
import requests


BASE_URL = "https://api.eia.gov/v2/petroleum/pri/spt/data/"

START_MONTH = "2016-01"
END_MONTH = "2025-12"


def fetch_series(series_id: str) -> pd.DataFrame:
    params = {
        "api_key": os.environ["EIA_API_KEY"],
        "frequency": "monthly",
        "data[0]": "value",
        "facets[series][]": series_id,
        "sort[0][column]": "period",
        "sort[0][direction]": "asc",
        "offset": 0,
        "start": START_MONTH,
        "end": END_MONTH,
        "length": 5000,
    }

    try:
        r = requests.get(BASE_URL, params=params, timeout=60, allow_redirects=False)
        r.raise_for_status()
        j = r.json()
    except (requests.RequestException, ValueError):
        raise SystemExit("API request failed. Check connectivity and API access.") from None

    data = (j.get("response") or {}).get("data")
    if not data:
        raise RuntimeError(f"No data returned for series={series_id}; check API access")

    df = pd.DataFrame(data)

    df["period_dt"] = pd.to_datetime(df["period"], format="mixed", errors="coerce")
    df["month"] = df["period_dt"].dt.to_period("M").astype(str)

    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["series"] = df["series"].astype(str)

    df = df[(df["month"] >= START_MONTH) & (df["month"] <= END_MONTH)].copy()

    if df.empty or df.duplicated(["series", "month"]).any():
        raise SystemExit(f"Missing or duplicate observations for {series_id}.")
    df["month"] = df["month"] + "-01"
    return df[["month", "series", "value"]]


def main():
    if not os.getenv("EIA_API_KEY"):
        raise SystemExit("Set EIA_API_KEY before running this script.")
    output = Path(__file__).resolve().parents[1] / "data" / "output"
    output.mkdir(parents=True, exist_ok=True)
    brent = fetch_series("RBRTE")
    wti = fetch_series("RWTC")

    out = pd.concat([brent, wti], ignore_index=True).sort_values(["series", "month"])
    out.to_csv(output / "oil_prices_monthly_2016_2025.csv", index=False, encoding="utf-8-sig")

    print("Saved: oil_prices_monthly_2016_2025.csv")
    print("Latest month in file:", out["month"].max())
    print("Brent latest:", brent["month"].max(), "WTI latest:", wti["month"].max())


if __name__ == "__main__":
    main()
