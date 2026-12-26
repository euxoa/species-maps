"""Download the national monitoring schemes from laji.fi (CC BY): monitoring.py nocturna|nafi -> data/raw/monitoring/

Nocturna (moth traps, HR.4511) is by 1 km square, as the names of sites changed in 2025; NAFI (butterflies, HR.175) by 10 km square: species x place x year, with records
and individuals, and the periods of trapping or observation of each place. NAFI forms may cover a whole year: the facts
of the forms have the number of days. Both are also in the ordinary download.
Needs LAJI_TOKEN, as species_maps.laji does. Nocturna has hardly anything for 2020 to 2024."""

import sys
import time

import polars as pl
import requests

from species_maps import laji
from species_maps.paths import RAW

SCHEMES = {"nocturna": ("HR.4511", 1993), "nafi": ("HR.175", 1991)}
SPECIES = "unit.linkings.taxon.speciesScientificName"
SQUARE = "gathering.conversions.ykj10km.lat,gathering.conversions.ykj10km.lon"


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


if __name__ == "__main__":
    name = sys.argv[1]
    collection, first = SCHEMES[name]
    out = RAW / "monitoring"
    out.mkdir(parents=True, exist_ok=True)
    place = SQUARE.replace("10km", "1km") if name == "nocturna" else SQUARE
    catch, visits, facts = [], [], []
    with requests.Session() as s:
        s.headers["Authorization"] = f"Bearer {laji.token()}"
        for year in range(first, 2027):
            q = {"collectionId": collection, "yearMonth": year}
            new = [r | {"year": year} for r in pages(s, f"{place},{SPECIES}", onlyCount="false", **q)]
            catch += new
            visits += [
                r | {"year": year}
                for r in pages(
                    s, f"{place},gathering.gatheringId,gathering.eventDate.begin,gathering.eventDate.end", **q
                )
            ]
            if name == "nafi":
                facts += pages(s, "gathering.gatheringId,gathering.facts.fact,gathering.facts.value", **q)
            print(name, year, len(new), flush=True)
    pl.DataFrame(catch, infer_schema_length=None).write_parquet(out / f"{name}.parquet")
    pl.DataFrame(visits, infer_schema_length=None).write_parquet(out / f"{name}_visits.parquet")
    if facts:
        pl.DataFrame(facts, infer_schema_length=None).filter(
            pl.col("fact").str.contains("observationDays|HavaintopäivienMäärä|TaxonCensus")
        ).write_parquet(out / f"{name}_facts.parquet")
