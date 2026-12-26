"""Raw files -> data/obs/<name>.parquet, all with the same columns.

species    name as shown on the map
grp        family, or the species set within which observer effort is counted
n, e       YKJ 10 km square
year       null if the source has none
n_records  number of records behind the row
"""

import polars as pl

from .grid import IN_FINLAND
from .paths import OBS, RAW, STATIC

COLUMNS = ["species", "grp", "n", "e", "year", "n_records"]


def _finish(d: pl.DataFrame) -> pl.DataFrame:
    keys = ["species", "grp", "n", "e", "year"]
    return (
        d.with_columns(pl.col("n", "e", "year").cast(pl.Int32))
        .filter(IN_FINLAND)
        .group_by(keys)
        .agg(pl.col("n_records").sum().cast(pl.Int32))
        .select(COLUMNS)
        .sort(keys)
    )


def lepidoptera(raw_file: str) -> pl.DataFrame:
    """laji.fi records of Lepidoptera. Names that are not species (genera, subspecies) are dropped."""
    taxa = pl.read_csv(STATIC / "taxa_lepidoptera.csv").select("species", grp="family")
    raw = pl.read_parquet(RAW / raw_file).rename({"name": "species"})
    return _finish(raw.join(taxa, on="species").filter(pl.col("year").is_not_null()))


def laji_latest() -> pl.DataFrame:
    """The newest download made with `maps fetch`. It is by species already; grp is the family's id.

    Scientific names change, ids do not: names are taken from static/taxa_lepidoptera.csv, as used
    in the species lists of projects, and from the download only for species not in that file.
    A few records have a GBIF id instead of one from laji.fi (names it does not know); they are dropped.
    Records of small areas that cross the border of a square are added (`border`), if they have been fetched.
    """
    raw = _named(pl.read_parquet(_newest("laji") / "*.parquet"))
    if list(RAW.glob("border_20*")):
        raw = pl.concat([raw, border().select(raw.columns)])
    return _finish(raw)


def _newest(kind: str):
    downloads = sorted(p for p in RAW.glob(f"{kind}_20*-*-*") if p.is_dir())
    if not downloads:
        raise SystemExit("nothing downloaded yet: run `maps fetch`")
    return downloads[-1]


def _named(raw: pl.DataFrame) -> pl.DataFrame:
    names = pl.read_csv(STATIC / "taxa_lepidoptera.csv").select("species", species_id="mx")
    return (
        raw.filter(pl.col("species_id").str.starts_with("MX."))
        .join(names, on="species_id", how="left")
        .with_columns(pl.coalesce("species", "name").alias("species"))
        .rename({"family_id": "grp"})
        .drop_nulls(["species", "grp"])
    )


