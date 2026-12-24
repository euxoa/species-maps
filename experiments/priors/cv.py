"""Held-out predictions of chosen variants for one fold:   python cv.py <fold> <file tag> <variant> ...

A variant is <effort terms>:<priors>, e.g. log:LK. Effort terms: log, c<number> for log(E + number), quad, ns3.
Priors: L lambda, K effort terms, P plane. A last
part, as in ns3:LK:f10, adds that many factors shared by all species: the main patterns of the surfaces that the same
variant without factors found, used as columns with a learnt prior; the spline then has only the rest to do. "now" is the current method."""

import sys
import time

import engine as g
import folds
import numpy as np
import polars as pl
from joblib import delayed

KNOTS = np.log([1.0, 10.0, 60.0, 300.0])


def effort_terms(kind, E):
    x = np.log(E)
    if kind == "log":
        return x[:, None]
    if kind[0] == "c":
        return np.log(E + float(kind[1:]))[:, None]
    if kind == "quad":  # centred at 20 species
        return np.column_stack([x - 3, (x - 3) ** 2 / 4])
    if kind == "ns3":  # natural cubic spline: linear outside the end knots
        d = lambda k: (
            (np.clip(x - KNOTS[k], 0, None) ** 3 - np.clip(x - KNOTS[-1], 0, None) ** 3)
            / (KNOTS[-1] - KNOTS[k])
        )
        return np.column_stack([x - 3, (d(0) - d(2)) / 10, (d(1) - d(2)) / 10])
    raise ValueError(kind)


def factors(fits, train, basis_all, plane_all, n_effort, k, min_squares=100):
    """Leading patterns of the fitted surfaces (spline + plane) of the better known species, at all squares."""
    q = basis_all.shape[1]
    known = [f for f, (_, _, y) in zip(fits, train) if y.sum() >= min_squares]
    U = np.array([f["w"] @ f["B"] for f in known])
    surface = U[:, :q] @ basis_all.T + U[:, q + n_effort : q + n_effort + 2] @ plane_all.T
    surface -= surface.mean(axis=1, keepdims=True)
    surface /= np.maximum(
        surface.std(axis=1, keepdims=True), 1
    )  # so that the steepest do not decide everything
    _, sv, V = np.linalg.svd(surface, full_matrices=False)
    print("share of variance by factors", np.round((sv**2 / (sv**2).sum())[:k].cumsum(), 2), flush=True)
    return V[:k].T * np.sqrt(V.shape[1])


def predict(r, Z, F, average):
    with g.threadpool_limits(1):
        return g.predict(r, Z, F, average)


if __name__ == "__main__":
    fold, tag, variants = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
    Z, plane, S = folds.setup(fold)
    t0 = time.time()
    cols, done = {}, {}
    with g.pool() as par:
        for v in variants:
            kind, pri, *fac = ("log", "") if v == "now" else v.split(":")
            shared = np.empty((len(Z), 0))
            if fac:
                _, base_fits, base_train = done[f"{kind}:{pri}"]
                shared = factors(
                    base_fits, base_train, Z, plane, len(effort_terms(kind, np.ones(1))[0]), int(fac[0][1:])
                )
            train, test = [], []
            for s in S:
                pl_, t = plane[s["i"]], s["t"]
                F = np.column_stack([effort_terms(kind, s["E"]), pl_, shared[s["i"]]])
                Fin = np.column_stack([effort_terms(kind, s["own"]), pl_]) if v == "now" else F
                train.append((Z[s["i"]][t], Fin[t], s["y"][t]))
                test.append((Z[s["i"]][~t], F[~t]))
            p = F.shape[1] - shared.shape[1]
            if "L" in pri:
                on = ["K" in pri] * (p - 2) + ["P" in pri or bool(fac)] * 2 + [True] * shared.shape[1]
                prior, fits = g.learn(
                    train,
                    on,
                    par,
                    log=lambda m, v=v: print(f"{fold} {time.time() - t0:4.0f}s {v} {m}", flush=True),
                )
            else:
                fits = par(delayed(g._fit)(*d, g.Prior.flat(p), None) for d in train)
            cols[v] = np.concatenate(par(delayed(predict)(r, *d, "L" in pri) for r, d in zip(fits, test)))
            if not fac and "L" in pri:
                done[v] = prior, fits, train
    out = pl.concat(
        pl.DataFrame(
            {"fit": s["fit"], "i": s["i"][~s["t"]], "obs": s["y"][~s["t"]], "x": np.log(s["E"][~s["t"]])}
        )
        for s in S
    ).with_columns(fold=pl.lit(fold), **{v: pl.Series(c) for v, c in cols.items()})
    out.write_parquet(g.WORK / f"cv_{tag}_{fold}.parquet")
    print(fold, "done", round(time.time() - t0), flush=True)
