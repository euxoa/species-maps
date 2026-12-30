"""The web site: the page in web/ and two data files, in output/web/.

meta.json     squares, outline, and for each species its names, groups, numbers and dots
patterns.gz   the maps as patterns and loadings, one byte a number (see pack)

The model gives a map for each species and period (spacetime/maps.py). They are sums of few patterns on the logit scale, so
the browser gets those and computes the maps. No server is needed, only something that serves files.
"""

import gzip
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import pdist
from scipy.special import expit

from . import draw, grid, names, sources
from .paths import OUTPUT, RAW, ROOT, STATIC
from .spacetime.change import EARLY, LATE, fade
from .spacetime.data import KNOWN, STEP, Y0
from .spacetime.maps import ENOUGH
from .spacetime.maps import FILE as MAPS
from .spacetime.schemes import COVERED
from .spacetime.schemes import GROUPS as KINDS

PAGE = ROOT / "web"
OUT = OUTPUT / "web"
GROUPS = {  # families, lists of static/site_species.csv or "family list"; the texts are in web/app.js
    "easy": ["easy"],
    "butterflies": ["Papilionidae", "Hesperiidae", "Pieridae", "Nymphalidae", "Lycaenidae"],
    "owlets": ["Noctuidae", "Erebidae macros"],  # Noctuidae in the old sense
    "geometers": ["Geometridae"],
    "others": ["Hepialidae", "Cossidae", "Limacodidae", "Zygaenidae", "Sesiidae", "Uraniidae"]
    + ["Sphingidae macros"],
    "tortricoidea": ["Tortricidae"],
    "pyraloidea": ["Pyralidae", "Crambidae"],
    "gelechioidea": [
        "Autostichidae",
        "Oecophoridae",
        "Lypusidae",
        "Depressariidae",
        "Cosmopterigidae",
        "Gelechiidae",
        "Elachistidae",
        "Batrachedridae",
        "Coleophoridae",
        "Momphidae",
        "Blastobasidae",
        "Stathmopodidae",
        "Scythrididae",
    ],
    "micros": [
        "Micropterigidae",
        "Eriocraniidae",
        "Prodoxidae",
        "Incurvariidae",
        "Heliozelidae",
        "Adelidae",
        "Tischeriidae",
        "Nepticulidae",
        "Opostegidae",
        "Psychidae",
        "Tineidae",
        "Roeslerstammiidae",
        "Bucculatricidae",
        "Gracillariidae",
        "Yponomeutidae",
        "Argyresthiidae",
        "Plutellidae",
        "Glyphipterigidae",
        "Ypsolophidae",
        "Praydidae",
        "Lyonetiidae",
        "Urodidae",
        "Choreutidae",
        "Schreckensteiniidae",
        "Douglasiidae",
        "Alucitidae",
        "Epermeniidae",
        "Pterophoridae",
    ],
    "twoyear": ["two-year"],  # those of static/site_species.csv, from experiments/cycles
}
FEW = 10  # squares; with fewer, a new square can change the map a lot. Micros need as many to be on the page
STANDING, MOVING, DOUBT = (
    60,
    16,
    20,
)  # patterns of the maps, of their changes in time, and of the uncertainty of change
RECENT = 2021
DOTS = 1.4, 3.3  # diameter in squares: on a map, and where there is no map
STEADY = (
    2015,
    3,
)  # a filled dot: found in at least so many years since then; else a ring. The texts are in web/app.js
SPLIT = {old: new for new, old in KNOWN["merge"].items()}  # the records of the first include the second


def build(out: Path = OUT) -> Path:
    meta, packed = data()
    meta["built"] = built()
    shutil.copytree(PAGE, out, dirs_exist_ok=True)
    packed = gzip.compress(packed, mtime=0)
    content = [json.dumps(meta).encode(), packed, *(f.read_bytes() for f in sorted(PAGE.iterdir()))]
    meta["version"] = hashlib.sha256(b"".join(content)).hexdigest()[:10]
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    (out / "patterns.gz").write_bytes(packed)
    (out / "index.html").write_text(versioned((PAGE / "index.html").read_text(), meta["version"]))
    return out


