"""Species x square x period: smooth in space and time for nature, rough per square-period for observers. METHOD.md explains it.

    logit p[a, s, t] = b[a] + effort curve(E[a, s, t] exp(D[group of a](s, t))) + A[a] . S(s) + <change>
                       + U[a] . (R(s) + Q(s, t))
    <change> = own[a](t) + common[group of a](s, t) + sum_j C[a, j] S_j(s) T_j(t)

The records of the national monitoring schemes (schemes.py) have rows of their own, place x year, with known effort h:

    logit p[a, place, year] = b[a] + c[a] + e[a] log h + A[a] . S(s) + <change> + P(place) . V[a]

Nothing there drifts with time but nature, so they tell D, the drift of the ordinary observers, from change. D is smooth in
space and time, for each group of species: butterflies, macros, search (miners, case-bearers, clearwings...), micros.
Fitted by Adam to the mode of the posterior, all species together.
"""

import numpy as np
import torch

from .. import engine
from . import schemes, smooth
from .data import DIR, MERGE, PERIODS, STEP, Y0, block_weights, blocks, load, shares

dev = torch.device(
    "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
)
STEPS = 700  # with fewer the fits have not settled

KN = torch.tensor(engine.KNOTS, dtype=torch.float32, device=dev)


def curve(E):
    x = E.clamp_min(1e-3).log()
    c = lambda k: (x - KN[k]).clamp_min(0) ** 3
    d = lambda k: (c(k) - c(3)) / (KN[3] - KN[k])
    return x - KN[1:3].mean(), (d(0) - d(2)) / 10, (d(1) - d(2)) / 10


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
    def __init__(m, U, S, A, Ls, Lc, Lt, K, J, R, group, scheme):
        super().__init__()
        m.group = group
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

    def changes(m):
        """J change patterns, square x period x J."""
        return (m.Lc @ m.cs[1:] + m.cs[0])[:, None] * (m.Lt @ m.ct)[None]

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
        own = (m.Lt @ m.own.T * 0.7)[t] + (m.field(m.common, s, t) * m.covered)[:, m.group]
        return [own, m.changes()[s, t] @ m.C.T]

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
        return (
            sq(m.G)
            + 4 * sq(m.lg)
            + lam * (sq(m.A) + sq(m.w))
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
            + lamO * sq(m.own)
            + lamC * (sq(m.C * strict) + sq(m.cs) + sq(m.ct))
        )


def tensors(loaded):
    """What load() of data.py gives, with the rows of the schemes, on the device."""
    sq, sp, u, Y, Es, Wa = loaded
    group = schemes.group(sp, shares())
    xy = sq.select("n", "e").to_numpy().astype(float)
    t = lambda x, ty=torch.float32: torch.tensor(np.asarray(x).copy(), dtype=ty, device=dev)
    T = {
        "Y": t(Y, torch.uint8),
        "Es": t(Es),
        "Wa": t(Wa),
        "sq": t(sp["sq"].to_numpy()),
        "s": t(u["s"].to_numpy(), torch.long),
        "t": t(u["t"].to_numpy(), torch.long),
        "Ls": t(smooth.root(xy, smooth.MAP)),
        "Lc": t(smooth.root(xy, smooth.CHANGE)),
        "Lt": t(smooth.time_root(PERIODS)),
        "group": t(group, torch.long),
    }
    z = schemes.rows(sq, sp, group, Y0, STEP, MERGE)
    kinds = {"Y": torch.uint8, "M": torch.bool, "h": torch.float32}
    T["scheme"] = {k: t(v, kinds.get(k, torch.long)) for k, v in z.items()}
    return T


def batch(T, i, hide=None):
    Y = T["Y"][i].float()
    E = T["Es"][i] @ T["Wa"].T - Y * (T["Wa"] ** 2).sum(1)
    M = (E > 1e-6).float()
    if hide is not None:
        M = M * (~hide[i]).float()
    return Y, curve(E), M


def train(
    T,
    hide=None,
    K=20,
    J=8,
    R=10,
    steps=STEPS,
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
    if weight is not None:
        weight = torch.tensor(weight, dtype=torch.float32, device=dev)
    strict = (1 + few / T["sq"]).sqrt()[:, None]
    U, A = T["Y"].shape
    m = Model(U, T["Ls"].shape[0], A, T["Ls"], T["Lc"], T["Lt"], K, J, R, T["group"], T["scheme"])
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
def result(T, m, Wa, sq, sp, u) -> dict:
    """The fitted parts as arrays."""
    c = lambda x: x.cpu().numpy()
    return {
        "S": c(T["Ls"] @ m.w),
        "A": c(m.A),
        "own": c(T["Lt"] @ m.own.T * 0.7),
        "D": c(m.changes()),
        "C": c(m.C),
        "common": c(m.everywhere(m.common) * m.covered),  # square x period x group
        "drift": c(m.everywhere(m.drift)),
        "group": c(m.group),
        "b": c(m.b),
        "G": c(m.mu + m.G * m.lg.exp()),
        "U": c(m.U),
        "R": c(m.R[T["s"]] + m.Q),
        "Wa": Wa,
        "us": u["s"].to_numpy(),
        "ut": u["t"].to_numpy(),
        "n": c(T["Y"].sum(1).float()),
        "ne": sq.select("n", "e").to_numpy(),
        "species": sp["species"].to_numpy().astype(str),
        "grp": sp["grp"].to_numpy().astype(str),
        "sq": sp["sq"].to_numpy(),
    }


def run(seeds) -> None:
    """Fits with random weights for 50 km blocks: their mean is the map, their spread its uncertainty."""
    loaded = load()
    sq, sp, u, Y, _, Wa = loaded
    T = tensors(loaded)
    print(f"{len(sp)} species, {len(u)} square-periods, {int(Y.sum())} finds, on {dev.type}", flush=True)
    for seed in seeds:
        m = train(T, seed=seed, weight=block_weights(sq, u, seed))
        np.savez(DIR / f"fit_{seed}.npz", **result(T, m, Wa, sq, sp, u))
        print("fit", seed, flush=True)
