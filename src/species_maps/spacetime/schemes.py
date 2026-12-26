"""The national monitoring schemes as rows for the model: places and years with known effort (data from monitoring.py).

Nocturna: light traps by 1 km square, effort = nights; rows for macros only, as micros are recorded unevenly.
Transects: butterflies on farmland since 1999, by route, effort = walks. The same path, the same box around the observer.
NAFI: butterflies by 10 km square, effort = days. To 2008 it had forms for a year with complete lists, then entries for single
days took over, more and shallower. Its days are not a constant effort, so each part is a series with a drift of its own in the
model: it tells species apart but not the common level.
"""

import numpy as np
import polars as pl

from .. import names as taxa
from .. import sources
from ..paths import RAW

GROUPS = "butterflies", "macros", "search", "micros"
COVERED = "butterflies", "macros"
BUTTERFLIES = ["Papilionidae", "Hesperiidae", "Pieridae", "Lycaenidae", "Riodinidae", "Nymphalidae"]
# found by looking for larvae, mines and cases, or by special means, more than in the way of other micros
SEARCH = [
    "Eriocraniidae",
    "Nepticulidae",
    "Opostegidae",
    "Heliozelidae",
    "Tischeriidae",
    "Bucculatricidae",
    "Gracillariidae",
    "Coleophoridae",
    "Elachistidae",
    "Lyonetiidae",
    "Bedelliidae",
    "Douglasiidae",
    "Incurvariidae",
    "Prodoxidae",
    "Psychidae",
    "Sesiidae",
]
# name: file, years, least effort of a place and year (nights, days, walks), group, does it have a known effort all along
SERIES = {
    "nocturna": ("nocturna", 1991, 2026, 30, "macros", True),
    "nafi": ("nafi", 1991, 2008, 3, "butterflies", False),
    "nafi days": ("nafi", 2009, 2026, 3, "butterflies", False),
    "transects": ("transects", 1999, 2026, 4, "butterflies", True),
}
KINDS = tuple(SERIES)
COLLECTIONS = "HR.4511", "HR.175", "HR.3431"
STEADY = [x[-1] for x in SERIES.values()]


def families():
    """Species name -> family, by the names of laji.fi today."""
    t = pl.read_csv(taxa.PATH).unique("name")
    return dict(zip(t["name"], t["family"], strict=True))


def group(sp, shares):
    """Number of the group of each species. shares: of families in the effort components; macros are the families that go with
    the owlet moths, that is, come to light."""
    fam = families()
    owlets = [g for n, g in sp.select("species", "grp").iter_rows() if fam.get(n) == "Noctuidae"]
    night = shares.filter(pl.col("grp") == max(set(owlets), key=owlets.count)).sort("share")["component"][-1]
    night = dict(shares.filter(pl.col("component") == night).select("grp", "share").iter_rows())

    def one(species, grp):
        f = fam.get(species)
        return 0 if f in BUTTERFLIES else 2 if f in SEARCH else 1 if night.get(grp, 0) > 0.5 else 3

    return np.array([one(*x) for x in sp.select("species", "grp").iter_rows()])


def known():
    """Names in use in the observations, and for other names in the schemes the one with the same epithet, if only one."""
    obs = sources.load("laji_latest")["species"].unique()
    by = {}
    for n in obs:
        by.setdefault(n.split()[-1], []).append(n)
    out = {}
    for k in {x[0] for x in SERIES.values()}:
        for n in pl.read_parquet(RAW / f"monitoring/{k}.parquet")["speciesScientificName"].unique():
            if n and n != "Chilo phragmitella" and n not in set(obs) and len(by.get(n.split()[-1], [])) == 1:
                out[n] = by[n.split()[-1]][0]
    return out


def read(file, what=""):
    """A download, with `listed`: does laji.fi give it a square? Routes that cross a border have none, and get that of
    their centre here."""
    d = pl.read_parquet(RAW / f"monitoring/{file}{what}.parquet").with_columns(listed=pl.col("lat") != "")
    if file != "transects":
        return d
    c = pl.read_parquet(RAW / "monitoring/transects_places.parquet").select("namedPlaceId", "lat", "lon")
    return d.drop("lat", "lon").join(c, on="namedPlaceId")


def catch(kind, merge):
    """Records by species, place, square and year."""
    file, first, last = SERIES[kind][:3]
    d = read(file).filter(
        pl.col("lat") != "", pl.col("speciesScientificName") != "", pl.col("year").is_between(first, last)
    )
    return place(d, kind).with_columns(
        species=pl.col("speciesScientificName").replace(known()).replace(merge),
        year=pl.col("year").cast(pl.Int32),
    )