def built() -> dict:
    """The day and the commit, for the foot of the page. Commit before building: with uncommitted changes there is no link."""
    git = lambda *args: subprocess.run(
        ["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE, text=True
    ).stdout.strip()
    return {
        "date": date.today().isoformat(),
        "commit": git("rev-parse", "--short=7", "HEAD"),
        "clean": not git("status", "--porcelain", "--untracked-files=no"),
    }


def versioned(page: str, version: str) -> str:
    """Browsers keep files for ten minutes. With the version in the addresses, old code never meets new data."""
    for name in ("app.js", "style.css"):
        page = page.replace(f'"{name}"', f'"{name}?v={version}"')
    return page


def publish() -> str:
    """Push output/web as the only commit of the branch gh-pages, which GitHub Pages serves.

    The working tree and the index of this repo are not touched.
    """
    if not (OUT / "index.html").exists():
        raise SystemExit("no site yet: run `maps web`")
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


def pack(x: np.ndarray, sd: np.ndarray, sure: np.ndarray) -> tuple[dict, bytes]:
    """Logits (map, square, period) and the sd of their change, as patterns times loadings of a byte each.

    x = level + standing patterns + own curve + moving patterns; log sd = level + patterns, for the maps in `sure`.
    Each part is a matrix, row after row, each row with a factor of its own; the factors and levels are in the first dictionary.
    """
    A, S, T = x.shape
    middle = x.mean(2)
    level = middle.mean(1)
    u, d, v = np.linalg.svd(middle - level[:, None], full_matrices=False)
    moving = x - middle[..., None]
    own = moving.mean(1)
    moving = (moving - own[:, None]).reshape(A, S * T)
    q = np.linalg.eigh(moving @ moving.T)[1][:, ::-1][:, :MOVING]
    doubt = np.log(np.maximum(sd[sure], 1e-3))
    base = doubt.mean(1)
    a, b, c = np.linalg.svd(doubt - base[:, None], full_matrices=False)
    parts = {
        "standing": v[:STANDING],
        "loadings": (u * d)[:, :STANDING].T,
        "moving": (q.T @ moving).reshape(MOVING, S, T).transpose(0, 2, 1).reshape(MOVING * T, S),
        "changes": q.T,
        "own": own.T,
        "doubt": c[:DOUBT],
        "doubts": (a * b)[:, :DOUBT].T,
    }
    sizes, raw = {}, []
    for name, m in parts.items():
        f = np.maximum(np.abs(m).max(1), 1e-9) / 127
        raw.append(np.rint(m / f[:, None]).astype(np.int8).tobytes())
        sizes[name] = {"rows": m.shape[0], "columns": m.shape[1], "factors": [float(f"{y:.4g}") for y in f]}
    round3 = lambda y: [round(float(z), 3) for z in y]
    return {"parts": sizes, "level": round3(level), "base": round3(base)}, b"".join(raw)


def marks(field: pl.DataFrame | None, finds: pl.DataFrame, years: pl.DataFrame) -> list[tuple[int, int, int]]:
    """Finds to mark on a map, as (e, n, 1 if steady else 0): those the model did not expect, all of them if there is no field.

    Every steady one gets a mark, as it may be a population of its own, and others, the least expected first, only while there
    are fewer than MAX_DOTS. finds: squares; years: all squares and years of the species.
    """
    count = years.filter(pl.col("year") >= STEADY[0]).group_by("n", "e").agg(k=pl.col("year").n_unique())
    x = finds.join(count, on=["n", "e"], how="left").with_columns(
        steady=(pl.col("k").fill_null(0) >= STEADY[1]).cast(pl.Int8)
    )
    if field is not None:
        x = x.join(field, on=["n", "e"]).filter(pl.col("p") < draw.SURPRISING_P)
        x = x.sort(-pl.col("steady"), "p", "n", "e").head(max(draw.MAX_DOTS, x["steady"].sum()))
    return x.sort("n", "e").select("e", "n", "steady").rows()


def data() -> tuple[dict, bytes]:
    z = np.load(MAPS)
    at = {k: i for i, k in enumerate(z["species"])}
    t = species(z)
    years = lambda fit: [k for k in (fit + "_0", fit + "_1") if k in at]
    fits = [k for r in t.filter("mapped").iter_rows(named=True) for k in (r["species"], *years(r["species"]))]
    row = {k: i for i, k in enumerate(fits)}
    ix = [at[k] for k in fits]
    kind = z["group"]
    x, sd, sq, size = (z[k][ix] for k in ("x", "sd", "sq", "size"))
    x = x.astype(np.float32)
    sure = np.flatnonzero((sq >= ENOUGH) & ~np.isin(fits, list(SPLIT.values())))
    patterns, packed = pack(x, sd, sure)
    p = expit(x)
    now, then = p[..., LATE].mean(2), p[..., EARLY].mean(2)
    ratio = (x[..., LATE].mean(2) - x[..., EARLY].mean(2)) / np.maximum(sd, 1e-3)
    net = ((now - then) * fade(ratio)).mean(1)
    squares = z["ne"]
    seen = sources.load("laji_latest").select("species", "n", "e", "year").unique()
    seen = {k[0]: v for k, v in seen.partition_by("species", as_dict=True).items()}
    where = pl.DataFrame({"n": squares[:, 0], "e": squares[:, 1]})
    doubted = {k: i for i, k in enumerate(sure.tolist())}
    assumed = {
        k for k in fits if KINDS[kind[at[k]]] not in COVERED
    }  # no scheme fixes the level of their change

    def one_map(fit: str, record: str, parity: int | None = None) -> dict:
        d = seen[record]
        if parity is not None:
            d = d.filter(pl.col("year") % 2 == parity)
        recent = d.filter(pl.col("year") >= RECENT).select("n", "e").unique()
        out = {"seen": d.select("n", "e").n_unique(), "recent": recent.height, "map": row.get(fit)}
        if (i := out["map"]) is None:
            return out | {"dots": marks(None, d.select("n", "e").unique(), seen[record])}
        field = where.with_columns(p=pl.Series(now[i])).cast({"n": d["n"].dtype, "e": d["e"].dtype})
        out["dots"] = marks(field, recent, seen[record])
        if i in doubted:
            ratio = np.log(size[i][1] / size[i][0])
            clear = bool(abs(ratio.mean()) > 2 * ratio.std(ddof=1))
            out |= {"doubt": doubted[i], "net": round(float(net[i]), 4), "clear": clear}
            out["range"] = np.rint(size[i].mean(1)).astype(int).tolist()
        return out

    mapped = [k for k in t.filter("mapped")["species"]]
    order = likeness_order(now[[row[k] for k in mapped]] ** draw.GAMMA)
    place = {k: int(order[i]) for i, k in enumerate(mapped)}
    out = []
    for r in t.iter_rows(named=True):
        k = r["species"]
        s = {c: r[c] for c in ("mx", "name", "fi", "sv", "en", "family")} | {"fit": k.replace(" ", "_")}
        s |= one_map(k, k)
        s["also"] = sorted({k, r["book_name"]} - {r["name"], None})
        s["groups"] = groups(r["family"], r["list"], r["two_year"])
        if k in place:
            s |= {"place": place[k], "mean": round(float(now[row[k]].mean()), 4)}
        if k in assumed and "doubt" in s:
            s["assumed"] = True
        if k in SPLIT:
            s["with"] = SPLIT[k]
        if k in SPLIT.values():
            s["split"] = next(x for x, y in SPLIT.items() if y == k)
        if two := years(k):
            s["years"] = {("even", "odd")[int(f[-1])]: one_map(f, k, int(f[-1])) for f in two}
        out.append(s)
    families = t.unique("family", keep="first", maintain_order=True).select(
        "family", "family_fi", "family_sv", "family_en"
    )
    meta = {
        "years": [Y0, Y0 + STEP * x.shape[2] - 1],
        "first": Y0,
        "step": STEP,
        "downloaded": max((d.name[5:] for d in RAW.glob("laji_20*-*-*") if d.is_dir()), default=None),
        "few": FEW,
        "extent": draw.EXTENT,
        "gamma": draw.GAMMA,
        "dot_size": DOTS,
        "squares": squares[:, ::-1].tolist(),
        "border": [
            r.select(pl.col("e", "n").round(2)).rows()
            for r in grid.border().partition_by("ring", maintain_order=True)
        ],
        "families": {r[0]: dict(zip(("fi", "sv", "en"), r[1:])) for r in families.iter_rows()},
        "groups": [g for g in GROUPS if any(g in s["groups"] for s in out)],
        "patterns": patterns,
        "species": out,
    }
    return meta, packed


def groups(family: str, of_list: str, two_year: bool = False) -> list[str]:
    """The groups of the selector on the page that a species belongs to. They may overlap."""
    of = {family, of_list, f"{family} {of_list}"} | ({"two-year"} if two_year else set())
    return [g for g, members in GROUPS.items() if of & set(members)]


def species(z) -> pl.DataFrame:
    """The species of the page: those of the lists, and all with FEW squares or more. With their names."""
    now = pl.read_csv(names.PATH)
    ids = pl.concat(
        [
            pl.read_csv(STATIC / "taxa_lepidoptera.csv").select("species", "mx"),
            now.select("mx", species="name").select("species", "mx"),
        ]
    ).unique("species", keep="first")
    fitted = pl.DataFrame({"species": z["species"], "sq": z["sq"]}).filter(
        ~pl.col("species").str.contains("_")
    )
    lists = pl.read_csv(STATIC / "site_species.csv")
    known = sources.load("laji_latest")["species"].unique()
    lists = lists.filter(pl.col("species").is_in(known.implode())).select(
        "species", "list", "two_year", "book_name"
    )
    t = pl.concat([lists["species"], fitted.filter(pl.col("sq") >= FEW)["species"]]).unique().to_frame()
    return (
        t.join(lists, on="species", how="left")
        .with_columns(pl.col("list").fill_null(""), pl.col("two_year").fill_null(0) == 1)
        .with_columns(mapped=pl.col("species").is_in(fitted["species"].to_list()))
        .join(ids, on="species")
        .join(now, on="mx")
        .sort("order", "species")
    )


def likeness_order(shades: np.ndarray) -> np.ndarray:
    """The place of each map in an order where neighbours look alike, by the measure of alike() in web/app.js."""
    size = np.sqrt((shades**2).sum(axis=1)) + 1e-9
    i, j = np.triu_indices(len(shades), 1)
    d = pdist(shades, "sqeuclidean") / (size[i] * size[j])
    return np.argsort(leaves_list(linkage(d, "average", optimal_ordering=True)))
