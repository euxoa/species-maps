"""Penalised logistic regression with priors learnt from all species, one map at a time.

    logit p = b0 + Z u + F g,    u ~ N(0, 1/lambda),   log lambda ~ N(m, s^2),   g ~ N(mean, cov)

Z is the thin plate basis of mgcv, rotated so that its penalty is diagonal and scaled so that lambda = 1 is a surface
of sd 1 on the logit scale. F holds the rest: effort terms and the plane that the spline does not penalise. For each
lambda on a grid we get the mode and the Laplace approximation of the log evidence (with flat priors: mgcv's REML).
Lambda is averaged over, not picked. m, s, mean and cov are set by EM over all maps (empirical Bayes), so maps are
still fitted one by one.
"""

import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl
from joblib import Parallel, delayed
from scipy.special import expit
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).parents[2]
WORK = ROOT / "data/runs/_priors"
RUN = ROOT / "data/runs/lepidoptera-2026"
KEYS = ["n", "e"]
LOGLAM = np.linspace(-7, 5, 13) * np.log(10) / 2  # half-decades


@dataclass(frozen=True)
class Prior:
    """Shared by all maps. Rows and columns of `prec` that are zero are flat priors."""

    mean: np.ndarray
    prec: np.ndarray
    lam_mean: float = 0.0
    lam_sd: float = np.inf

    @staticmethod
    def flat(p, **kw):
        return Prior(np.zeros(p), np.zeros((p, p)), **kw)

    def __str__(self):
        on = np.diag(self.prec) > 0
        sd = np.sqrt(np.diag(np.linalg.inv(self.prec[np.ix_(on, on)]))) if on.any() else np.array([])
        g = " ".join(f"{m:.2f}±{s:.2f}" for m, s in zip(self.mean[on], sd, strict=True))
        return f"g [{g}] log lambda {self.lam_mean:.2f}±{self.lam_sd:.2f}"


def basis():
    """Penalised columns at training and grid squares, and the plane (northing, easting in 100 km, centred)."""
    X, G, S = (pl.read_parquet(WORK / f"{f}.parquet").to_numpy() for f in ("X", "Xgrid", "S"))
    val, vec = np.linalg.eigh((S + S.T) / 2)
    val, vec = val[2:], vec[:, 2:] / np.sqrt(val[2:])  # the first two are the plane
    Z, ZG = X @ vec, G @ vec
    unit = np.sqrt((Z**2).sum(axis=1).mean())
    sq, gridsq = (pl.read_parquet(WORK / f"{f}.parquet").select(KEYS).to_numpy() for f in ("sq", "gridsq"))
    return Z / unit, ZG / unit, (sq - sq.mean(axis=0)) / 10, (gridsq - sq.mean(axis=0)) / 10


def newton(A, A32, y, P, mean, b, tol=1e-8, max_iter=60):
    """Mode of the penalised likelihood; returns b, Hessian there, objective.

    The Hessian is in single precision for speed, the gradient and the objective are in double."""

    def objective(b):
        eta = A @ b
        return y @ eta - np.logaddexp(0, eta).sum() - 0.5 * (b - mean) @ P @ (b - mean)

    def hessian(p):
        return ((A32.T * np.maximum(p * (1 - p), 1e-12).astype(np.float32)) @ A32).astype(float) + P

    f = objective(b)
    for _ in range(max_iter):
        p = expit(A @ b)
        step = np.linalg.solve(hessian(p), A.T @ (y - p) - P @ (b - mean))
        t = 1.0
        while (new := objective(b + t * step)) < f - 1e-10 and t > 1e-6:
            t /= 2
        b, gain, f = b + t * step, new - f, new
        if gain < tol * (abs(f) + 1):
            break
    return b, hessian(expit(A @ b)), f


def design(Z, F):
    return np.column_stack([Z, F, np.ones(len(Z))])


def fit(Z, F, y, prior: Prior, start=None):
    """One map: weights over lambda, modes, log evidence, and posterior moments of g.

    `start` is an earlier fit of the same map: its modes are starting points, and lambdas far from having any weight
    in it are left out."""
    A = design(Z, F)
    A32 = A.astype(np.float32)
    q, p = Z.shape[1], F.shape[1]
    on = np.diag(prior.prec) > 0
    mean = np.r_[np.zeros(q), prior.mean, 0]
    P = np.zeros((q + p + 1, q + p + 1))
    P[q:-1, q:-1] = prior.prec
    P[-1, -1] = 1e-9
    P[q:-1, q:-1][np.diag_indices(p)] += 1e-9
    const = 0.5 * np.linalg.slogdet(prior.prec[np.ix_(on, on)])[1] if on.any() else 0.0
    n = len(LOGLAM)
    active = np.ones(n, bool)
    if start is not None:
        w = np.r_[0, start["w"], 0]
        active = np.maximum(np.maximum(w[:-2], w[2:]), w[1:-1]) > 1e-4
    b = mean.copy()
    b[-1] = np.log(max(y.mean(), 1e-4)) - F.mean(axis=0) @ prior.mean
    B, V, lml = np.zeros((n, len(b))), np.zeros((n, p, p)), np.full(n, -np.inf)
    for j in np.flatnonzero(active)[::-1]:  # stiff first, so that each start is close to the solution
        P[np.arange(q), np.arange(q)] = np.exp(LOGLAM[j])
        if start is not None and start["w"][j] > 0:
            b = start["B"][j]
        b, H, f = newton(A, A32, y, P, mean, b)
        lml[j] = f + const + 0.5 * q * LOGLAM[j] - 0.5 * np.linalg.slogdet(H)[1]
        B[j], V[j] = b, np.linalg.inv(H)[q:-1, q:-1]
    lp = lml.copy()
    if np.isfinite(prior.lam_sd):
        lp += -0.5 * ((LOGLAM - prior.lam_mean) / prior.lam_sd) ** 2
        lp -= np.logaddexp.reduce(-0.5 * ((LOGLAM - prior.lam_mean) / prior.lam_sd) ** 2)
    top = lp.max()
    w = np.exp(lp - top)
    evidence = top + np.log(w.sum())
    w /= w.sum()
    g = B[:, q:-1]
    m = w @ g
    second = np.einsum("j,jab->ab", w, V) + np.einsum("j,ja,jb->ab", w, g - m, g - m)
    return {"w": w, "B": B, "g": m, "cov": second, "lml": evidence}


