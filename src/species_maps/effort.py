"""Observer effort of a square, as the number of species recorded there.

With method "count" that is all there is: species of the same grp in the square.

With "topics", families are first split softly into components by topic modelling (LDA) of
records per square and family. In the 2024 data the three components were roughly night-flying,
easy or day-flying, and difficult families, reflecting different kinds of observers. Each species
seen counts towards the components by its family's shares, and the effort behind a species is
the mix of the component counts with its own family's shares. The species itself is not counted.
"""

import numpy as np
import polars as pl
from sklearn.decomposition import LatentDirichletAllocation

KEYS = ["n", "e"]
NEARLY_FULL = 0.75  # a list is nearly complete when it has this share of the estimated full number


def family_topics(d: pl.DataFrame, topics: int, seed: int = 1234) -> pl.DataFrame:
    """Shares P(component | family) as long rows (grp, component, share)."""
    counts = (
        d.group_by(*KEYS, "grp").agg(pl.col("n_records").sum()).sort(*KEYS, "grp")
        .pivot("grp", index=KEYS, values="n_records").fill_null(0)
    )  # fmt: skip
    families = [c for c in counts.columns if c not in KEYS]
    lda = LatentDirichletAllocation(
        topics,
        doc_topic_prior=1.0,
        topic_word_prior=0.01,
        max_iter=200,
        random_state=seed,
        n_jobs=-1 if len(counts) > 1000 else 1,
    ).fit(counts.select(families).to_numpy())
    share = lda.components_ / lda.components_.sum(axis=0)
    order = np.argsort(-lda.components_.sum(axis=1))  # largest first, so that names are stable
    return pl.concat(
        pl.DataFrame({"grp": families, "component": f"c{i + 1}", "share": share[k]})
        for i, k in enumerate(order)
    )


def shares(d: pl.DataFrame, method: str, topics: int, borrow: dict[str, str]) -> pl.DataFrame:
    if method == "topics":
        return family_topics(d, topics)
    groups = d["grp"].unique().sort().to_list()
    return pl.DataFrame({"grp": groups, "component": [borrow.get(g, g) for g in groups], "share": 1.0})


def seen(d: pl.DataFrame, share: pl.DataFrame, borrow: dict[str, str]) -> pl.DataFrame:
    """Species count per square and component: (component, n, e, count)."""
    return (
        d.filter(~pl.col("grp").is_in(list(borrow)))
        .select("species", "grp", *KEYS).unique()
        .join(share, on="grp")
        .group_by("component", *KEYS).agg(count=pl.col("share").sum())
        .sort("component", *KEYS)
    )  # fmt: skip


def own(share: pl.DataFrame, borrow: dict[str, str]) -> pl.DataFrame:
    """What a species adds to its own effort where it has been seen: (grp, own)."""
    counted = pl.when(pl.col("grp").is_in(list(borrow))).then(0.0).otherwise(pl.col("share") ** 2)
    return share.group_by("grp").agg(own=counted.sum())


def full_lists(d: pl.DataFrame, share: pl.DataFrame, borrow: dict[str, str], squares: pl.DataFrame):
    """Species count of a well-searched square: (component, n, e, expected).

    How many species a square has in all is estimated from those seen in one or two years only (Chao2):
    the more there are of them, the more is still to be found. Without years, records are counted instead.
    A plane on the log scale is then fitted to the squares where the list is nearly complete.
    """
    times = pl.col("n_records").sum() if d["year"].null_count() else pl.col("year").n_unique()
    once, twice = (pl.col("share").filter(pl.col("times") == k).sum() for k in (1, 2))
    lists = (
        d.filter(~pl.col("grp").is_in(list(borrow)))
        .group_by("species", "grp", *KEYS).agg(times=times)
        .join(share, on="grp")
        .group_by("component", *KEYS).agg(count=pl.col("share").sum(), once=once, twice=twice)
        .with_columns(full=pl.col("count") + pl.col("once") ** 2 / (2 * pl.col("twice")).clip(0.5))
        .sort("component", *KEYS)
    )  # fmt: skip
    return pl.concat(
        squares.select(*KEYS, component=pl.lit(c), expected=_plane(squares, x))
        for (c,), x in lists.partition_by("component", as_dict=True).items()
    ).select("component", *KEYS, "expected")


def _plane(squares: pl.DataFrame, lists: pl.DataFrame) -> pl.Series:
    """exp(a + b n + c e) through the full numbers of nearly complete lists.

    A short list can look complete when only a few easy species have been looked for, so those are left out.
    """
    X = lambda d: d.select(pl.lit(1.0), *(pl.col(k) / 100 for k in KEYS)).to_numpy()
    good = lists.filter(
        pl.col("count") > NEARLY_FULL * pl.col("full"), pl.col("count") > 2 * pl.col("count").median()
    )
    b = np.linalg.lstsq(X(good), np.log(good["full"].to_numpy()), rcond=None)[0]
    return pl.Series(np.exp(X(squares) @ b))
