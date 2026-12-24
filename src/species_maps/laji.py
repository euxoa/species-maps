"""Download record counts from laji.fi, by species, 10 km square and year.

Needs an access token in the environment variable LAJI_TOKEN, or as LAJI_TOKEN=... in .env.
Tokens come by email: see https://api.laji.fi/openapi, "Authentication".

Counts are aggregated by the service: subspecies are included in their species, records
without species or square are left out. Records whose location is coarser than a 10 km square have
no square and are therefore missing. A year takes under a minute.
"""

import datetime as dt
import os
import time
from pathlib import Path

import polars as pl
import requests

from .paths import RAW, ROOT

API = "https://api.laji.fi"
LEPIDOPTERA = "MX.53695"
FINLAND = "ML.206"
FIELDS = {
    "unit.linkings.taxon.speciesId": "species_id",
    "unit.linkings.taxon.speciesScientificName": "name",
    "unit.linkings.taxon.familyId": "family_id",
    "gathering.conversions.year": "year",
    "gathering.conversions.ykj10km.lat": "n",
    "gathering.conversions.ykj10km.lon": "e",
}
PAGE_SIZE = 10_000
RETRY_STATUS = {429, 500, 502, 503, 504}


def token() -> str:
    env = ROOT / ".env"
    lines = env.read_text().splitlines() if env.exists() else []
    from_file = [x.split("=", 1)[1].strip() for x in lines if x.startswith("LAJI_TOKEN=")]
    if not (t := os.environ.get("LAJI_TOKEN") or "".join(from_file[:1])):
        raise SystemExit("LAJI_TOKEN is not set; see src/species_maps/laji.py")
    return t


def get(session: requests.Session, path: str, params: dict, tries: int = 6) -> dict:
    for i in range(tries):
        r = session.get(API + path, params=params, timeout=120)
        if r.status_code not in RETRY_STATUS:
            r.raise_for_status()
            return r.json()
        time.sleep(float(r.headers.get("Retry-After", 5 * 2**i)))
    raise RuntimeError(f"{path}: still status {r.status_code} after {tries} tries")


def parse(results: list[dict]) -> pl.DataFrame:
    rows = [
        {new: x["aggregateBy"].get(old) for old, new in FIELDS.items()} | {"n_records": x["count"]}
        for x in results
    ]
    schema = {c: pl.String for c in FIELDS.values()} | {"n_records": pl.Int32}
    number = pl.col("year", "n", "e").cast(pl.Float64).cast(pl.Int32)
    # Missing values come as empty strings.
    text = [{k: v if k == "n_records" else str(v or "") or None for k, v in r.items()} for r in rows]
    return (
        pl.DataFrame(text, schema=schema)
        .with_columns(number, pl.col("species_id", "family_id").str.split("/").list.last())
        .drop_nulls(["species_id", "n", "e"])
    )


def fetch_year(session: requests.Session, year: int, taxon: str = LEPIDOPTERA) -> pl.DataFrame:
    params = {
        "taxonId": taxon,
        "countryId": FINLAND,
        "yearMonth": year,
        "aggregateBy": ",".join(FIELDS),
        "orderBy": ",".join(FIELDS),  # a fixed order, so that pages do not overlap
        "pageSize": PAGE_SIZE,
    }
    parts, page, last = [], 1, 1
    while page <= last:
        r = get(session, "/warehouse/query/unit/aggregate", params | {"page": page})
        parts.append(parse(r["results"]))
        last = r["lastPage"]
        page += 1
        time.sleep(1)
    return pl.concat(parts)


def fetch(first_year: int, last_year: int) -> Path:
    """One parquet per year under data/raw/laji_<date>/; an interrupted download continues."""
    out = RAW / f"laji_{dt.date.today():%Y-%m-%d}"
    out.mkdir(parents=True, exist_ok=True)
    with requests.Session() as s:
        s.headers["Authorization"] = f"Bearer {token()}"
        for year in range(first_year, last_year + 1):
            if not (path := out / f"{year}.parquet").exists():
                d = fetch_year(s, year)
                d.write_parquet(path)
                print(year, d.height)
    return out
