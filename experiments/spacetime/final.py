"""Fit the space-time model to all data and save its patterns: uv run --with torch python final.py SEEDS CHANGE J STEPS [all|micros|boot]

SEEDS is like 0,1,2. The last argument plants a known drift of the observers in the data (spacetime.plant), or gives the
50 km blocks random weights, for uncertainty."""

import sys

import numpy as np
import spacetime as st
import torch

seeds, change, J, steps = map(int, sys.argv[1].split(",")), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
planted = sys.argv[5] if len(sys.argv) > 5 else None
sq, sp, u, Y, Es, Wa, T = st.data(None if planted == "boot" else planted)
for seed in seeds:
    w = st.block_weights(sq, u, seed) if planted == "boot" else None
    m = st.train(T, change, None, 20, J, 10, steps, seed=seed, weight=w)
    with torch.no_grad():
        c = lambda x: x.cpu().numpy()
        out = dict(
            S=c(T["Ls"] @ m.w),
            A=c(m.A),
            own=c(T["Lt"] @ m.own.T * 0.7),
            D=c(m.changes()),
            C=c(m.C),
            common=c(m.everywhere(m.common) * m.covered),  # square x period x group
            drift=c(m.everywhere(m.drift)),
            group=c(m.group),
            b=c(m.b),
            G=c(m.mu + m.G * m.lg.exp()),
            U=c(m.U),
            R=c(m.R[T["s"]] + m.Q),
            Rs=c(m.R),
            Wa=Wa,
            us=u["s"].to_numpy(),
            ut=u["t"].to_numpy(),
            n=c(T["Y"].sum(1).float()),
            ne=sq.select("n", "e").to_numpy(),
            species=sp["species"].to_numpy().astype(str),
            grp=sp["grp"].to_numpy().astype(str),
            sq=sp["sq"].to_numpy(),
        )
        if change == "cp":
            out |= dict(cs=c(T["Lc"] @ m.cs[1:] + m.cs[0]), ct=c(T["Lt"] @ m.ct))
    np.savez(f"../../data/runs/spacetime_{change}{J}_{seed}{'_' + planted if planted else ''}.npz", **out)