def place(d, kind):
    n, e = (pl.col(c).cast(pl.Float64).cast(pl.Int32) for c in ("lat", "lon"))
    k = 10 if kind == "nocturna" else 1
    name = pl.col("namedPlaceId") if kind == "transects" else pl.format(kind + " {}:{}", n, e)
    return d.with_columns(place=name, n=n // k, e=e // k)


def effort(kind):
    """Nights, days or walks by place and year."""
    file, first, last, least = SERIES[kind][:4]
    v = read(file, "_visits")
    v = v.filter(pl.col("lat") != "", pl.col("year").is_between(first, last))
    if file == "transects":
        h = pl.col("documentId").n_unique().cast(pl.Float64)
        return place(v, kind).group_by("place", "n", "e", "year").agg(h=h).filter(pl.col("h") >= least)
    begin, end = (pl.col(c).str.slice(0, 10).str.to_date(strict=False) for c in ("begin", "end"))
    v = place(v.unique("gatheringId"), kind).with_columns(days=(end - begin).dt.total_days())
    if file == "nocturna":
        h = pl.col("days").clip(1, 31).sum()
    else:  # what the form says, or one for a form of one day; a place where that is often missing is left out
        f = pl.read_parquet(RAW / "monitoring/nafi_facts.parquet").filter(
            ~pl.col("fact").str.contains("Census")
        )
        f = f.group_by("gatheringId").agg(said=pl.col("value").cast(pl.Float64, strict=False).max())
        v = v.join(f, on="gatheringId", how="left")
        v = v.with_columns(days=pl.col("said").fill_null(pl.when(pl.col("days") <= 1).then(1.0)))
        h = pl.when(pl.col("days").is_not_null().mean() > 0.9).then(pl.col("days").sum())
    return v.group_by("place", "n", "e", "year").agg(h=h.cast(pl.Float64)).filter(pl.col("h") >= least)


def without(d, merge=None):
    """The observations without the records that are rows of the schemes."""
    gone = pl.concat(
        [catch(k, merge or {}).filter("listed").select("species", "n", "e", "year", "records") for k in KINDS]
    )
    # and what the schemes have on the border of a square, which is in the observations by the square with most of it
    b = sources.border().filter(pl.col("coll").str.extract(r"(HR\.\d+)$").is_in(COLLECTIONS))
    b = b.with_columns(pl.col("species").replace(merge or {})).rename({"n_records": "records"})
    gone = pl.concat([gone, b.select(gone.columns)], how="vertical_relaxed")
    gone = gone.group_by("species", "n", "e", "year").agg(pl.col("records").sum())
    d = d.join(gone, on=["species", "n", "e", "year"], how="left")
    return (
        d.with_columns(n_records=pl.col("n_records") - pl.col("records").fill_null(0))
        .filter(pl.col("n_records") > 0)
        .drop("records")
    )


def rows(sq, sp, group, first, step, merge=None):
    """Rows of the schemes: square s, period t, kind, place, h = log effort (centred), Y found, M covered by the scheme
    (both rows x species). group: of the species."""
    y = pl.concat([effort(k).with_columns(kind=pl.lit(i)) for i, k in enumerate(KINDS)])
    y = y.join(sq, on=["n", "e"]).sort("kind", "place", "year").with_row_index("i")
    c = pl.concat([catch(k, merge or {}).select("species", "place", "year") for k in KINDS]).unique()
    c = c.join(
        y.with_columns(pl.col("year").cast(pl.Int32)).select("i", "place", "year"), on=["place", "year"]
    )
    c = c.join(sp.with_row_index("a").select("a", "species"), on="species")
    Y = np.zeros((len(y), len(sp)), np.uint8)
    Y[c["i"].to_numpy(), c["a"].to_numpy()] = 1
    h = y.select(pl.col("h").log() - pl.col("h").log().mean().over("kind")).to_series().to_numpy()
    kind = y["kind"].to_numpy()
    return {
        "s": y["s"].to_numpy().astype(np.int64),
        "t": ((y["year"] - first) // step).to_numpy(),
        "year": y["year"].to_numpy(),
        "kind": kind,
        "place": (y["place"].rank("dense") - 1).to_numpy().astype(np.int64),
        "h": h,
        "Y": Y,
        "M": np.stack([group == GROUPS.index(x[4]) for x in SERIES.values()])[kind],
    }
