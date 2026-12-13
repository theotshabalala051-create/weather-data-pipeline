# South Africa Weather & Air Quality Data Pipeline

An end-to-end data engineering project that ingests weather and air quality data for five South African cities and (in progress) transforms it into analytics-ready tables.

**Planned flow:** Open-Meteo API → Python ingestion → Databricks (Bronze / Silver / Gold) → dbt → Power BI or Tableau dashboard

## Status

- [x] Python ingestion script (weather + air quality)
- [x] Raw JSON saved with metadata, partitioned by city and date
- [ ] Bronze layer in Databricks
- [ ] Silver layer (cleaning and validation)
- [ ] Gold layer with dbt (star schema, tests, docs)
- [ ] Scheduled runs
- [ ] Dashboard
- [ ] Architecture diagram (draw.io)

## Data sources

Free [Open-Meteo](https://open-meteo.com/) APIs, no API key needed:

- **Weather (daily):** max and min temperature, precipitation, max wind speed, max UV index
- **Air quality (hourly):** PM10, PM2.5, US AQI

Cities: Johannesburg, Cape Town, Durban, Pretoria, Bloemfontein.

## How to run

```bash
pip install -r requirements.txt
python ingest.py
```

Raw files are written to `data/raw/<source>/city=<city>/ingest_date=<date>/`.

## Design notes

- **Idempotent:** one file per source, city and day, so re-running on the same day overwrites instead of duplicating.
- **Raw data kept untouched** inside a small metadata envelope (source, city, ingestion timestamp).
- **Fail loudly:** HTTP errors are logged per city, the run continues, and the script exits with an error code if anything failed.