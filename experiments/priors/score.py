"""Compare held-out predictions:   python score.py <base variant> <file tag> ..."""

import sys

import engine as g
import polars as pl

pl.Config.set_tbl_rows(40), pl.Config.set_tbl_cols(20), pl.Config.set_tbl_width_chars(170)
pl.Config.set_tbl_formatting("ASCII_MARKDOWN"), pl.Config.set_tbl_hide_column_data_types(True)
ID = ["fit", "i", "obs", "x", "fold"]


def read(tags):
    out = None
    for tag in tags:
        d = pl.concat([pl.read_parquet(f) for f in sorted(g.WORK.glob(f"cv_{tag}_?.parquet"))])
        out = d if out is None else out.join(d.drop("obs", "x", "fold"), on=["fit", "i"])
    return out


def loss(c, clip):
    p = pl.col(c).clip(clip, 1 - clip)
    return -(pl.when(pl.col("obs") > 0).then(p.log()).otherwise((1 - p).log()))


def score(d, base, clip, well_searched):
    variants = [c for c in d.columns if c not in ID]
    n = d.group_by("fit").agg(n=pl.col("obs").sum())
    if well_searched:
        d = d.filter(pl.col("x") > pl.col("x").quantile(0.8).over("fit"))
    tot = d.group_by("fit").agg(loss(c, clip).sum().alias(c) for c in variants).join(n, on="fit")
    size = pl.col("n").bin_intervals(
        [15, 50, 150, 500, 1000],
        labels=["a <=15", "b 16-50", "c 51-150", "d 151-500", "e 501-1000", "f >1000"],
    )
    diff = tot.select("fit", "n", *[pl.col(c) - pl.col(base) for c in variants if c != base], base=base)
    others = [c for c in variants if c != base]
    print(
        f"\nHeld-out log loss per map minus '{base}'; folds {sorted(d['fold'].unique())}; p clipped at {clip}"
        + ("; best-searched fifth of squares" if well_searched else "")
    )
    print(
        diff.group_by(size.alias("squares"))
        .agg(
            pl.len().alias("maps"),
            pl.col("base").mean().round(1),
            *[pl.col(c).mean().round(2) for c in others],
        )
        .sort("squares")
    )
    print(
        pl.DataFrame(
            [
                {
                    "variant": c,
                    "total": round(diff[c].sum(), 1),
                    "se": round(diff[c].std() * len(diff) ** 0.5, 1),
                    "better": round((diff[c] < 0).mean(), 2),
                    "worst": round(diff[c].max(), 1),
                    "best": round(diff[c].min(), 1),
                }
                for c in others
            ]
        )
    )


if __name__ == "__main__":
    d = read(sys.argv[2:])
    for clip, well in (1e-6, False), (1e-3, False), (1e-3, True):
        score(d, sys.argv[1], clip, well)
