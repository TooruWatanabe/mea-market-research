"""World Bank indicators for 10 countries, 2016-2025, with retries and checkpoints."""
import time
from pathlib import Path

import pandas as pd
import requests

BASE = "https://api.worldbank.org/v2"
COUNTRIES = ["SAU", "ARE", "OMN", "KEN", "ZAF", "EGY", "ETH", "JOR", "MAR", "TUN"]
INDICATORS = {
    "gdp_current_usd": "NY.GDP.MKTP.CD",
    "gdp_growth_pct": "NY.GDP.MKTP.KD.ZG",
    "gdp_percap_usd": "NY.GDP.PCAP.CD",
    "inflation_cpi_pct": "FP.CPI.TOTL.ZG",
    "population": "SP.POP.TOTL",
    "exports_pct_gdp": "NE.EXP.GNFS.ZS",
}
DATE_RANGE = "2016:2025"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "output"
CHECKPOINT = OUTPUT_DIR / "wb_10countries_checkpoint.csv"
LONG_FILE = OUTPUT_DIR / "wb_10countries_long.csv"
PIVOT_FILE = OUTPUT_DIR / "wb_10countries_pivot.csv"
COLUMNS = ["country_iso3", "country_name", "year", "indicator", "value"]
MAX_ATTEMPTS = 3


def fetch(session, indicator):
    countries = ";".join(COUNTRIES)
    url = f"{BASE}/country/{countries}/indicator/{indicator}"
    params = {"format": "json", "per_page": 1000, "date": DATE_RANGE}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = session.get(url, params=params, timeout=(15, 90))
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
                raise ValueError(f"Unexpected API response: {str(payload)[:300]}")
            if payload[0].get("pages", 1) > 1:
                raise ValueError("Response is paginated; increase per_page")
            return payload[1]
        except (requests.RequestException, ValueError) as exc:
            print(f"  Attempt {attempt}/{MAX_ATTEMPTS} failed: {exc}", flush=True)
            if attempt < MAX_ATTEMPTS:
                time.sleep(3 * attempt)
    return None


def save_outputs(df):
    df = df[COLUMNS].drop_duplicates(subset=["country_iso3", "year", "indicator"], keep="last")
    df = df.sort_values(["country_iso3", "year", "indicator"])
    df.to_csv(LONG_FILE, index=False, encoding="utf-8-sig")
    pivot = df.pivot(index=["year", "country_iso3", "country_name"], columns="indicator", values="value").reset_index()
    pivot.columns.name = None
    pivot = pivot.sort_values(["year", "country_iso3"])
    pivot.to_csv(PIVOT_FILE, index=False, encoding="utf-8-sig")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if CHECKPOINT.exists():
        df = pd.read_csv(CHECKPOINT, dtype={"year": str, "country_iso3": str, "indicator": str})
        print("Loaded previous checkpoint.", flush=True)
    else:
        df = pd.DataFrame(columns=COLUMNS)

    completed = set(df["indicator"].dropna().unique())
    failures = []
    with requests.Session() as session:
        for idx, (key, indicator) in enumerate(INDICATORS.items(), start=1):
            if key in completed:
                print(f"[{idx}/{len(INDICATORS)}] {key}: already saved, skipping", flush=True)
                continue
            print(f"[{idx}/{len(INDICATORS)}] Fetching {key} for {len(COUNTRIES)} countries...", flush=True)
            items = fetch(session, indicator)
            if items is None:
                failures.append(key)
                continue
            rows = [{"country_iso3": item["countryiso3code"],
                     "country_name": item["country"]["value"],
                     "year": item["date"], "indicator": key, "value": item["value"]}
                    for item in items if item.get("countryiso3code") in COUNTRIES]
            if not rows:
                print("  No records returned; will retry next run.", flush=True)
                failures.append(key)
                continue
            df = pd.concat([df, pd.DataFrame(rows)], ignore_index=True)
            df.to_csv(CHECKPOINT, index=False, encoding="utf-8-sig")
            print(f"  Saved {len(rows)} rows to checkpoint.", flush=True)
            time.sleep(0.5)

    if df.empty:
        raise SystemExit("No World Bank data retrieved. Check network access and retry.")
    if failures:
        raise SystemExit("Incomplete World Bank indicators: " + ", ".join(failures))
    save_outputs(df)
    print(f"Saved: {LONG_FILE.name}, {PIVOT_FILE.name}")


if __name__ == "__main__":
    main()
