"""Do the maps agree with what was found in the best-searched squares? By zone, top ten squares by effort for each map."""

import engine as g
import maps
import polars as pl

BEST = 10

if __name__ == "__main__":
    pl.Config.set_tbl_formatting("ASCII_MARKDOWN"), pl.Config.set_tbl_rows(80)
    d = pl.concat(x.with_columns(fit=pl.lit(f)) for f, x in g.load().items()).select(
        "fit", *g.KEYS, "other", "obs"
    )
    names = {"current": g.RUN / "fields.parquet"} | {
        m: maps.OUT / f"fields_{m}.parquet" for m in ("now", "quantile", "chao", "records")
    }
    for c, path in names.items():
        d = d.join(pl.read_parquet(path).rename({"p": c}), on=["fit", *g.KEYS])
    common = d.group_by("fit").agg(pl.col("obs").sum()).filter(pl.col("obs") > 100)["fit"]
    z = (pl.col("n") // 20 * 20).alias("zone")
    best = d.filter(pl.col("other").rank("ordinal", descending=True).over("fit", z) <= BEST)

    def show(x, by):
        t = x.group_by(by).agg(
            pl.col("other").median().alias("effort"),
            pl.col("obs").mean().alias("found"),
            *[pl.col(c).mean() for c in names],
        )
        return t.with_columns(pl.selectors.float().round(2)).sort(by.meta.output_name())

    print("species with over 100 squares")
    print(show(best.filter(pl.col("fit").is_in(common.implode())), z))
    band = (pl.col("n") // 5 * 5).alias("band")
    near = d.filter(
        pl.col("other").rank("ordinal", descending=True).over("fit", band) <= BEST, pl.col("n") >= 700
    )
    for f in "Sphinx_pinastri", "Limenitis_populi":
        print(f, "50 km bands, ten best-searched squares in each")
        print(show(near.filter(pl.col("fit") == f), band))
