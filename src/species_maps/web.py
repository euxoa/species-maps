"""A web site of fitted projects: the page in web/ and two data files, in output/web/.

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
GROUPS = {  # families or projects; the texts are in web/app.js
    "easy": ["lepidoptera-2026"],
    "butterflies": ["Papilionidae", "Hesperiidae", "Pieridae", "Nymphalidae", "Lycaenidae"],
    "tortricoidea": ["Tortricidae"],
    "pyraloidea": ["Pyralidae", "Crambidae"],
}
FEW = 10  # squares; with fewer, a new square can change the map a lot


def build(projects: list[Project]) -> Path:
    meta, fields = data(projects)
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


def data(projects: list[Project]) -> tuple[dict, np.ndarray]:
    """The projects must have the same squares, that is, the same observations and years."""
    if len({(p.obs, str(p.years), str(p.draw.dots)) for p in projects}) > 1:
        raise SystemExit("the projects differ in observations, years or dots")
    f = pl.concat(model.fields(p) for p in projects).sort("fit", "n", "e")
    squares = f.select("n", "e").unique().sort("n", "e")
    fits = f["fit"].unique().sort().to_list()
    P = f["p"].to_numpy().reshape(len(fits), squares.height)
    at = {k: i for i, k in enumerate(fits)}
    by_fit = lambda d: {k[0]: v for k, v in d.partition_by("fit", as_dict=True).items()}
    field = by_fit(f)
    seen = by_fit(pl.concat(pl.read_parquet(p.run_dir / "seen.parquet") for p in projects))

    def one_map(fit: str) -> dict:
        d = draw.dots(field.get(fit), seen[fit]).sort("n", "e")
        return {"field": at.get(fit), "seen": seen[fit].height, "dots": d.select("e", "n").rows()}

    t = pl.concat(species(p) for p in projects).sort("order", "fit")
    main = [k for k in t["fit"] if k in at]
    alike, order = similarity(P[[at[k] for k in main]] ** draw.GAMMA)
    row = {k: i for i, k in enumerate(t["fit"])}
    place = {k: i for i, k in enumerate(main)}
    out = []
    for r in t.iter_rows(named=True):
        fit = r["fit"]
        s = {k: r[k] for k in ("fit", "mx", "name", "fi", "sv", "en", "family")} | one_map(fit)
        s["also"] = sorted({r["species"], r["book_name"]} - {r["name"], None})
        s["groups"] = groups(r["family"], r["project"])
        if fit in place:
            i = place[fit]
            s |= {"alike": [row[main[j]] for j in alike[i]], "place": int(order[i])}
            s["mean"] = round(float(P[at[fit]].mean()), 4)
        years = {k: one_map(fit + x) for k, x in (("even", "_0"), ("odd", "_1")) if fit + x in seen}
        out.append(s | ({"years": years} if years else {}))
    families = t.unique("family", keep="first").select("family", "family_fi", "family_sv", "family_en")
    meta = {
        "years": projects[0].years,
        "downloaded": max((d.name[5:] for d in RAW.glob("laji_20*-*-*") if d.is_dir()), default=None),
        "few": FEW,
        "extent": draw.EXTENT,
        "gamma": draw.GAMMA,
        "dot_size": projects[0].draw.dots,
        "squares": squares.select("e", "n").rows(),
        "border": [
            r.select(pl.col("e", "n").round(2)).rows()
            for r in grid.border().partition_by("ring", maintain_order=True)
        ],
        "families": {r[0]: dict(zip(("fi", "sv", "en"), r[1:])) for r in families.iter_rows()},
        "groups": [g for g in GROUPS if any(g in s["groups"] for s in out)],
        "species": out,
    }
    return meta, np.rint(P * 255).astype(np.uint8)


def groups(family: str, project: str) -> list[str]:
    """The groups of the selector on the page that a species belongs to. They may overlap."""
    return [g for g, members in GROUPS.items() if family in members or project in members]


def species(p: Project) -> pl.DataFrame:
    """The species of a project, with their names."""
    t = pl.read_parquet(p.run_dir / "targets.parquet").filter(pl.col("parity") == "all")
    ids = pl.read_csv(STATIC / "taxa_lepidoptera.csv").select("species", "mx")
    book = pl.col("species").replace_strict(p.book_names, default=None, return_dtype=pl.String)
    return (
        t.select("fit", "species", project=pl.lit(p.name), book_name=book)
        .join(ids, on="species")
        .join(pl.read_csv(names.PATH), on="mx")
    )


def similarity(shades: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each map its look-alikes, and its place in an order where neighbours look alike."""
    d = pdist(shades)
    D = squareform(d)
    np.fill_diagonal(D, np.inf)
    place = np.argsort(leaves_list(linkage(d, "average", optimal_ordering=True)))
    return np.argsort(D, axis=1)[:, :ALIKE], place
