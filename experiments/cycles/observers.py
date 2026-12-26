"""Do a few observers make the cycles of the micros? observers.py [fetch]

Records of the likely micros by observer, year and square, from laji.fi (LAJI_TOKEN). Observers are kept as numbers, not names, and only
in data/, which is not in git. A find is a square and year with the species, as in the model; the ratio is that of finds in
odd and even years over 1991-2026 (18 of each), without effort.
"""

import sys

import numpy as np
import polars as pl
import requests

from species_maps import laji
from species_maps.paths import OUTPUT, RUNS

FILE = RUNS / "cycles/observers.parquet"
BY = {
    "gathering.team.memberId": "who",
    "gathering.conversions.year": "year",
    "gathering.conversions.ykj10km.lat": "n",
    "gathering.conversions.ykj10km.lon": "e",
    "unit.recordBasis": "basis",
}


def fetch(species):
    session, rows = requests.Session(), []
    session.headers["Authorization"] = f"Bearer {laji.token()}"
    for s in species:
        page, last = 1, 1
        while page <= last:
            by = ",".join(BY)
            q = {
                "countryId": laji.FINLAND,
                "target": s,
                "time": "1991/2026",
                "aggregateBy": by,
                "orderBy": by,
            }
            r = laji.get(session, "/warehouse/query/unit/aggregate", q | {"pageSize": 10000, "page": page})
            rows += [
                {"species": s} | {new: str(x["aggregateBy"][old] or "") for old, new in BY.items()}
                for x in r["results"]
            ]
            last, page = r["lastPage"], page + 1
    d = pl.DataFrame(rows).with_columns(
        pl.col("year", "n", "e").cast(pl.Float64, strict=False).cast(pl.Int32)
    )
    d = d.with_columns(pl.col("who").rank("dense").cast(pl.Int32) * (pl.col("who") != "")).drop_nulls("n")
    d.write_parquet(FILE)


def ratio(d):
    f = d.select("n", "e", "year").unique()["year"].to_numpy()
    odd = (f % 2 == 1).sum()
    return odd, len(f) - odd


if __name__ == "__main__":
    t = pl.read_csv(OUTPUT / "cycles/2_2.csv").filter(
        (pl.col("p_cycle") > 0.8) & pl.col("group").is_in(["micros", "search"])
    )
    if "fetch" in sys.argv:
        fetch(t["species"].to_list())
    d = pl.read_parquet(FILE)
    for s in t["species"]:
        x = d.filter((pl.col("species") == s) & pl.col("year").is_between(1991, 2026))
        top = (
            x.filter(pl.col("who") > 0)
            .select("who", "n", "e", "year")
            .unique()
            .group_by("who")
            .len()
            .sort("len", "who", descending=True)
        )
        a, b = ratio(x)
        line = f"{s:24s} odd/even {a}/{b}; {len(top)} observers, the first has {top['len'][0] / (a + b):.0%} of finds, five first {top['len'][:5].sum() / (a + b):.0%}"
        for k in (1, 5, 10):
            gone = x.filter(~pl.col("who").is_in(top["who"][:k].implode()))
            # a find that a left-out observer shared with others stays
            line += "; without {} {}/{}".format(k, *ratio(gone))
        each = [ratio(x.filter(pl.col("who") == w)) for w in top.filter(pl.col("len") >= 4)["who"]]
        o = np.array(each).reshape(-1, 2)
        line += f"; of {len(o)} with 4 finds or more, mostly odd {(o[:, 0] > o[:, 1]).sum()}, mostly even {(o[:, 0] < o[:, 1]).sum()}"
        line += "; photographed or preserved {}/{}".format(
            *ratio(x.filter(pl.col("basis").str.contains("PHOTO|SPECIMEN")))
        )
        print(line)
