"""Species x square x period factor model: smooth in space and time for nature, rough per square-period for observers.

    logit p[a, s, t] = b[a] + effort curve(E[a, s, t] exp(D[group of a](s, t))) + A[a] . S(s) + <change>
                       + U[a] . (R(s) + Q(s, t))

The records of the national monitoring schemes (schemes.py) have rows of their own, place x year, with known effort h:

    logit p[a, place, year] = b[a] + c[a] + e[a] log h + A[a] . S(s) + <change> + P(place) . V[a]

Nothing there drifts with time but nature, so they tell D, the drift of the ordinary observers, from change. D is smooth in
space and time, for each group of species: butterflies, macros, search (miners, case-bearers, clearwings...), micros.

change:  none    maps stand still
         own     each species has a smooth curve in time, the same everywhere
         cp      own + sum_j C[a, j] S_j(s) T_j(t)          (tensor decomposition, separable)
         field   own + sum_j C[a, j] D_j(s, t)              (each D_j a smooth space-time field: fronts can move)
Test: a species is hidden in random (50 km block, period) cells, 20% of them; the other species there stay visible.
"""

import argparse
import time
import tomllib
from pathlib import Path

import numpy as np
import polars as pl
import torch

import schemes
import static
from species_maps import engine

dev = static.dev
Y0, STEP = 1991, 3
PERIODS = 12
MERGE = tomllib.loads((Path(__file__).parent / "species.toml").read_text())["merge"]
DECAY = 0.0  # pattern j gets prior precision 1 + DECAY * j, to fix the rotation; 0.15 made runs no more alike


def plant(d, share, what):
    """Drop records at random, half of them in the first period and none in the last: a known drift of the observers.
    what: all, or micros (species that belong mostly to the third effort component)."""
    first = share.sort("share", descending=True).group_by("grp", maintain_order=True).first()
    hit = (
        pl.lit(True)
        if what == "all"
        else pl.col("grp").is_in(first.filter(pl.col("component") == "c3")["grp"].implode())
    )
    keep = pl.Series(np.random.default_rng(5).random(len(d)))
    return d.filter(~hit | (keep > 0.5 * (1 - pl.col("t") / (PERIODS - 1))))


