"""Species x square x period factor model: smooth in space and time for nature, rough per square-period for observers.

    logit p[a, s, t] = b[a] + effort curve(E[a, s, t]) + A[a] . S(s) + <change> + U[a] . (R(s) + Q(s, t))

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
    d = (
        pl.read_parquet(static.OBS)
        .with_columns(pl.col("species").replace(MERGE))
        .filter(pl.col("year") >= Y0)
        .with_columns(t=(pl.col("year") - Y0) // STEP)
    )
    share = pl.read_parquet(static.RUNS + "lepidoptera-2026/shares.parquet")
    if planted:
        d = plant(d, share, planted)
    comp = sorted(share["component"].unique())
    W = share.pivot("component", index="grp", values="share")
    sp = (
        d.group_by("species", "grp")
        .agg(sq=pl.struct("n", "e").n_unique())
        .filter(pl.col("sq") >= 4)
        .sort("species")
    )
    u = d.select("n", "e", "t").unique().sort("n", "e", "t")
    sq = u.select("n", "e").unique().sort("n", "e").with_row_index("s")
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


def block_weights(u, seed):
    """Bayesian bootstrap: a random weight of mean 1 for each 50 km block, the same in all periods."""
    b = u.select(pl.struct(pl.col("n") // 5, pl.col("e") // 5).rank("dense") - 1).to_series().to_numpy()
    w = np.random.default_rng(100 + seed).exponential(size=b.max() + 1)
    return torch.tensor((w / w[b].mean())[b], dtype=torch.float32, device=dev)


def hidden(u, S, seed=7):
    """20% of (block, period, species group) cells, as a units x species mask."""
    b = u.select(pl.struct(pl.col("n") // 5, pl.col("e") // 5, "t").rank("dense") - 1).to_series().to_numpy()
    rng = np.random.default_rng(seed)
    grp = rng.integers(0, 40, S)
    return (rng.random((b.max() + 1, 40)) < 0.2)[b][:, grp]


class Model(torch.nn.Module):
    def __init__(m, change, U, S, A, Ls, Lc, Lt, K, J, R):
        super().__init__()
        m.change = change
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
        if change == "field":
            m.D = n(J, Lc.shape[1], Lt.shape[1])

    def changes(m):
        """J change patterns, square x period x J."""
        if m.change == "cp":
            return (m.Lc @ m.cs[1:] + m.cs[0])[:, None] * (m.Lt @ m.ct)[None]
        return torch.einsum("sq,jqr,tr->stj", m.Lc, m.D, m.Lt)

    def parts(m, i, s, t, F):
        """Terms of the logits: intercept, effort curve, map, observers (square, square-period), own curve, change patterns."""
        g = m.mu + m.G * m.lg.exp()
        x = [
            m.b.expand(len(i), -1),
            sum(f * g[:, k] for k, f in enumerate(F)),
            (m.Ls @ m.w)[s] @ m.A.T,
            m.R[s] @ m.U.T,
            m.Q[i] @ m.U.T,
        ]
        if m.change != "none":
            x.append((m.Lt @ m.own.T * 0.7)[t])
        if m.change in ("cp", "field"):
            x.append(m.changes()[s, t] @ m.C.T)
        return x

    def forward(m, i, s, t, F):
        return sum(m.parts(i, s, t, F))

    def penalty(m, lam, lamR, lamC, lamO, strict=1.0):
        sq = lambda p: 0.5 * (p**2).sum()
        de = lambda p: 0.5 * (p**2 * (1 + DECAY * torch.arange(p.shape[1], device=dev))).sum()  # by column
        x = (
            sq(m.G)
            + 4 * sq(m.lg)
            + lam * (de(m.A) + de(m.w))
            + lamR * (sq(m.U) + sq(m.R) + sq(m.Q))
            + sq((m.b - m.mb) / 3)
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


def data(planted=None, scale=4.0):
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
    )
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
    seed=0,
    weight=None,
):
    """few: prior precision of the change loadings is 1 + few / squares times larger, stricter for rare species."""
    torch.manual_seed(seed)
    strict = (1 + few / T["sq"]).sqrt()[:, None]
    U, A = T["Y"].shape
    m = Model(change, U, T["Ls"].shape[0], A, T["Ls"], T["Lc"], T["Lt"], K, J, R)
    opt = torch.optim.Adam(m.parameters(), lr=0.03)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 0.04, total_steps=steps, pct_start=0.2)
    order = torch.randperm(U)
    for k in range(steps):
        j = (k * size) % U
        if j + size > U:
            order = torch.randperm(U)
            j = 0
        i = order[j : j + size].to(dev)
        Y, F, M = batch(T, i, hide)
        if weight is not None:
            M = M * weight[i][:, None]
        x = m(i, T["s"][i], T["t"][i], F)
        nll = (M * (torch.nn.functional.softplus(x) - Y * x)).sum() * (U / len(i))
        opt.zero_grad()
        (nll + m.penalty(lam, lamR, lamC, lamO, strict)).backward()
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
    H = hidden(u, len(sp), a.seed)
    hide = torch.tensor(H, device=dev)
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
        L = score(T, train(T, q[0], hide, K, J, R, a.steps, lam=lam, lamR=lamR, lamC=lamC), hide)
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
