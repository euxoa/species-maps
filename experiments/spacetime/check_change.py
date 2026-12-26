"""Are predicted changes of the right size where the species was hidden?

    check_change.py [--hide blocks|cells] [--seed 11] [--runs 1] lamO,lamC,scale,J,few ...

blocks: a fifth of the species is hidden in each 50 km block for all periods; cells: in each block and period separately, so
that other periods of the same block help. For each choice of priors:
    loss    log loss of the hidden cells
    size    multiplier of each part of the logits that would predict the hidden cells best, from a logistic regression of
            them on the parts; 1 is right, below 1 the part is too large. Standard errors between blocks.
    seen    blocks only: in squares searched well before 2003 and after 2017, change seen per change predicted, beyond
            what the parts without time predict; 1 is right
Predictions of several runs are averaged on the logit scale.
"""

import argparse
import time

import numpy as np
import polars as pl
import torch

import spacetime as st

WELL = 40  # species in the square and period
CLASSES = 50, 150, 500  # squares
PARTS = "effort", "map", "square", "visit", "own", "change"

ap = argparse.ArgumentParser()
ap.add_argument("cfg", nargs="+")
ap.add_argument("--hide", default="blocks")
ap.add_argument("--seed", type=int, default=11)
ap.add_argument("--runs", type=int, default=1)
ap.add_argument("--steps", type=int, default=700)
ap.add_argument(
    "--boot", action="store_true", help="random block weights in each run, as for the maps of change"
)
arg = ap.parse_args()

sq, sp, u, Y, Es, Wa, T = st.data()
b = u.select(pl.struct(pl.col("n") // 5, pl.col("e") // 5).rank("dense") - 1).to_series().to_numpy()
B = b.max() + 1
if arg.hide == "blocks":
    rng = np.random.default_rng(arg.seed)
    H = (rng.random((B, 40)) < 0.2)[b][:, rng.integers(0, 40, len(sp))]
else:
    H = st.hidden(u, len(sp), arg.seed)
hide = torch.tensor(H, device=st.dev)
cls = np.digitize(sp["sq"].to_numpy(), CLASSES)

n, s, t = Y.sum(1), u["s"].to_numpy(), u["t"].to_numpy()


def best(when):
    """The best-searched unit of each square among some periods."""
    i = np.flatnonzero(when & (n >= WELL))
    i = i[np.argsort(n[i])]
    return dict(zip(s[i], i, strict=True))


early, late = best(t <= 3), best(t >= 9)
both = sorted(set(early) & set(late))
i0, i1 = np.array([early[k] for k in both]), np.array([late[k] for k in both])
use = H[i0] & (cls > 0)  # with blocks hidden in all periods, so the same for i1
dy = (Y[i1].astype(int) - Y[i0])[use]


def parts(ms, i):
    """Intercept, and the other parts stacked, as means over runs."""
    _, F, _ = st.batch(T, i)
    X = [torch.stack(m.parts(i, T["s"][i], T["t"][i], F)) for m in ms]
    X = sum(X) / len(X)
    return X[0], X[1:]


@torch.no_grad()
def calibrate(ms, species=None, rounds=3):
    """Log loss as it is, best multipliers of the parts, standard errors."""
    K = len(PARTS)
    ok = (
        torch.ones(len(sp), device=st.dev)
        if species is None
        else torch.tensor(species, device=st.dev).float()
    )
    c, first = torch.ones(K, device=st.dev), None
    bt = torch.tensor(b.astype(np.int64), device=st.dev)
    for _ in range(rounds):
        g, h, loss = torch.zeros(B, K, device=st.dev), torch.zeros(K, K, device=st.dev), 0.0
        for i in torch.arange(len(u), device=st.dev).split(1500):
            y, w = T["Y"][i].float(), hide[i] * (T["Es"][i] @ T["Wa"].T > 1e-6) * ok
            x0, X = parts(ms, i)
            x = x0 + torch.einsum("k,kia->ia", c, X)
            p = torch.sigmoid(x)
            loss += float((w * (torch.nn.functional.softplus(x) - y * x)).sum())
            g.index_add_(0, bt[i], torch.einsum("kia,ia->ik", X, w * (y - p)))
            h += torch.einsum("kia,lia,ia->kl", X, X, w * p * (1 - p))
        first = loss if first is None else first
        inv = torch.tensor(np.linalg.inv(h.cpu().numpy().astype(float)), dtype=torch.float32, device=st.dev)
        c = c + inv @ g.sum(0)
    se = (inv @ g.T @ g @ inv).diagonal().sqrt()
    return first, c.cpu().numpy(), se.cpu().numpy()


@torch.no_grad()
def seen(ms):
    """Slope of change seen on change predicted by the parts with time, standard error between blocks, and in bins."""
    p, q = [], []
    for i in (i0, i1):
        x0, X = parts(ms, torch.tensor(i, device=st.dev))
        p.append(torch.sigmoid(x0 + X.sum(0)).cpu().numpy()[use])
        q.append(torch.sigmoid(x0 + X[:4].sum(0)).cpu().numpy()[use])
    add = (p[1] - p[0]) - (q[1] - q[0])
    left = dy - (q[1] - q[0])
    k = b[i0][np.nonzero(use)[0]]
    top, low = (np.bincount(k, x, B) for x in (add * left, add * add))
    boot = np.random.default_rng(1).integers(0, B, (500, B))
    cut = np.digitize(add, [-0.3, -0.1, 0.1, 0.3])
    bins = " ".join(
        f"{add[cut == k].mean():+.2f}:{left[cut == k].mean():+.2f}"
        for k in (0, 1, 3, 4)
        if (cut == k).sum() > 30
    )
    return top.sum() / low.sum(), np.std(top[boot].sum(1) / low[boot].sum(1)), bins


print(f"{arg.hide} seed {arg.seed}, runs {arg.runs}, pairs {use.sum()}", flush=True)
for cfg in arg.cfg:
    t0 = time.time()
    q = [float(x) for x in cfg.split(",")]
    T["Lt"] = torch.tensor(st.time_root(q[2]), device=st.dev)
    k = dict(lamO=q[0], lamC=q[1], few=q[4])
    ms = [
        st.train(
            T,
            "cp",
            hide,
            20,
            int(q[3]),
            10,
            arg.steps,
            seed=r,
            weight=st.block_weights(u, r) if arg.boot else None,
            **k,
        )
        for r in range(arg.runs)
    ]
    show = lambda c, e: "  ".join(f"{n} {x:.2f}±{y:.2f}" for n, x, y in zip(PARTS, c, e, strict=True))
    loss, c, e = calibrate(ms)
    print(f"\n{cfg}  loss {loss:.0f}\n  all        {show(c, e)}")
    for j, name in enumerate(("<50", "50-150", "150-500", ">500")):
        print(f"  {name:10s} {show(*calibrate(ms, cls == j)[1:])}")
    if arg.hide == "blocks":
        print("  seen {:.2f}±{:.2f}  predicted:seen {}".format(*seen(ms)))
    print(f"  {time.time() - t0:.0f} s", flush=True)
