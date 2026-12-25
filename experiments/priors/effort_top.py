"""What would a well-searched square have? Four answers for E* per component and square, written to effort_top.parquet.

now       the plane of average squares, lifted to the best one (the package)
quantile  0.95 quantile of log count, as a quadratic surface
chao      Chao2 estimate of all species, from those seen in one or two years only, in squares with a nearly full list;
          a quadratic surface through these
records   mgcv: log count = surface + smooth of log(records), predicted at the same high number of records everywhere
"""

import subprocess

import engine as g
import numpy as np
import polars as pl
from scipy.optimize import linprog

from species_maps import sources

R = """
suppressMessages({library(mgcv); library(arrow)})
a <- commandArgs(TRUE); d <- as.data.frame(read_parquet(a[1])); q <- as.data.frame(read_parquet(a[2]))
out <- do.call(rbind, parallel::mclapply(split(d, d$component), function(x) {
  m <- gam(count ~ s(e, n, k = 12) + s(lr, k = 8), data = x, family = nb(link = "log"), method = "REML")
  q$lr <- quantile(x$lr, 0.98); data.frame(component = x$component[1], n = q$n, e = q$e, expected = as.numeric(predict(m, q, type = "response")))
}, mc.cores = 3))
write_parquet(out, a[3])
"""


def quad(d):
    n, e = (d["n"].to_numpy() - 700) / 50, (d["e"].to_numpy() - 340) / 20
    return np.column_stack([np.ones(len(n)), n, e, n * n, n * e, e * e])


def quantile_fit(X, y, tau):
    n, p = X.shape
    c = np.r_[np.zeros(p), np.full(n, tau), np.full(n, 1 - tau)]
    from scipy.sparse import csr_matrix, eye, hstack

    A = hstack([csr_matrix(X), eye(n), -eye(n)]).tocsr()
    return linprog(c, A_eq=A, b_eq=y, bounds=[(None, None)] * p + [(0, None)] * (2 * n), method="highs").x[:p]


def main():
    seen = pl.read_parquet(g.RUN / "effort_seen.parquet")
    now = pl.read_parquet(g.RUN / "effort_grid.parquet").with_columns(method=pl.lit("now"))
    squares = pl.read_parquet(g.RUN / "squares.parquet")
    share = pl.read_parquet(g.RUN / "shares.parquet")
    d = sources.load("laji_latest").filter(pl.col("year").is_between(2000, 2026))
    years = d.group_by("species", "grp", *g.KEYS).agg(
        k=pl.col("year").n_unique(), r=pl.col("n_records").sum()
    )
    per = (
        years.join(share, on="grp")
        .group_by("component", *g.KEYS)
        .agg(
            s=pl.col("share").sum(),
            f1=pl.col("share").filter(pl.col("k") == 1).sum(),
            f2=pl.col("share").filter(pl.col("k") == 2).sum(),
            records=(pl.col("share") * pl.col("r")).sum(),
        )
        .with_columns(chao=pl.col("s") + pl.col("f1") ** 2 / (2 * pl.col("f2")).clip(0.5))
        .with_columns(complete=pl.col("s") / pl.col("chao"))
    )
    out = [now]
    for (c,), x in seen.partition_by("component", as_dict=True).items():
        b = quantile_fit(quad(x), np.log(x["count"].to_numpy() + 0.1), 0.95)
        out.append(
            squares.with_columns(
                component=pl.lit(c), expected=pl.Series(np.exp(quad(squares) @ b)), method=pl.lit("quantile")
            )
        )
        good = per.filter(
            (pl.col("component") == c)
            & (pl.col("complete") > 0.75)
            & (pl.col("s") > pl.col("s").median() * 2)
        )
        b = np.linalg.lstsq(quad(good), np.log(good["chao"].to_numpy()), rcond=None)[0]
        out.append(
            squares.with_columns(
                component=pl.lit(c), expected=pl.Series(np.exp(quad(squares) @ b)), method=pl.lit("chao")
            )
        )
        print(
            c,
            "nearly full lists by zone",
            dict(good.group_by(z=pl.col("n") // 20 * 20).len().sort("z").iter_rows()),
        )
    (g.WORK / "eff.R").write_text(R)
    per.select(
        "component", *g.KEYS, count=pl.col("s").round().cast(pl.Int32), lr=pl.col("records").clip(0.1).log()
    ).write_parquet(g.WORK / "eff_in.parquet")
    subprocess.run(
        [
            "Rscript",
            *(str(g.WORK / f) for f in ("eff.R", "eff_in.parquet", "gridsq.parquet", "eff_out.parquet")),
        ],
        check=True,
    )
    out.append(pl.read_parquet(g.WORK / "eff_out.parquet").with_columns(method=pl.lit("records")))
    cols = ["method", "component", *g.KEYS, "expected"]
    out = pl.concat(
        o.select(
            pl.col("method", "component").cast(pl.String),
            pl.col(g.KEYS).cast(pl.Int32),
            pl.col("expected").cast(pl.Float64),
        )
        for o in out
    )
    out.write_parquet(g.WORK / "effort_top.parquet")
    return out.select(cols), seen


if __name__ == "__main__":
    out, seen = main()
    pl.Config.set_tbl_rows(60), pl.Config.set_tbl_cols(20), pl.Config.set_tbl_formatting("ASCII_MARKDOWN")
    z = (pl.col("n") // 20 * 20).alias("zone")
    top = seen.group_by("component", z).agg(best5=pl.col("count").top_k(5).mean().round(0))
    tab = (
        out.group_by("component", z, "method")
        .agg(pl.col("expected").mean())
        .pivot("method", index=["component", "zone"], values="expected")
    )
    print(
        tab.join(top, on=["component", "zone"])
        .with_columns(pl.selectors.float().round(0))
        .sort("component", "zone")
    )
