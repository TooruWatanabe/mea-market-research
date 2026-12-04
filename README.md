# MEA Market Research

A commercial vehicle market intelligence portfolio project for the Middle East and Africa. The pipeline prepares market indicators and shipment trends for comparison in Tableau. Analysts can use those comparisons to support demand forecast validation and production planning.

## Tableau dashboard

The demonstration uses fictional shipments, economic indicators, exchange rates, and oil prices to illustrate how an analyst can compare market trends across countries and years.

![Tableau dashboard showing synthetic shipments, economic indicators, exchange rates, and oil prices](docs/images/tableau-dashboard.png)

*Tableau dashboard export. Synthetic data for demonstration only.*

### Reproduce the demonstration

Connect Tableau to the CSV files in `data/sample/`. All values are fictional, including the indicators, exchange rates, and oil prices. The samples use public country, currency, and series identifiers as schema examples. The shipment generator uses a fixed seed and runs independently of company data.

| CSV | Grain | Suggested view |
| --- | --- | --- |
| `synthetic_shipments.csv` | Country, year, fictional model | Sum units by country and year. Use country name as Country/Region for a shipment map. |
| `synthetic_indicators.csv` | Country, year, indicator | Filter to one indicator per chart. GDP and GDP per capita use current USD, growth and inflation use percent, exports use percent of GDP, and population uses people. |
| `synthetic_fx.csv` | Country and month | Plot local currency units per USD by currency pair. |
| `synthetic_oil.csv` | Benchmark and month | Plot USD per barrel by benchmark. Use Brent (`RBRTE`) and WTI (`RWTC`) as series labels. |

Use separate data sources and sheets for each grain. For a country and year comparison, aggregate shipments across models first and filter indicators to the relevant metric. Link country filters by ISO3 where applicable. Oil is a global series. Treat monthly dates as month-start labels and keep missing observations blank. Label fictional views and exports **Synthetic data**. The repository provides the source CSVs for recreating the views in Tableau.

Regenerate the samples with Python 3.11 or later:

```sh
python scripts/synthetic_data.py
```

## Collect public-source data locally

The original collection scripts successfully retrieved data when the historical extracts were created. The portfolio versions were checked with simulated API responses. Provider endpoints, access rules, quotas, and historical coverage may change over time. The bundled Tableau sample CSVs are available for offline use.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/world_bank.py
# Set AV_API_KEY and EIA_API_KEY in your shell before the corresponding commands.
python scripts/alpha_exchange.py
python scripts/eia_oil.py
```

Use environment variables for API keys. `.env.example` lists the variable names. The scripts read the shell environment; they do not load a local file. The collectors write CSVs to ignored `data/output/`. The World Bank script saves both long and pivoted CSVs and resumes from its checkpoint. Move the checkpoint out of the output directory before a fresh retrieval. API coverage, quotas, and revisions can affect the results. The collectors use HTTPS with certificate verification.

- **World Bank** derives six annual indicators from World Development Indicators for ten countries, 2016–2025. [DataBank](https://databank.worldbank.org/source/world-development-indicators)
- **Alpha Vantage** requests `FX_MONTHLY` and uses the monthly close for USD-to-local rates. [API documentation](https://www.alphavantage.co/documentation/#fx-monthly)
- **U.S. Energy Information Administration (EIA)** provides monthly Brent and WTI spot prices. [Open Data](https://www.eia.gov/opendata/)

Check provider redistribution terms and attribution before publishing any live extract or embedding one in Tableau Public. The repository ships synthetic sample values for every table. Use the same rule for any workbook, extract, or screenshot published with this project.
