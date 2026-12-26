"""Factor model of the raw species x square matrix (years pooled), tested on the same left-out squares as `maps test`.

    logit p[a, s] = b[a] + effort curve[a](E[a, s]) + sum_k A[a, k] S_k(s) + sum_j U[a, j] R_j(s)

S_k are smooth (Gaussian process over the map), R_j are free in each square: what is rough is the observer.
All species are fitted together. In run r a species is hidden in the blocks of fold (r + its group) % 5, so that the
other species of a square are still there, as they are in the present model through the effort.
"""

import argparse
import time

from pathlib import Path

import numpy as np
import polars as pl
import torch

from species_maps import effort as eff
from species_maps import engine, heldout

DATA = str(Path(__file__).parents[2] / "data")
RUNS = DATA + "/runs/"
OBS = DATA + "/obs/laji_latest.parquet"
PROJECTS = ["lepidoptera-2026", "macrolepidoptera-2026", "microlepidoptera-2026"]
SCALES = ((30, 1.0), (8, 0.5), (3, 0.25))
dev = torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def gp_root(xy, scales, rank):
    """Low-rank root L of a sum of Matern 3/2 kernels: L @ N(0, I) is a smooth surface of variance 1."""
    r = np.sqrt(((xy[:, None] - xy[None]) ** 2).sum(-1))
    K = sum(v * (1 + np.sqrt(3) * r / l) * np.exp(-np.sqrt(3) * r / l) for l, v in scales)
    K /= sum(v for _, v in scales)
    w, V = np.linalg.eigh(K)
    w, V = w[::-1][:rank], V[:, ::-1][:, :rank]
    return V * np.sqrt(np.maximum(w, 0))


def load():
    d = pl.read_parquet(OBS).filter(pl.col("year").is_between(2000, 2026))
    grid = pl.read_parquet(RUNS + "lepidoptera-2026/grid.parquet").select("n", "e").unique().sort("n", "e")
    fold = heldout.folds(grid)
    share = pl.read_parquet(RUNS + "lepidoptera-2026/shares.parquet")
    sq = d.select("n", "e").unique().sort("n", "e")
    sp = (
        d.group_by("species", "grp")
        .agg(sq=pl.struct("n", "e").n_unique())
        .filter(pl.col("sq") >= 4)
        .sort("species")
    )
    fold = sq.join(grid.with_columns(fold=pl.Series(fold)), on=["n", "e"], how="left", maintain_order="left")[
        "fold"
    ].to_numpy()
    si = {k: i for i, k in enumerate(sq.iter_rows())}
    ai = {k: i for i, k in enumerate(sp["species"])}
    Y = np.zeros((len(sq), len(sp)), np.float32)
    full = d.select("species", "n", "e").unique()
    for a, n, e in full.iter_rows():
        if a in ai:
            Y[si[n, e], ai[a]] = 1
    comp = sorted(share["component"].unique())
    W = share.pivot("component", index="grp", values="share")
    seen = eff.seen(d, share, {}).pivot("component", index=["n", "e"], values="count").fill_null(0)
    Es = sq.join(seen, on=["n", "e"], how="left", maintain_order="left").select(comp).to_numpy()
    Wa = sp.join(W, on="grp", how="left", maintain_order="left").select(comp).to_numpy()
    E = Es @ Wa.T - Y * (Wa**2).sum(1)
    return sq, sp, Y, E, fold


def basis(E):
    F = engine.effort_curve(np.maximum(E, 1e-3).ravel()).reshape(*E.shape, 3)
    return F.astype(np.float32)


def fit(Y, F, M, L, K, R, steps, lamA=1.0, lamS=1.0, lamR=1.0, seed=0, verbose=False):
    torch.manual_seed(seed)
    S_, A_ = Y.shape
    q = L.shape[1]
    n = lambda *s, sd=0.05: torch.nn.Parameter(sd * torch.randn(*s, device=dev))
    par = dict(
        b=n(A_),
        mu=n(3),
        G=n(A_, 3),
        lg=torch.nn.Parameter(torch.zeros(3, device=dev)),
        A=n(A_, K),
        w=n(q, K),
        U=n(A_, max(R, 1)),
        V=n(S_, max(R, 1)),
        sb=torch.nn.Parameter(torch.zeros(1, device=dev)),
        mb=torch.nn.Parameter(torch.tensor([-6.0], device=dev)),
    )
    par["b"].data += -6.0
    opt = torch.optim.Adam(par.values(), lr=0.03)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 0.05, total_steps=steps, pct_start=0.2)

    def eta():
        g = par["mu"] + par["G"] * par["lg"].exp()
        x = par["b"] + (F * g).sum(-1) + (L @ par["w"]) @ par["A"].T
        return x + par["V"] @ par["U"].T if R else x

    for i in range(steps):
        x = eta()
        nll = (M * (torch.nn.functional.softplus(x) - Y * x)).sum()
        pen = (
            0.5 * (par["G"] ** 2).sum()
            + par["lg"].sum() * A_ * 0
            + 0.5 * lamA * (par["A"] ** 2).sum()
            + 0.5 * lamS * (par["w"] ** 2).sum()
        )
        pen = pen + 0.5 * (((par["b"] - par["mb"]) / 3) ** 2).sum() + 0.5 * (par["lg"] ** 2).sum() * 4
        if R:
            pen = pen + 0.5 * lamR * ((par["U"] ** 2).sum() + (par["V"] ** 2).sum())
        opt.zero_grad()
        (nll + pen).backward()
        opt.step()
        sched.step()
        if verbose and i % 200 == 0:
            print(i, float(nll), float(pen), flush=True)
    with torch.no_grad():
        return torch.sigmoid(eta()).cpu().numpy(), {k: v.detach().cpu().numpy() for k, v in par.items()}


