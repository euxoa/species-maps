"""Mean change from the current maps by zone, for species with over 500 squares."""

import engine as g
import folds
import maps
import polars as pl

if __name__ == "__main__":
    pl.Config.set_tbl_formatting("ASCII_MARKDOWN")
    old = pl.read_parquet(g.RUN / "fields.parquet")
    k = pl.read_parquet(g.RUN / "fits.parquet").filter(pl.col("n_obs") > 500).select("fit", "c_effort")
    sq = pl.read_parquet(g.WORK / "gridsq.parquet")
    top = folds.full_lists(sq)
    shift = pl.concat(
        sq.select(g.KEYS).with_columns(fit=pl.lit(f), up=pl.Series(top["chao"][f] / top["now"][f]).log())
        for f in k["fit"]
    )
    d = old.join(k, on="fit").join(shift, on=["fit", *g.KEYS])
    odds = pl.col("p").clip(1e-9, 1 - 1e-9)
    x = (odds / (1 - odds)).log() + pl.col("c_effort") * pl.col("up")
    d = d.with_columns(old_model_chao=1 / (1 + (-x).exp()))
    for m in ("now", "quantile", "chao"):
        new = pl.read_parquet(maps.OUT / f"fields_{m}.parquet").rename({"p": f"new_model_{m}"})
        d = d.join(new, on=["fit", *g.KEYS])
    cols = [c for c in d.columns if "_model_" in c]
    print(
        d.group_by(zone=pl.col("n") // 20 * 20)
        .agg(pl.col("p").mean().round(3), *[pl.col(c).mean().round(3) for c in cols])
        .sort("zone")
    )
