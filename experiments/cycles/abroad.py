"""Do the cycles show in the neighbouring countries? abroad.py [fetch]  ->  data/runs/cycles/abroad.csv, a table,
and output/cycles/abroad.png

Yearly records from GBIF, of the likely species and of ordinary ones of the same families. There is no effort for squares here, only the
records of all Lepidoptera of the year, so the measure is simple: the mean of log((records + 0.5) / all) in even years against that
of the odd neighbours on both sides, over 1995 to 2025. Ordinary species tell how much that varies by chance.
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import polars as pl
import requests

from species_maps import names
from species_maps.paths import OUTPUT, RUNS

FILE = RUNS / "cycles/abroad.csv"
COUNTRIES = "SE", "NO", "EE", "DK"
LEPIDOPTERA = 797
BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"  # the names of GBIF
FIRST, LAST = 1995, 2025
ORDINARY = 250


def ask(path, **params):
    for k in range(8):
        r = requests.get("https://api.gbif.org/v1/" + path, params=params, timeout=60)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(float(r.headers.get("Retry-After", 3 * (k + 1))))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(path)


def years(key, country):
    x = ask(
        "occurrence/search",
        taxonKey=key,
        country=country,
        year="1990,2026",
        facet="year",
        facetLimit=60,
        limit=0,
    )
    return [(int(c["name"]), c["count"]) for f in x["facets"] for c in f["counts"]]


def one(species):
    """All names of GBIF that read the same: it has some species twice, under two authors, each with records of its own."""
    m = ask("species/match", name=species, kingdom="Animalia", order="Lepidoptera")
    if m.get("rank") != "SPECIES":
        return []
    same = ask("species", name=m["canonicalName"], datasetKey=BACKBONE, limit=50)["results"]
    same = [x for x in same if x.get("rank") == "SPECIES" and x.get("order") == "Lepidoptera"]
    keys = {m.get("acceptedUsageKey", m["usageKey"])} | {x.get("acceptedKey", x["key"]) for x in same}
    return [(species, m["canonicalName"], c, y, n) for c in COUNTRIES for y, n in years(sorted(keys), c)]


def fetch():
    t = pl.read_csv(OUTPUT / "cycles/2_2.csv")
    family = pl.read_csv(names.PATH).unique("name").select("family", species="name")
    t = t.join(family, on="species", how="left")
    likely = t.filter(pl.col("p_cycle") > 0.5)
    rest = t.filter((pl.col("p_cycle") < 0.05) & pl.col("family").is_in(likely["family"].implode()))
    rest = rest.filter(pl.col("finds").is_between(30, 1500)).sample(ORDINARY, seed=0)
    with ThreadPoolExecutor(4) as pool:
        got = [r for x in pool.map(one, [*likely["species"], *rest["species"]]) for r in x]
    got += [("all", "Lepidoptera", c, y, n) for c in COUNTRIES for y, n in years(LEPIDOPTERA, c)]
    pl.DataFrame(got, ["species", "gbif", "country", "year", "records"], orient="row").write_csv(FILE)


def contrast(n, total):
    """Even years against the mean of the odd years next to them, and the share of even years on the side of the sum."""
    x = np.log((n + 0.5) / total)
    k = np.arange(1, len(x) - 1)
    d = (x[k] - (x[k - 1] + x[k + 1]) / 2) * np.where((FIRST + k) % 2 == 0, 1, -1)
    m = d.mean()
    return m, (d * np.sign(m) > 0).mean()


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch()
    g = pl.read_csv(FILE)
    t = pl.read_csv(OUTPUT / "cycles/2_2.csv")
    p = dict(zip(t["species"], t["p_cycle"], strict=True))
    axis = np.arange(FIRST, LAST + 1)

    def series(species, country):
        x = dict(
            g.filter((pl.col("species") == species) & (pl.col("country") == country))
            .select("year", "records")
            .rows()
        )
        return np.array([x.get(y, 0) for y in axis], float)

    for c in COUNTRIES:
        total, null, likely = series("all", c), [], []
        for s in g["species"].unique(maintain_order=True):
            n = series(s, c)
            if s != "all" and n.sum() >= 40 and (n > 0).sum() >= 8:
                (likely if p[s] > 0.5 else null).append((s, n, *contrast(n, total)))
        size = np.array([x[1].sum() for x in null])
        m0 = np.array([x[2] for x in null])
        print(
            f"\n{c}: {len(null)} ordinary species, sd of the contrast {m0.std():.2f}, 95% within {np.quantile(np.abs(m0), 0.95):.2f}"
        )
        for s, n, m, same in sorted(likely, key=lambda x: -abs(x[2])):
            near = np.abs(np.log(size / n.sum())) < 1  # ordinary species with as many records
            q = (1 + (np.abs(m0[near]) >= abs(m)).sum()) / (1 + near.sum())
            print(
                f"  {s:26s} {int(n.sum()):6d} records  {'even' if m > 0 else 'odd ':4s} years, ratio {np.exp(abs(m)):5.1f}  "
                f"years on that side {same:.0%}  as strong among {near.sum()} ordinary {q:.3f}"
            )

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from draw import EVEN, ODD

    show = "Crambus heringiellus", "Crambus alienellus", "Crambus hamella", "Dichomeris juniperella"
    places = {"SE": "Sweden", "NO": "Norway", "EE": "Estonia", "DK": "Denmark"}
    fig, axs = plt.subplots(len(show), 4, figsize=(12, 8), sharex=True, squeeze=False)
    for ax, (s, c) in zip(axs.flat, [(s, c) for s in show for c in places], strict=True):
        n, total = series(s, c), series("all", c)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=7)
        ax.set_title(f"{s}, {places[c]}: {int(n.sum())}", fontsize=8, loc="left")
        if n.sum() < 40:
            ax.text(
                0.5, 0.5, "too few records", transform=ax.transAxes, ha="center", fontsize=8, color="#777777"
            )
            ax.set_yticks([])
            continue
        y = 1e5 * n / total
        color = [EVEN if k % 2 == 0 else ODD for k in axis]
        ax.vlines(axis, 0, y, colors=color, lw=2.5)
        ax.scatter(axis, y, c=color, s=9, zorder=3)
        ax.set_ylim(0, 1.08 * np.sort(y)[-2])  # one early year with few records in all may go over
    fig.text(
        0.01,
        0.005,
        "Records for 100,000 of all Lepidoptera in the year (GBIF). Blue: even years, orange: odd years",
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.025, 1, 1))
    fig.savefig(OUTPUT / "cycles/abroad.png", dpi=110)
