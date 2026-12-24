"""Observer effort of a square, as the number of species recorded there.

With method "count" that is all there is: species of the same grp in the square.

With "topics", families are first split softly into components by topic modelling (LDA) of
records per square and family. In the 2024 data the three components were roughly night-flying,
easy or day-flying, and difficult families, reflecting different kinds of observers. Each species
seen counts towards the components by its family's shares, and the effort behind a species is
the mix of the component counts with its own family's shares.
"""

import numpy as np
import polars as pl
from sklearn.decomposition import LatentDirichletAllocation

KEYS = ["n", "e"]


def family_topics(d: pl.DataFrame, topics: int, seed: int = 1234) -> pl.DataFrame:
    """Shares P(component | family) as long rows (grp, component, share)."""
    counts = (
        d.group_by(*KEYS, "grp").agg(pl.col("n_records").sum()).sort(*KEYS, "grp")
        .pivot("grp", index=KEYS, values="n_records").fill_null(0)
    )  # fmt: skip
    families = [c for c in counts.columns if c not in KEYS]
    lda = LatentDirichletAllocation(
        topics, doc_topic_prior=1.0, topic_word_prior=0.01, max_iter=200, random_state=seed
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
