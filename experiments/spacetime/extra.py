"""Species added to finished fits: even and odd years of two-year species, and Leptidea juvernica, which the fits have within
L. sinapis. uv run --with torch python extra.py [check]  ->  data/runs/spacetime_extra_<seed>.npz

Everything shared (maps, change patterns, observers, drift) is kept as fitted, and only what belongs to the species is estimated:
a logistic regression with the priors of spacetime.py. Records of the schemes are left out. check: ordinary species again in this
way, against the fits themselves.
"""

import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import polars as pl
import spacetime as st
from fields import ROOT, Fields, full_lists
from scipy.special import expit

import schemes
from species_maps import engine, project

RUNS = range(8)
FEW = 2000.0
SPLIT = "Leptidea juvernica", 7  # period from which it was told apart
FILE = "data/runs/spacetime_cp8_{}_boot.npz"


def presences(d, u, name, parity=None, first=0):
    x = d.filter(pl.col("species") == name)
    if parity is not None:
        x = x.filter(pl.col("year") % 2 == parity)
    x = x.with_columns(t=(pl.col("year") - st.Y0) // st.STEP).select("n", "e", "t").unique()
    y = u.select("n", "e", "t").join(
        x.with_columns(y=1.0), on=["n", "e", "t"], how="left", maintain_order="left"
    )
    return y["y"].fill_null(0).to_numpy(), x.filter(pl.col("t") >= first).select("n", "e").n_unique()


def fit(z, Es, wa, group, y, sq, weight, Lt, change=True, own=None):
    """Loadings of one species, by Newton's method. own: its presences if the counts of effort hold them in other units."""
    us, ut = z["us"], z["ut"]
    E = Es @ wa - (y if own is None else own) * (wa**2).sum()
    F, f = engine.effort_curve(np.maximum(E, 1e-3)), engine.effort_curve(np.array([20.0, 60.0]))
    drift = z["drift"][us, ut, group][:, None] * (f[1] - f[0]) / np.log(3)
    blocks = [np.ones((len(y), 1)), F + drift, z["S"][us], z["R"]]
    prior = [np.r_[1 / 9], 1 / z["G"].var(0), np.full(z["A"].shape[1], 3.0), np.full(z["U"].shape[1], 6.0)]
    if change:
        blocks += [0.7 * Lt[ut], z["D"][us, ut]]
        prior += [np.ones(Lt.shape[1]), np.full(z["C"].shape[1], 3 * (1 + FEW / sq))]
    X, prior = np.column_stack(blocks), np.concatenate(prior)
    mean = np.zeros(X.shape[1])
    mean[0], mean[1:4] = z["b"].mean(), z["G"].mean(0)
    offset, w, c = z["common"][us, ut, group] * change, weight * (E > 1e-6), mean.copy()
    cost = lambda c: (
        (w * (np.logaddexp(0, X @ c + offset) - y * (X @ c + offset))).sum()
        + 0.5 * (prior * (c - mean) ** 2).sum()
    )
    now = cost(c)
    for _ in range(50):
        p = expit(X @ c + offset)
        step = np.linalg.solve(
            (X.T * (w * p * (1 - p))) @ X + np.diag(prior), X.T @ (w * (y - p)) - prior * (c - mean)
        )
        size = 1.0
        while (new := cost(c + size * step)) > now + 1e-9 and size > 1e-4:
            size /= 2
        c, done, now = c + size * step, now - new < 1e-3, new
        if done:
            break
    parts = np.split(c, np.cumsum([b.shape[1] for b in blocks])[:-1])
    out = dict(zip(("b", "G", "A", "U", "own", "C"), parts, strict=False))
    out["b"] = out["b"][0]
    out["own"] = 0.7 * Lt @ out["own"] if change else np.zeros(len(Lt))
    return out | ({} if change else {"C": np.zeros(z["C"].shape[1])})


def jobs(d, sp):
    """name on the site, name in the records, parity, first period, does it change"""
    known, out = set(sp["species"]), []
    for p in "lepidoptera-2026", "macrolepidoptera-2026":
        out += [(f"{n}_{k}", n, k, 0, True) for n in project.load(p).two_year if n in known for k in (0, 1)]
    return [*out, (SPLIT[0], SPLIT[0], None, SPLIT[1], False)]


def main(check):
    sq, sp, u, Y, Es, Wa = st.load()
    d = schemes.without(pl.read_parquet(ROOT / "data/obs/laji_latest.parquet"), {})
    at, group, Lt = {n: i for i, n in enumerate(sp["species"])}, schemes.group(sp), st.time_root()
    ut = u["t"].to_numpy()
    if check:
        pick = np.random.default_rng(0).permutation(
            np.flatnonzero((sp["sq"].to_numpy() >= 30) & (group < 2))
        )[:60]
        todo = [
            (sp["species"][int(a)], int(a), Y[:, a].astype(float), int(sp["sq"][int(a)]), 0, True)
            for a in pick
        ]
    else:
        todo = []
        for name, record, parity, first, change in jobs(d, sp):
            y, n = presences(d, u, record, parity, first)
            if n >= 4:
                todo.append((name, at[st.MERGE.get(record, record)], y, n, first, change))
    for seed in list(RUNS)[: 1 if check else None]:
        z = dict(np.load(ROOT / FILE.format(seed)))
        weight = st.block_weights(sq, u, seed).cpu().numpy()[u["s"].to_numpy()]

        def one(job, z=z, weight=weight):
            _, a, y, n, first, change = job
            return fit(z, Es, Wa[a], group[a], y, n, weight * (ut >= first), Lt, change, Y[:, a])

        with ThreadPoolExecutor(6) as pool:
            fits = list(pool.map(one, todo))
        if check:
            compare(z, todo, fits)
            return
        a = [x[1] for x in todo]
        out = {k: np.array([f[k] for f in fits]) for k in ("b", "G", "A", "U", "C")}
        np.savez(
            ROOT / f"data/runs/spacetime_extra_{seed}.npz", **out, own=np.array([f["own"] for f in fits]).T,
            species=np.array([x[0] for x in todo]), sq=np.array([x[3] for x in todo]), Wa=Wa[a], group=group[a], grp=z["grp"][a],
        )  # fmt: skip
    print(len(todo), "added species, squares", sorted(x[3] for x in todo)[:8], "...")


def compare(z, todo, fits):
    f = Fields(ROOT / FILE.format(0))
    r, late, early = [], [], []
    for (_, a, *_), x in zip(todo, fits, strict=True):
        F = engine.effort_curve(np.maximum(full_lists(z["ne"]) @ z["Wa"][a], 1))
        l = x["b"] + F @ x["G"] + z["S"] @ x["A"] + f.rough @ x["U"]
        p, q = expit(l[:, None] + x["own"] + z["D"] @ x["C"] + f.common(a)), f(a)
        now, then = (lambda v: v[:, 10:].mean(1)), (lambda v: v[:, :3].mean(1))
        r.append((np.corrcoef(now(p), now(q))[0, 1], np.corrcoef(now(p) - then(p), now(q) - then(q))[0, 1]))
        late.append(np.log(now(p).sum() / now(q).sum()))
        early.append(np.log(then(p).sum() / then(q).sum()))
    r = np.array(r)
    print(
        "against the fits: correlation of maps, median and 10%",
        np.quantile(r[:, 0], [0.5, 0.1]).round(3),
        "of changes",
        np.quantile(r[:, 1], [0.5, 0.1]).round(3),
    )
    print(
        "log area ratio now, then: median",
        np.median(late).round(3),
        np.median(early).round(3),
        "sd",
        np.std(late).round(3),
        np.std(early).round(3),
    )


if __name__ == "__main__":
    main(sys.argv[1:] == ["check"])