def predict(r, Z, F, average=True):
    """Averaged over lambda, or at its best value.

    Averaging over the coefficients too, with the Laplace covariance, was much worse: where there are only zeros the
    posterior of the log odds has a long tail downwards, and a symmetric normal puts half of it upwards."""
    A, w = design(Z, F), r["w"]
    if not average:
        return expit(A @ r["B"][np.argmax(w)])
    return expit(A @ r["B"][w > 1e-4].T) @ (w[w > 1e-4] / w[w > 1e-4].sum())


def _fit(Z, F, y, prior, start):
    with threadpool_limits(1):
        return fit(Z, F, y, prior, start)


def learn(data, learn_g, par, rounds=6, tol=0.05, log=None, prior=None):
    """EM: fit every map, set the shared priors to the spread found, repeat. data: list of (Z, F, y).

    learn_g: which columns of F get a prior; the others stay flat. Returns the prior and the last fits."""
    learn_g = np.asarray(learn_g, bool)
    p = len(learn_g)
    on = np.ix_(learn_g, learn_g)
    if prior is None:
        prec = np.zeros((p, p))
        prec[on] = np.eye(learn_g.sum()) / 4  # vague to begin with
        prior = Prior(np.zeros(p), prec, -1.0, 4.0)
    fits = [None] * len(data)
    for r in range(rounds):
        fits = par(delayed(_fit)(*d, prior, s) for d, s in zip(data, fits, strict=True))
        g, w = np.array([f["g"] for f in fits]), np.array([f["w"] for f in fits])
        mean, prec = np.zeros(p), np.zeros((p, p))
        if learn_g.any():
            mean[learn_g] = g[:, learn_g].mean(axis=0)
            d = g[:, learn_g] - mean[learn_g]
            prec[on] = np.linalg.inv(np.mean([f["cov"][on] for f in fits], axis=0) + d.T @ d / len(d))
        m = (w @ LOGLAM).mean()
        new = Prior(mean, prec, m, np.sqrt((w @ LOGLAM**2).mean() - m**2))
        if log:
            log(f"{r} {new} evidence {sum(f['lml'] for f in fits):.1f}")
        sd = lambda q: np.sqrt(1 / np.diag(q.prec)[learn_g])
        change = np.r_[
            new.lam_mean - prior.lam_mean,
            new.lam_sd - prior.lam_sd,
            (new.mean - prior.mean)[learn_g],
            sd(new) - sd(prior),
        ]
        prior = new
        if np.abs(change).max() < tol:
            break
    return prior, fits


def load():
    """Per species (maps of all years only): square index, effort with and without its own record, 0/1."""
    sq = pl.read_parquet(WORK / "sq.parquet").with_row_index("i")
    t = pl.read_parquet(RUN / "targets.parquet").filter(pl.col("parity") == "all")
    share = pl.read_parquet(RUN / "shares.parquet")
    own = t.join(share, on="grp").group_by("fit").agg(own=(pl.col("share") ** 2).sum())
    tr = pl.read_parquet(RUN / "train.parquet").join(own, on="fit").join(sq, on=KEYS)
    tr = tr.with_columns(other=pl.col("effort") - pl.col("own") * pl.col("obs")).sort("fit", "i")
    return {f[0]: d for f, d in tr.partition_by("fit", as_dict=True).items()}


def prepare():
    import subprocess

    WORK.mkdir(parents=True, exist_ok=True)
    for source, name in ("train", "sq"), ("grid", "gridsq"):
        squares = pl.read_parquet(RUN / f"{source}.parquet").select(KEYS).unique().sort(KEYS)
        squares.write_parquet(WORK / f"{name}.parquet")
    subprocess.run(["Rscript", str(Path(__file__).parent / "basis.R"), str(WORK)], check=True)


def pool():
    return Parallel(n_jobs=int(os.environ.get("JOBS", "8")), batch_size=4)