def border() -> pl.DataFrame:
    """Records that laji.fi gives no square, as their area crosses a border: the square with most of it.

    Kept if the bounding box is at most 10 km wide and at least half of it is in that square. Then the species is
    known from the square by other records in 79 to 91% of cases, from its neighbours in 52 to 64%; for ordinary
    records of the same squares these are 77 and 50%. Coarser ones, such as the hidden places of iNaturalist, are not used.
    """
    raw = pl.read_parquet(_newest("border") / "*.parquet")
    ids = pl.col("species_id", "family_id").str.split("/").list.last().replace("", None)
    sides = pl.col("n0", "n1", "e0", "e1").cast(pl.Float64, strict=False)
    d = raw.with_columns(ids, sides, pl.col("name").replace("", None))
    d = d.filter(pl.max_horizontal(pl.col("n1") - pl.col("n0"), pl.col("e1") - pl.col("e0")) <= 10_000)
    share = pl.lit(1.0)
    for new, a, b in ("n", "n0", "n1"), ("e", "e0", "e1"):  # at most 10 km: the box meets two bands at most
        line = (pl.col(a) // 10_000 + 1) * 10_000
        below = ((line - pl.col(a)) / (pl.col(b) - pl.col(a)).clip(1)).clip(0, 1)
        d = d.with_columns((pl.col(a) // 10_000 + (below < 0.5)).cast(pl.Int32).alias(new))
        share = share * pl.max_horizontal(below, 1 - below)
    d = d.filter(share >= 0.5)
    return _named(d.with_columns(pl.col("year", "n_records").cast(pl.Int32)))


def trichoptera_2016() -> pl.DataFrame:
    """Caddisfly records compiled for the book. The e column lacks the leading 3 (25 means 325)."""
    raw = pl.read_csv(
        RAW / "trichoptera_2016.csv", separator=";", null_values=["NA", ""], infer_schema_length=None
    )
    # A location error in the source: these records belong to 669:325, not 659:325.
    misplaced = (pl.col("pohj") == 659) & (pl.col("ita") == 25)
    return _finish(
        raw.drop_nulls(["pohj", "ita"]).select(
            species=pl.concat_str("suku", "laji", separator=" "),
            grp=pl.lit("Trichoptera"),
            n=pl.when(misplaced).then(669).otherwise(pl.col("pohj")),
            e=pl.col("ita") + 300,
            year=pl.col("vuosi").cast(pl.Int32, strict=False),
            n_records=pl.lit(1),
        )
    )


def _hyonteistietokanta(name: str, grp: pl.Expr) -> pl.DataFrame:
    raw = pl.read_csv(RAW / "luomus_2013" / f"{name}.csv", separator=";", infer_schema=False)
    raw = raw.rename(str.strip).with_columns(pl.all().str.strip_chars())
    square = lambda c: pl.col(c).str.slice(0, 3).cast(pl.Int32, strict=False)
    return raw.select(
        species=pl.concat_str("suku", "laji", separator=" "),
        grp=grp,
        n=square("pohjKoord"),
        e=square("itaKoord"),
        year=pl.col("vuosi").cast(pl.Int32) if "vuosi" in raw.columns else pl.lit(None, pl.Int32),
        n_records=pl.lit(1),
    ).drop_nulls(["n", "e"])


def macrolepidoptera_2013() -> pl.DataFrame:
    """Dumps from Matti Virtala's insect database (since merged into laji.fi), 1990-2013.

    Only the species examined for two-year cycles have the year.
    """
    moths, butterflies = pl.lit("other-macros"), pl.lit("rhopalocera")
    is_butterfly = pl.col("suku").is_in(["Erebia", "Pyrgus"])
    old = pl.read_parquet(RAW / "luomus_2013" / "luomus_2013_old_macros.parquet")
    square = pl.col("coordinates10x10").str.split(":").list
    parts = [
        *(
            _hyonteistietokanta(f, moths)
            for f in ("Noctuidae_1990", "Geometridae_1990", "observations_12187", "observations_784990")
        ),
        _hyonteistietokanta("ppobs", butterflies),
        _hyonteistietokanta("Pyralidae_1990", pl.lit("pyralidae")),
        _hyonteistietokanta("biannual", pl.when(is_butterfly).then(butterflies).otherwise(moths)).filter(
            pl.col("year") >= 1990
        ),
        old.filter(pl.col("coordinates10x10") != "").select(
            species=pl.concat_str("genus", "species", separator=" "),
            grp=pl.lit("old-macros"),
            n=square.get(0).cast(pl.Int32),
            e=square.get(1).cast(pl.Int32),
            year=pl.lit(None, pl.Int32),
            n_records=pl.lit(1),
        ),
    ]
    return _finish(pl.concat(parts))


SOURCES = {
    "lepidoptera_2023": lambda: lepidoptera("laji_2023.parquet"),
    "laji_latest": laji_latest,
    "trichoptera_2016": trichoptera_2016,
    "macrolepidoptera_2013": macrolepidoptera_2013,
}


def load(name: str, rebuild: bool = False) -> pl.DataFrame:
    """Observations of a source, built on first use."""
    path = OBS / f"{name}.parquet"
    if rebuild or not path.exists():
        OBS.mkdir(parents=True, exist_ok=True)
        SOURCES[name]().write_parquet(path)
    return pl.read_parquet(path)
