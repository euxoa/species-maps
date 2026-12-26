"""Download the monitoring schemes from laji.fi (CC BY) -> data/raw/monitoring/

Nocturna: moth traps (Syke, HR.4511), by 1 km square, as the names of sites changed in 2025. Almost nothing for 2020 to 2024.
NAFI: butterflies (HR.175), by 10 km square. Forms may cover a whole year: the facts of the forms have the number of days.
Transects: butterflies on farmland (Syke, HR.3431), by route: the same path and the same 5 m box on each walk, since 1999.
For each: species x place x year, with records and individuals, and the visits (periods of trapping, forms, walks) of each place.
All are also in the ordinary download. Needs LAJI_TOKEN, as laji.py does.
"""

import time
from pathlib import Path

import polars as pl
import requests

from .. import laji
from ..paths import RAW

SCHEMES = {"nocturna": ("HR.4511", 1993), "nafi": ("HR.175", 1991), "transects": ("HR.3431", 1999)}
SPECIES = "unit.linkings.taxon.speciesScientificName"
SQUARE = "gathering.conversions.ykj10km.lat,gathering.conversions.ykj10km.lon"

ROUTE = "document.namedPlaceId"


def pages(s, by, **more):
    page, last = 1, 1
    while page <= last:
        base = {"taxonId": laji.LEPIDOPTERA, "countryId": laji.FINLAND, "pageSize": laji.PAGE_SIZE}
        r = laji.get(
            s,
            "/warehouse/query/unit/aggregate",
            base | more | {"aggregateBy": by, "orderBy": by, "page": page},
        )
        for x in r["results"]:
            row = {k.split(".")[-1]: str(v or "") for k, v in x["aggregateBy"].items()}
            yield row | {"records": x["count"], "individuals": x.get("individualCountSum")}
        last = r["lastPage"]
        page += 1
        time.sleep(0.5)


def fetch(last_year: int) -> Path:
    for name, (collection, first) in SCHEMES.items():
        one(name, collection, range(first, last_year + 1))
    return RAW / "monitoring"


def one(name: str, collection: str, years: range) -> None:
    out = RAW / "monitoring"
    out.mkdir(parents=True, exist_ok=True)
    place = {"nocturna": SQUARE.replace("10km", "1km"), "nafi": SQUARE, "transects": f"{ROUTE},{SQUARE}"}[
        name
    ]
    visit = "document.documentId" if name == "transects" else "gathering.gatheringId"
    catch, visits, facts = [], [], []
    with requests.Session() as s:
        s.headers["Authorization"] = f"Bearer {laji.token()}"
        for year in years:
            q = {"collectionId": collection, "yearMonth": year}
            new = [r | {"year": year} for r in pages(s, f"{place},{SPECIES}", onlyCount="false", **q)]
            catch += new
            visits += [
                r | {"year": year}
                for r in pages(s, f"{place},{visit},gathering.eventDate.begin,gathering.eventDate.end", **q)
            ]
            if name == "nafi":
                facts += pages(s, "gathering.gatheringId,gathering.facts.fact,gathering.facts.value", **q)
            print(name, year, len(new), flush=True)
        if name == "transects":  # routes that cross the border of a square have no square, but a centre
            by = f"{ROUTE},{SQUARE.replace('10km', '10kmCenter')}"
            centres = pl.DataFrame(list(pages(s, by, collectionId=collection)))
            centres.write_parquet(out / f"{name}_places.parquet")
    pl.DataFrame(catch, infer_schema_length=None).write_parquet(out / f"{name}.parquet")
    pl.DataFrame(visits, infer_schema_length=None).write_parquet(out / f"{name}_visits.parquet")
    if facts:
        pl.DataFrame(facts, infer_schema_length=None).filter(
            pl.col("fact").str.contains("observationDays|HavaintopäivienMäärä|TaxonCensus")
        ).write_parquet(out / f"{name}_facts.parquet")
