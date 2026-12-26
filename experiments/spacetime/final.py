"""Fit the space-time model to all data and save its patterns: uv run --with torch python final.py SEED CHANGE J STEPS [all|micros]

The last argument plants a known drift of the observers in the data, see spacetime.plant."""

import sys

import numpy as np
import spacetime as st
import torch

seed, change, J, steps = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
planted = sys.argv[5] if len(sys.argv) > 5 else None
sq, sp, u, Y, Es, Wa, T = st.data(planted)
m = st.train(T, change, None, 20, J, 10, steps, seed=seed)
with torch.no_grad():
    c = lambda x: x.cpu().numpy()
    out = dict(
        S=c(T["Ls"] @ m.w),
        A=c(m.A),
        own=c(T["Lt"] @ m.own.T * 0.7),
        D=c(m.changes()),
        C=c(m.C),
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
