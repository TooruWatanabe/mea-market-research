"""Generate standalone fictional Tableau samples without reading source data."""

import argparse
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COUNTRIES = (
    ("SAU", "Saudi Arabia", "SAR"), ("ARE", "United Arab Emirates", "AED"),
    ("OMN", "Oman", "OMR"), ("KEN", "Kenya", "KES"),
    ("ZAF", "South Africa", "ZAR"), ("EGY", "Egypt", "EGP"),
    ("ETH", "Ethiopia", "ETB"), ("JOR", "Jordan", "JOD"),
    ("MAR", "Morocco", "MAD"), ("TUN", "Tunisia", "TND"),
)
YEARS = range(2016, 2026)


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow((*header, "data_status"))
        writer.writerows((*row, "synthetic") for row in rows)


def generate(output):
    output.mkdir(parents=True, exist_ok=True)
    rng = random.Random(7621)
    shipments, annual, fx, oil = [], [], [], []

    for iso3, country, currency in COUNTRIES:
        population = rng.randint(2_000_000, 65_000_000)
        gdp_per_capita = rng.randint(900, 21_000)
        fx_rate = rng.uniform(1, 30)
        for year in YEARS:
            population = round(population * rng.uniform(1.005, 1.03))
            gdp_per_capita *= rng.uniform(0.94, 1.08)
            indicators = {
                "population": population,
                "gdp_current_usd": round(population * gdp_per_capita),
                "gdp_growth_pct": round(rng.uniform(-5, 8), 2),
                "gdp_percap_usd": round(gdp_per_capita, 2),
                "inflation_cpi_pct": round(rng.uniform(-1, 15), 2),
                "exports_pct_gdp": round(rng.uniform(10, 60), 2),
            }
            for indicator, value in indicators.items():
                annual.append((iso3, country, year, indicator, value))
            for model in ("Demo A", "Demo B", "Demo C"):
                shipments.append((iso3, country, year, model, rng.randint(0, 1300)))
            for month in range(1, 13):
                fx_rate *= rng.uniform(0.96, 1.06)
                fx.append((f"{year}-{month:02d}-01", iso3, country, currency,
                           f"USD/{currency}", round(fx_rate, 4)))

    for year in YEARS:
        for month in range(1, 13):
            brent = rng.uniform(45, 110)
            date = f"{year}-{month:02d}-01"
            oil.extend([(date, "RBRTE", round(brent, 2)),
                        (date, "RWTC", round(brent - rng.uniform(1, 8), 2))])

    write_csv(output / "synthetic_shipments.csv",
              ("country_iso3", "country_name", "year", "model", "units"), shipments)
    write_csv(output / "synthetic_indicators.csv",
              ("country_iso3", "country_name", "year", "indicator", "value"), annual)
    write_csv(output / "synthetic_fx.csv",
              ("month", "iso3", "country", "currency", "pair", "usd_to_local"), fx)
    write_csv(output / "synthetic_oil.csv", ("month", "series", "value"), oil)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data" / "sample")
    generate(parser.parse_args().output_dir)


if __name__ == "__main__":
    main()