def setup(scales=SCALES, rank=600):
    sq, sp, Y, E, fold = load()
    L = gp_root(sq.select("n", "e").to_numpy().astype(float), scales, rank)
    group = np.random.default_rng(3).integers(0, 5, len(sp))
    t = lambda x: torch.tensor(np.asarray(x), dtype=torch.float32, device=dev)
    return sq, sp, Y, E, fold, group, t(Y), t(basis(E)), t(L), t(E > 1e-9)


def reference(sq, sp):
    """Predictions of the present model as a matrix; NaN where it has none."""
    h = pl.concat([pl.read_parquet(RUNS + f"{p}/heldout.parquet") for p in PROJECTS])
    P = np.full((len(sq), len(sp)), np.nan)
    si = {k: i for i, k in enumerate(sq.iter_rows())}
    ai = {k.replace(" ", "_"): i for i, k in enumerate(sp["species"])}
    for f, n, e, o, p in h.iter_rows():
        if f in ai:
            P[si[n, e], ai[f]] = p
    return P


def table(Y, preds: dict, ok):
    """Mean log loss per species by size class; ok = cells to compare."""
    nobs = Y.sum(0)
    cls = np.digitize(nobs, [16, 51, 151, 501])
    use = ok.any(0)
    out = []
    for c, name in enumerate(["<=15", "16-50", "51-150", "151-500", ">500"]):
        m = use & (cls == c)
        row = {"squares": name, "species": int(m.sum())}
        for k, P in preds.items():
            Q = np.clip(np.nan_to_num(P, nan=0.5), 1e-6, 1 - 1e-6)
            ll = -(np.where(Y > 0, np.log(Q), np.log(1 - Q)) * ok).sum(0)
            row[k] = round(float(ll[m].mean()), 2) if m.any() else None
        out.append(row)
    row = {"squares": "all", "species": int(use.sum())}
    for k, P in preds.items():
        Q = np.clip(np.nan_to_num(P, nan=0.5), 1e-6, 1 - 1e-6)
        row[k] = round(float(-(np.where(Y > 0, np.log(Q), np.log(1 - Q)) * ok).sum(0)[use].mean()), 2)
    out.append(row)
    return pl.DataFrame(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", default="0")
    ap.add_argument("--steps", type=int, default=600)
    ap.add_argument("cfg", nargs="*", help="K,R,lamA,lamS,lamR")
    ap.add_argument("--smooth", action="store_true", help="only long length scales")
    a = ap.parse_args()
    if a.smooth:
        SCALES = ((30, 1.0), (10, 0.3))
    sq, sp, Y, E, fold, group, Yt, Ft, Lt, Vt = setup(SCALES)
    ref = reference(sq, sp)
    print(
        Y.shape,
        "present cells",
        int(Y.sum()),
        "reference species",
        int((~np.isnan(ref)).any(0).sum()),
        flush=True,
    )
    pl.Config.set_tbl_cols(20)
    pl.Config.set_tbl_width_chars(200)
    preds, hid_all = {"now": ref}, np.zeros(Y.shape, bool)
    for c in a.cfg:
        K, R, lA, lS, lR = [float(x) for x in c.split(",")]
        P = np.full(Y.shape, np.nan)
        t0 = time.time()
        for r in map(int, a.folds.split(",")):
            hide = fold[:, None] == (r + group[None]) % 5
            hid_all |= hide
            M = Vt * torch.tensor(~hide, device=dev, dtype=torch.float32)
            p, _ = fit(Yt, Ft, M, Lt, int(K), int(R), a.steps, lA, lS, lR)
            P[hide] = p[hide]
        preds[c] = P
        print(c, round(time.time() - t0), "s", flush=True)
    ok = hid_all & ~np.isnan(ref) & (E > 1e-9)
    print(table(Y, preds, ok))
