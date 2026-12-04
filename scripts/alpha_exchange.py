"""Fetch monthly USD-to-local closing rates from Alpha Vantage."""

import os
import time
from pathlib import Path

import pandas as pd
import requests


COUNTRIES = [
    ("SAU", "Saudi Arabia", "SAR"),
    ("ARE", "United Arab Emirates", "AED"),
    ("OMN", "Oman", "OMR"),
    ("KEN", "Kenya", "KES"),
    ("ZAF", "South Africa", "ZAR"),
    ("EGY", "Egypt", "EGP"),
    ("ETH", "Ethiopia", "ETB"),
    ("JOR", "Jordan", "JOD"),
    ("MAR", "Morocco", "MAD"),
    ("TUN", "Tunisia", "TND"),
]

START = "2016-01-01"
END = "2025-12-31"

BASE_URL = "https://www.alphavantage.co/query"


def fetch_fx_monthly_usd_to_local(ccy: str) -> pd.DataFrame:
    params = {
        "function": "FX_MONTHLY",
        "from_symbol": "USD",
        "to_symbol": ccy,
        "apikey": os.environ["AV_API_KEY"],
        "datatype": "json",
    }
    try:
        r = requests.get(BASE_URL, params=params, timeout=60, allow_redirects=False)
        r.raise_for_status()
        j = r.json()
    except (requests.RequestException, ValueError):
        raise SystemExit("API request failed. Check connectivity and API access.") from None

    ts_key = next((k for k in j.keys() if "Time Series FX" in k and "Monthly" in k), None)
    if not ts_key:
        raise RuntimeError(f"Missing monthly series for {ccy}; check API quota and access")

    df = pd.DataFrame(j[ts_key]).T
    df.index.name = "date"
    df = df.reset_index()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.rename(columns={"4. close": "usd_to_local"})
    df["usd_to_local"] = pd.to_numeric(df["usd_to_local"], errors="coerce")

    df = df[(df["date"] >= pd.to_datetime(START)) & (df["date"] <= pd.to_datetime(END))].copy()

    df["month"] = df["date"].dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d")

    out = df.sort_values("date").groupby("month", as_index=False)["usd_to_local"].last()
    return out


def main():
    if not os.getenv("AV_API_KEY"):
        raise SystemExit("Set AV_API_KEY before running this script.")
    output = Path(__file__).resolve().parents[1] / "data" / "output"
    output.mkdir(parents=True, exist_ok=True)
    all_rows = []
    request_interval_seconds = 15

    for index, (iso3, cname, ccy) in enumerate(COUNTRIES):
        if index:
            time.sleep(request_interval_seconds)
        print(f"Fetching USD->{ccy} ({iso3}) ...")
        fx = fetch_fx_monthly_usd_to_local(ccy)

        if fx.empty:
            raise SystemExit(f"No observations in the requested period for {ccy}.")
        fx["iso3"] = iso3
        fx["country"] = cname
        fx["currency"] = ccy
        fx["pair"] = f"USD/{ccy}"
        all_rows.append(fx)

    result = pd.concat(all_rows, ignore_index=True)
    result = result[["month", "iso3", "country", "currency", "pair", "usd_to_local"]]
    result = result.sort_values(["iso3", "month"])

    result.to_csv(output / "fx_10countries_usd_2016_2025.csv", index=False, encoding="utf-8-sig")
    print("Saved: fx_10countries_usd_2016_2025.csv")


if __name__ == "__main__":
    main()
