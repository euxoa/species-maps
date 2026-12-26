"""Download record counts from laji.fi, by species, 10 km square and year.

Needs an access token in the environment variable LAJI_TOKEN, or as LAJI_TOKEN=... in .env.
Tokens come by email: see https://api.laji.fi/openapi, "Authentication".

Counts are aggregated by the service: subspecies are included in their species, records
without species or square are left out. laji.fi gives no square to an area that crosses the border of one, however small:
those are fetched apart, with their bounding boxes (`fetch_border`), and sources.py finds the square of the
small ones. A year takes under a minute, and half a minute more for these.
"""

import datetime as dt
import os
import time
from concurrent.futures import ThreadPoolExecutor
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
YKJ = "gathering.conversions.ykj."
BOX = {
    "unit.linkings.taxon.speciesId": "species_id",
    "unit.linkings.taxon.speciesScientificName": "name",
    "unit.linkings.taxon.familyId": "family_id",
    "document.collectionId": "coll",
    YKJ + "latMin": "n0",
    YKJ + "latMax": "n1",
    YKJ + "lonMin": "e0",
    YKJ + "lonMax": "e1",
    "gathering.interpretations.coordinateAccuracy": "acc",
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


def fetch_border_year(session: requests.Session, year: int) -> pl.DataFrame:
    """Records without a square, by species, collection and bounding box (YKJ, m; all as text)."""
    square = "gathering.conversions.ykj10km.lat"
    by = ",".join([*BOX, square])  # the square not first: rows with an empty first field are left out
    params = {"taxonId": LEPIDOPTERA, "countryId": FINLAND, "yearMonth": year, "pageSize": PAGE_SIZE}
    rows, page, last = [], 1, 1
    while page <= last:
        r = get(
            session,
            "/warehouse/query/unit/aggregate",
            params | {"aggregateBy": by, "orderBy": by, "page": page},
        )
        for x in r["results"]:
            if not x["aggregateBy"][square]:
                text = {new: str(x["aggregateBy"][old] or "") for old, new in BOX.items()}
                rows.append(text | {"n_records": x["count"], "year": year})
        last = r["lastPage"]
        page += 1
        time.sleep(0.3)
    schema = {c: pl.String for c in BOX.values()} | {"n_records": pl.Int64, "year": pl.Int64}
    return pl.DataFrame(rows, schema=schema)


def fetch_border(first_year: int, last_year: int) -> Path:
    """One parquet per year under data/raw/border_<date>/; three years at a time."""
    out = RAW / f"border_{dt.date.today():%Y-%m-%d}"
    out.mkdir(parents=True, exist_ok=True)

    def one(year):
        if not (path := out / f"{year}.parquet").exists():
            with requests.Session() as s:
                s.headers["Authorization"] = f"Bearer {token()}"
                d = fetch_border_year(s, year)
            d.write_parquet(path)
            print(year, d.height, "rows without a square", flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, range(first_year, last_year + 1)))
    return out