def load(planted=None):
    d = pl.read_parquet(static.OBS).filter(pl.col("year") >= Y0)
    d = d.with_columns(pl.col("species").replace(MERGE), t=(pl.col("year") - Y0) // STEP)
    share = pl.read_parquet(static.RUNS + "lepidoptera-2026/shares.parquet")
    comp = sorted(share["component"].unique())
    W = share.pivot("component", index="grp", values="share")
    sp = (
        d.group_by("species", "grp")
        .agg(sq=pl.struct("n", "e").n_unique())
        .filter(pl.col("sq") >= 4)
        .sort("species")
    )
    sq = d.select("n", "e").unique().sort("n", "e").with_row_index("s")
    d = schemes.without(d, MERGE)
    if planted:
        d = plant(d, share, planted)
    u = d.select("n", "e", "t").unique().sort("n", "e", "t")
    u = u.join(sq, on=["n", "e"], maintain_order="left").with_row_index("u")
    x = (
        d.select("species", "n", "e", "t")
        .unique()
        .join(u, on=["n", "e", "t"])
        .join(sp.with_row_index("a").select("species", "a"), on="species")
    )
    Y = np.zeros((len(u), len(sp)), np.uint8)
    Y[x["u"].to_numpy(), x["a"].to_numpy()] = 1
    cnt = (
        d.select("species", "grp", "n", "e", "t")
        .unique()
        .join(share, on="grp")
        .group_by("n", "e", "t", "component")
        .agg(pl.col("share").sum())
    )
    Es = (
        u.join(
            cnt.pivot("component", index=["n", "e", "t"], values="share"),
            on=["n", "e", "t"],
            how="left",
            maintain_order="left",
        )
        .select(comp)
        .fill_null(0)
        .to_numpy()
    )
    Wa = sp.join(W, on="grp", how="left", maintain_order="left").select(comp).to_numpy()
    keep = Y.sum(1) >= 2  # one species alone says nothing about effort
    return sq, sp, u.filter(pl.Series(keep)), Y[keep], Es[keep].astype(np.float32), Wa.astype(np.float32)


KN = torch.tensor(engine.KNOTS, dtype=torch.float32, device=dev)


def curve(E):
    x = E.clamp_min(1e-3).log()
    c = lambda k: (x - KN[k]).clamp_min(0) ** 3
    d = lambda k: (c(k) - c(3)) / (KN[3] - KN[k])
    return x - KN[1:3].mean(), (d(0) - d(2)) / 10, (d(1) - d(2)) / 10


def blocks(sq):
    """Number of the 50 km block of each square."""
    b = sq.select(pl.struct(pl.col("n") // 5, pl.col("e") // 5).rank("dense") - 1).to_series()
    return b.to_numpy().astype(np.int64)


def block_weights(sq, u, seed):
    """Bayesian bootstrap: a random weight for each 50 km block, by square; the mean over units is 1."""
    b = blocks(sq)
    w = np.random.default_rng(100 + seed).exponential(size=b.max() + 1)[b]
    return torch.tensor(w / w[u["s"].to_numpy()].mean(), dtype=torch.float32, device=dev)


def hidden(sq, T, kind="cells", seed=7):
    """20% of (block, period, set of species) cells, or of (block, set) with all periods: masks of units and of scheme rows."""
    b = blocks(sq)
    rng = np.random.default_rng(seed)
    sets = rng.integers(0, 40, T["Y"].shape[1])
    cell = rng.random((b.max() + 1, PERIODS if kind == "cells" else 1, 40)) < 0.2
    out = []
    for x in (T, T["scheme"]):
        s, t = x["s"].cpu().numpy(), x["t"].cpu().numpy()
        out.append(torch.tensor(cell[b[s], t if kind == "cells" else 0 * t][:, sets], device=dev))
    return out


F20, F60 = (torch.stack(curve(torch.tensor(x, device=dev))) for x in (20.0, 60.0))


class Model(torch.nn.Module):
    def __init__(m, change, U, S, A, Ls, Lc, Lt, K, J, R, group, scheme):
        super().__init__()
        m.change, m.group = change, group
        n = lambda *s, sd=0.05: torch.nn.Parameter(sd * torch.randn(*s, device=dev))
        m.Ls, m.Lc, m.Lt = Ls, Lc, Lt
        m.b, m.mb = (
            torch.nn.Parameter(torch.full((A,), -6.0, device=dev)),
            torch.nn.Parameter(torch.tensor(-6.0, device=dev)),
        )
        m.mu, m.G, m.lg = n(3), n(A, 3), torch.nn.Parameter(torch.zeros(3, device=dev))
        m.A, m.w = n(A, K), n(Ls.shape[1], K)
        m.U, m.R, m.Q = n(A, R), n(S, R), n(U, R)
        m.own = n(A, Lt.shape[1])
        m.C = n(A, J)
        if change == "cp":
            m.cs, m.ct = n(Lc.shape[1] + 1, J), n(Lt.shape[1], J)
        m.drift = n(Lc.shape[1] + 1, Lt.shape[1], len(schemes.GROUPS), sd=1e-3)
        m.common = n(Lc.shape[1] + 1, Lt.shape[1], len(schemes.GROUPS), sd=1e-3)
        m.covered = torch.tensor([g in schemes.COVERED for g in schemes.GROUPS], device=dev).float()
        m.k = (F60 - F20) / np.log(3)
        kinds, places = len(schemes.KINDS), int(scheme["place"].max()) + 1
        m.mc, m.c = n(kinds), n(kinds, A)
        m.me, m.e = n(kinds), n(kinds, A)
        m.unsteady = 1 - torch.tensor(schemes.STEADY, device=dev).float()
        m.series = n(Lt.shape[1], kinds, sd=1e-3)  # drift of the series without a steady effort
        m.P, m.V, m.P0 = n(places, 5), n(A, 5), n(places)
        if change == "field":
            m.D = n(J, Lc.shape[1], Lt.shape[1])

    def changes(m):
        """J change patterns, square x period x J."""
        if m.change == "cp":
            return (m.Lc @ m.cs[1:] + m.cs[0])[:, None] * (m.Lt @ m.ct)[None]
        return torch.einsum("sq,jqr,tr->stj", m.Lc, m.D, m.Lt)

    def parts(m, i, s, t, F):
        """Terms of the logits: intercept, effort curve, map, observers (square, square-period), drift of observers, own
        curve, change patterns."""
        g = m.mu + m.G * m.lg.exp()
        x = [
            m.b.expand(len(i), -1),
            sum(f * g[:, k] for k, f in enumerate(F)),
            (m.Ls @ m.w)[s] @ m.A.T,
            m.R[s] @ m.U.T,
            m.Q[i] @ m.U.T,
            m.field(m.drift, s, t)[:, m.group] * (g @ m.k),
        ]
        return x + m.nature(s, t)

    def field(m, x, s, t):
        """Smooth fields by group: of m.drift, the drift of observers as log effort, or m.common, the common change of
        nature in groups that a scheme covers (elsewhere the two cannot be told apart, and most species stand still)."""
        Lc = torch.cat([torch.ones_like(m.Lc[s, :1]), m.Lc[s]], 1)
        return torch.einsum("iq,ir,qrg->ig", Lc, m.Lt[t], x)

    def everywhere(m, x):
        """A field by group in all squares and periods."""
        s = torch.arange(len(m.Ls), device=dev)
        return torch.stack([m.field(x, s, 0 * s + t) for t in range(PERIODS)], 1)

    def nature(m, s, t):
        """Change: common curve of the group and own curve, change patterns."""
        x = []
        if m.change != "none":
            x.append((m.Lt @ m.own.T * 0.7)[t] + (m.field(m.common, s, t) * m.covered)[:, m.group])
        if m.change in ("cp", "field"):
            x.append(m.changes()[s, t] @ m.C.T)
        return x

    def schemes(m, z, i):
        """Logits of rows i of the schemes z."""
        s, t, k, p = (z[c][i] for c in ("s", "t", "kind", "place"))
        effort = z["h"][i][:, None] * (m.me[:, None] + 0.3 * m.e)[k]
        moved = ((m.Lt @ m.series)[t, k] * m.unsteady[k])[:, None] * ((m.mu + m.G * m.lg.exp()) @ m.k)
        x = m.b + (m.mc[:, None] + 1.5 * m.c)[k] + effort + moved + (m.Ls @ m.w)[s] @ m.A.T
        return x + sum(m.nature(s, t)) + m.P0[p][:, None] + m.P[p] @ m.V.T

    def forward(m, i, s, t, F):
        return sum(m.parts(i, s, t, F))

    def penalty(m, lam, lamR, lamC, lamO, strict=1.0, lamD=0.1, common=10.0):
        sq = lambda p: 0.5 * (p**2).sum()
        de = lambda p: 0.5 * (p**2 * (1 + DECAY * torch.arange(p.shape[1], device=dev))).sum()  # by column
        x = (
            sq(m.G)
            + 4 * sq(m.lg)
            + lam * (de(m.A) + de(m.w))
            + lamR * (sq(m.U) + sq(m.R) + sq(m.Q))
            + sq((m.b - m.mb) / 3)
            + sq(m.c)
            + sq(m.e)
            + sq(m.P0)
            + 3 * (sq(m.P) + sq(m.V))
            # To move a group by drift costs lamD times as much as to move each of its species by its own curve. Where no
            # scheme decides, a common movement is mostly drift, as moving nature costs "common" times more.
            + 100 * lamD * sq(m.series)
            + 0.5 * lamD * ((m.drift**2 + common * m.common**2).sum((0, 1)) * torch.bincount(m.group)).sum()
        )
        if m.change != "none":
            x = x + lamO * sq(m.own)
        if m.change == "cp":
            x = x + lamC * (de(m.C * strict) + de(m.cs) + de(m.ct))
        if m.change == "field":
            x = x + lamC * (sq(m.C) + sq(m.D))
        return x


def time_root(scale=4.0):
    t = np.arange(PERIODS, dtype=float)
    r = np.abs(t[:, None] - t[None])
    K = (1 + np.sqrt(3) * r / scale) * np.exp(-np.sqrt(3) * r / scale)
    H = np.eye(PERIODS) - 1 / PERIODS
    w, V = np.linalg.eigh(H @ K @ H)  # centred: the mean over time is the map
    k = w > 1e-3
    return (V[:, k] * np.sqrt(w[k])).astype(np.float32)


def data(planted=None, scale=4.0, leave=None):
    """leave: a third, 0 to 2, of the 50 km blocks, whose traps and butterfly forms are left out."""
    sq, sp, u, Y, Es, Wa = load(planted)
    xy = sq.select("n", "e").to_numpy().astype(float)
    t = lambda x, ty=torch.float32: torch.tensor(np.asarray(x).copy(), dtype=ty, device=dev)
    T = dict(
        Y=t(Y, torch.uint8),
        Es=t(Es),
        Wa=t(Wa),
        sq=t(sp["sq"].to_numpy()),
        s=t(u["s"].to_numpy(), torch.long),
        t=t(u["t"].to_numpy(), torch.long),
        Ls=t(static.gp_root(xy, ((30, 1.0), (10, 0.3)), 300)),
        Lc=t(static.gp_root(xy, ((25, 1.0),), 80)),
        Lt=t(time_root(scale)),
        group=t(schemes.group(sp), torch.long),
    )
    z = schemes.rows(sq, sp, Y0, STEP, MERGE)
    if leave is not None:
        z = {k: v[blocks(sq)[z["s"]] % 3 != leave] for k, v in z.items()}
    kinds = dict(Y=torch.uint8, M=torch.bool, h=torch.float32)
    T["scheme"] = {k: t(v, kinds.get(k, torch.long)) for k, v in z.items()}
    return sq, sp, u, Y, Es, Wa, T


def batch(T, i, hide=None):
    Y = T["Y"][i].float()
    E = T["Es"][i] @ T["Wa"].T - Y * (T["Wa"] ** 2).sum(1)
    M = (E > 1e-6).float()
    if hide is not None:
        M = M * (~hide[i]).float()
    return Y, curve(E), M


def train(
    T,
    change,
    hide=None,
    K=20,
    J=8,
    R=10,
    steps=700,
    size=3000,
    lam=3.0,
    lamR=6.0,
    lamC=3.0,
    lamO=1.0,
    few=2000.0,
    lamD=0.1,
    common=10.0,
    seed=0,
    weight=None,
):
    """few: prior precision of the change loadings is 1 + few / squares times larger, stricter for rare species.
    hide: masks from hidden(). weight: by square, from block_weights()."""
    torch.manual_seed(seed)
    strict = (1 + few / T["sq"]).sqrt()[:, None]
    U, A = T["Y"].shape
    m = Model(change, U, T["Ls"].shape[0], A, T["Ls"], T["Lc"], T["Lt"], K, J, R, T["group"], T["scheme"])
    opt = torch.optim.Adam(m.parameters(), lr=0.03)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 0.04, total_steps=steps, pct_start=0.2)
    order, z = torch.randperm(U), T["scheme"]
    for k in range(steps):
        j = (k * size) % U
        if j + size > U:
            order = torch.randperm(U)
            j = 0
        i = order[j : j + size].to(dev)
        Y, F, M = batch(T, i, None if hide is None else hide[0])
        if weight is not None:
            M = M * weight[T["s"][i]][:, None]
        x = m(i, T["s"][i], T["t"][i], F)
        nll = (M * (torch.nn.functional.softplus(x) - Y * x)).sum() * (U / len(i))
        i = torch.randint(len(z["s"]), (1200,), device=dev)
        x, y, M = m.schemes(z, i), z["Y"][i].float(), z["M"][i].float()
        if hide is not None:
            M = M * (~hide[1][i]).float()
        if weight is not None:
            M = M * weight[z["s"][i]][:, None]
        nll = nll + (M * (torch.nn.functional.softplus(x) - y * x)).sum() * (len(z["s"]) / len(i))
        opt.zero_grad()
        (nll + m.penalty(lam, lamR, lamC, lamO, strict, lamD, common)).backward()
        opt.step()
        sched.step()
    return m


@torch.no_grad()
def score(T, m, hide):
    """Log loss of hidden cells, units x species summed over units, and by period."""
    U, A = T["Y"].shape
    tot = torch.zeros(PERIODS, A, device=dev)
    for i in torch.arange(U, device=dev).split(3000):
        Y, F, _ = batch(T, i)
        E = T["Es"][i] @ T["Wa"].T
        x = m(i, T["s"][i], T["t"][i], F)
        l = (torch.nn.functional.softplus(x) - Y * x) * hide[i] * (E > 1e-6)
        tot.index_add_(0, T["t"][i], l)
    return tot.cpu().numpy()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cfg", nargs="+", help="change,K,J,R,lam,lamR,lamC")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--steps", type=int, default=700)
    ap.add_argument("--save")
    a = ap.parse_args()
    t0 = time.time()
    sq, sp, u, Y, Es, Wa, T = data()
    hide = hidden(sq, T, "cells", a.seed)
    H = hide[0].cpu().numpy()
    print(
        "units",
        len(u),
        "species",
        len(sp),
        "hidden presences",
        int((Y * H).sum()),
        "setup",
        round(time.time() - t0),
        "s",
        flush=True,
    )
    n = sp["sq"].to_numpy()
    cls = np.digitize(n, [16, 51, 151, 501])
    for c in a.cfg:
        t0 = time.time()
        q = c.split(",")
        K, J, R = map(int, q[1:4])
        lam, lamR, lamC = map(float, q[4:7])
        L = score(T, train(T, q[0], hide, K, J, R, a.steps, lam=lam, lamR=lamR, lamC=lamC), hide[0])
        if a.save:
            np.save(f"{a.save}_{q[0]}.npy", L)
        print(
            f"{c:28s} total {L.sum():10.0f}  by size",
            [round(float(L[:, cls == k].sum()), 0) for k in range(5)],
            " first/mid/last periods",
            [round(float(L[p].sum())) for p in (slice(0, 4), slice(4, 8), slice(8, 12))],
            round(time.time() - t0),
            "s",
            flush=True,
        )
