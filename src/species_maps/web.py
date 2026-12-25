"""A web site of a fitted project: the page in web/ and two data files, in output/web/.

meta.json    squares, outline, and for each species its names, dots and look-alikes
fields.gz    one byte per square, p * 255, map after map in the order of `field` in meta.json

The browser draws the maps. No server is needed, only something that serves files.
"""

import gzip
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import polars as pl
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import pdist, squareform

from . import draw, grid, model, names
from .paths import OUTPUT, RAW, ROOT, STATIC
from .project import Project

PAGE = ROOT / "web"
OUT = OUTPUT / "web"
ALIKE = 6
FEW = 10  # squares; with fewer, a new square can change the map a lot


def build(p: Project) -> Path:
    meta, fields = data(p)
    shutil.copytree(PAGE, OUT, dirs_exist_ok=True)
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    (OUT / "fields.gz").write_bytes(gzip.compress(fields.tobytes(), mtime=0))
    return OUT


def publish() -> str:
    """Push output/web as the only commit of the branch gh-pages, which GitHub Pages serves.

    The working tree and the index of this repo are not touched.
    """
    if not (OUT / "index.html").exists():
        raise SystemExit("no site yet: run `maps web <project>`")
    (OUT / ".nojekyll").touch()  # serve the files as they are
    with tempfile.TemporaryDirectory() as tmp:
        env = os.environ | {"GIT_INDEX_FILE": f"{tmp}/index"}

        def git(*args: str) -> str:
            r = subprocess.run(
                ["git", *args], cwd=ROOT, env=env, check=True, stdout=subprocess.PIPE, text=True
            )
            return r.stdout.strip()

        git(f"--work-tree={OUT}", "add", "--all", "--force", str(OUT))
        commit = git("commit-tree", git("write-tree"), "-m", "The web site, made with `maps web`")
        git("push", "--quiet", "--force", "origin", f"{commit}:refs/heads/gh-pages")
    return commit


def data(p: Project) -> tuple[dict, np.ndarray]:
    f = model.fields(p).sort("fit", "n", "e")
    squares = f.select("n", "e").unique().sort("n", "e")
    fits = f["fit"].unique().sort().to_list()
    P = f["p"].to_numpy().reshape(len(fits), squares.height)
    at = {k: i for i, k in enumerate(fits)}
    field = {k[0]: v for k, v in f.partition_by("fit", as_dict=True).items()}
    seen = {
        k[0]: v
        for k, v in pl.read_parquet(p.run_dir / "seen.parquet").partition_by("fit", as_dict=True).items()
    }

    def one_map(fit: str) -> dict:
        d = draw.dots(field.get(fit), seen[fit]).sort("n", "e")
        return {"field": at.get(fit), "seen": seen[fit].height, "dots": d.select("e", "n").rows()}

    t = species(p)
    main = [k for k in t["fit"] if k in at]
    alike, order = similarity(P[[at[k] for k in main]] ** draw.GAMMA)
    row = {k: i for i, k in enumerate(t["fit"])}
    out = []
    for r in t.iter_rows(named=True):
        s = {k: r[k] for k in ("fit", "mx", "name", "fi", "sv", "en", "family")}
        s |= one_map(r["fit"])
        s["also"] = sorted({r["species"], r["book_name"] or r["species"]} - {r["name"]})
        if r["fit"] in main:
            i = main.index(r["fit"])
            s |= {"alike": [row[main[j]] for j in alike[i]], "place": int(order[i])}
            s["mean"] = round(float(P[at[r["fit"]]].mean()), 4)
        if r["fit"] + "_0" in seen or r["fit"] + "_1" in seen:
            s["years"] = {
                k: one_map(r["fit"] + x) for k, x in (("even", "_0"), ("odd", "_1")) if r["fit"] + x in seen
            }
        out.append(s)
    families = t.unique("family", keep="first").select("family", "family_fi", "family_sv", "family_en")
    meta = {
        "years": p.years,
        "downloaded": max((d.name[5:] for d in RAW.glob("laji_20*-*-*") if d.is_dir()), default=None),
        "few": FEW,
        "extent": draw.EXTENT,
        "gamma": draw.GAMMA,
        "dot_size": p.draw.dots,
        "squares": squares.select("e", "n").rows(),
        "border": [
            r.select(pl.col("e", "n").round(2)).rows()
            for r in grid.border().partition_by("ring", maintain_order=True)
        ],
        "families": {r[0]: dict(zip(("fi", "sv", "en"), r[1:])) for r in families.iter_rows()},
        "species": out,
    }
    return meta, np.rint(P * 255).astype(np.uint8)


def species(p: Project) -> pl.DataFrame:
    """The species of a project in systematic order, with their names."""
    t = pl.read_parquet(p.run_dir / "targets.parquet").filter(pl.col("parity") == "all")
    ids = pl.read_csv(STATIC / "taxa_lepidoptera.csv").select("species", "mx")
    book = pl.concat(
        [
            pl.read_csv(f, columns=["species", "book_name"])
            for f in sorted((ROOT / "projects").glob("lepidoptera*.csv"))
        ]
    ).unique("species", keep="last")
    return (
        t.select("fit", "species")
        .join(ids, on="species")
        .join(pl.read_csv(names.PATH), on="mx")
        .join(book, on="species", how="left")
        .sort("order", "fit")
    )


def similarity(shades: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each map its look-alikes, and its place in an order where neighbours look alike."""
    d = pdist(shades)
    D = squareform(d)
    np.fill_diagonal(D, np.inf)
    place = np.argsort(leaves_list(linkage(d, "average", optimal_ordering=True)))
    return np.argsort(D, axis=1)[:, :ALIKE], place
