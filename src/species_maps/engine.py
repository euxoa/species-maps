"""The occurrence model, fitted one map at a time with priors learnt from all of them. See METHOD.md, section 5.

    logit p = b0 + Z u + F g,    u ~ N(0, 1/lambda),    log lambda ~ N(m, s^2),    g ~ N(mean, cov)

Z is the bending part of a thin plate spline. F has the effort curve (three columns) and the plane that the spline
does not penalise (two columns with flat priors). For each lambda on a grid we get the mode of the coefficients and
the Laplace approximation of the log evidence, which with flat priors is the REML of mgcv. Lambda is averaged over.
"""

import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl
from scipy.special import expit

from . import spline

KEYS = ["n", "e"]
LOG_LAMBDA = np.linspace(-3.5, 2.5, 13) * np.log(10)
KNOTS = np.log([1.0, 10.0, 60.0, 300.0])  # of the effort curve, in species


@dataclass(frozen=True)
class Prior:
    """What the maps have in common. Zero rows and columns of `prec` are flat priors."""

    mean: np.ndarray
    prec: np.ndarray
    m: float = 0.0
    s: float = np.inf

    @staticmethod
    def flat(size: int) -> "Prior":
        return Prior(np.zeros(size), np.zeros((size, size)))

    @staticmethod
    def vague(learnt: np.ndarray) -> "Prior":
        return Prior(np.zeros(len(learnt)), np.diag(learnt / 4.0), -1.0, 4.0)


@dataclass
class Fit:
    weight: np.ndarray  # of each lambda
    coef: np.ndarray  # modes, one row per lambda: u, g, b0
    g: np.ndarray  # posterior mean and covariance of g
    cov: np.ndarray
    converged: bool


def effort_curve(effort: np.ndarray) -> np.ndarray:
    """Natural cubic spline of log effort: a straight line outside the end knots."""
    x = np.log(effort)

    def d(k):
        last = np.clip(x - KNOTS[-1], 0, None) ** 3
        return (np.clip(x - KNOTS[k], 0, None) ** 3 - last) / (KNOTS[-1] - KNOTS[k])

    return np.column_stack([x - KNOTS[1:3].mean(), (d(0) - d(2)) / 10, (d(1) - d(2)) / 10])


def design(Z: np.ndarray, F: np.ndarray) -> np.ndarray:
    return np.column_stack([Z, F, np.ones(len(Z))])


def newton(A, A32, y, P, mean, b, tol=1e-8, max_iter=60):
    """Mode of the penalised likelihood: coefficients, Hessian, objective, whether converged.

    The Hessian is in single precision for speed, the gradient and the objective in double."""

    def objective(b):
        eta = A @ b
        return y @ eta - np.logaddexp(0, eta).sum() - 0.5 * (b - mean) @ P @ (b - mean)

    def hessian(b):
        p = expit(A @ b)
        w = np.maximum(p * (1 - p), 1e-12).astype(np.float32)
        return ((A32.T * w) @ A32).astype(float) + P

    f = objective(b)
    for _ in range(max_iter):
        step = np.linalg.solve(hessian(b), A.T @ (y - expit(A @ b)) - P @ (b - mean))
        t = 1.0
        while (new := objective(b + t * step)) < f - 1e-10 and t > 1e-6:
            t /= 2
        b, gain, f = b + t * step, new - f, new
        if gain < tol * (abs(f) + 1):
            return b, hessian(b), f, True
    return b, hessian(b), f, False


def fit_map(Z, F, y, prior: Prior, start: Fit | None = None) -> Fit:
    """Fit one map. An earlier fit of it gives starting points, and lambdas far from any weight in it are skipped."""
    A = design(Z, F)
    A32 = A.astype(np.float32)
    q, n = Z.shape[1], len(LOG_LAMBDA)
    g = slice(q, -1)
    mean = np.r_[np.zeros(q), prior.mean, 0]
    P = np.eye(A.shape[1]) * 1e-9
    P[g, g] += prior.prec
    tried = np.ones(n, bool)
    if start is not None:
        w = np.r_[0, start.weight, 0]
        tried = np.maximum(np.maximum(w[:-2], w[2:]), w[1:-1]) > 1e-4
    b = mean.copy()
    b[-1] = np.log(max(y.mean(), 1e-4)) - F.mean(axis=0) @ prior.mean
    coef, cov = np.zeros((n, len(b))), np.zeros((n, F.shape[1], F.shape[1]))
    evidence, converged = np.full(n, -np.inf), np.ones(n, bool)
    for j in np.flatnonzero(tried)[::-1]:  # stiff first, so that each start is close to the solution
        P[np.arange(q), np.arange(q)] = np.exp(LOG_LAMBDA[j])
        if start is not None and start.weight[j] > 0:
            b = start.coef[j]
        b, H, f, converged[j] = newton(A, A32, y, P, mean, b)
        evidence[j] = f + 0.5 * q * LOG_LAMBDA[j] - 0.5 * np.linalg.slogdet(H)[1]
        coef[j], cov[j] = b, np.linalg.inv(H)[g, g]
    weight = evidence - 0.5 * ((LOG_LAMBDA - prior.m) / prior.s) ** 2
    weight = np.exp(weight - weight.max())
    weight /= weight.sum()
    mode = coef[:, g]
    mu = weight @ mode
    second = np.einsum("j,jab->ab", weight, cov) + np.einsum("j,ja,jb->ab", weight, mode - mu, mode - mu)
    return Fit(weight, coef, mu, second, bool(converged[weight > 1e-4].all()))


def predict(f: Fit, Z: np.ndarray, F: np.ndarray) -> np.ndarray:
    """Probabilities, averaged over lambda. (Not over the coefficients: see IDEAS.md.)"""
    use = f.weight > 1e-4
    return expit(design(Z, F) @ f.coef[use].T) @ (f.weight[use] / f.weight[use].sum())


# Worker processes hold the spline basis, so that it is sent to each only once.
_Z = None


def _hold(Z):
    global _Z
    _Z = Z


def _fit(job, prior, start=None):
    i, F, y = job
    return fit_map(_Z[i], F, y, prior, start)


def _predict(f, i, F):
    return predict(f, _Z[i], F)


def workers(Z: np.ndarray, cores: int) -> ProcessPoolExecutor:
    for name in "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS":
        os.environ[name] = "1"  # read by the workers when they start
    quick = "forkserver" if "forkserver" in mp.get_all_start_methods() else None
    return ProcessPoolExecutor(cores, mp.get_context(quick), initializer=_hold, initargs=(Z,))


def learn(jobs: list, learnt: np.ndarray, pool, rounds: int = 6, tol: float = 0.05) -> Prior:
    """Empirical Bayes by EM: fit every map, set the prior to the spread found, repeat.

    A job is (rows of Z, F, y). `learnt` tells which columns of F get a prior; the others stay flat."""
    on = np.ix_(learnt, learnt)
    prior, fits = Prior.vague(learnt), [None] * len(jobs)
    for _ in range(rounds):
        fits = list(pool.map(_fit, jobs, [prior] * len(jobs), fits, chunksize=4))
        g, w = np.array([f.g for f in fits]), np.array([f.weight for f in fits])
        mean, prec = np.where(learnt, g.mean(axis=0), 0.0), np.zeros_like(prior.prec)
        d = (g - mean)[:, learnt]
        prec[on] = np.linalg.inv(np.mean([f.cov[on] for f in fits], axis=0) + d.T @ d / len(d))
        m = (w @ LOG_LAMBDA).mean()
        new = Prior(mean, prec, m, np.sqrt((w @ LOG_LAMBDA**2).mean() - m**2))
        sd = [1 / np.sqrt(np.diag(p.prec)[learnt]) for p in (prior, new)]
        change = np.r_[new.m - prior.m, new.s - prior.s, new.mean - prior.mean, sd[1] - sd[0]]
        prior = new
        if np.abs(change).max() < tol:
            break
    return prior


def columns(effort: np.ndarray, plane: np.ndarray) -> np.ndarray:
    """F of the model. With the same effort everywhere (the sea) there is only the plane."""
    return np.column_stack([effort_curve(effort), plane]) if np.ptp(effort) > 0 else plane


LEARNT = np.array([True, True, True, False, False])  # the effort curve, not the plane


def run(run_dir: Path, learn_from: list[str], min_squares: int, cores: int) -> None:
    """train (fit, n, e, effort, obs) and grid (fit, n, e, effort) -> fields (fit, n, e, p) and fits (diagnostics).

    Priors are learnt from the maps in learn_from. Fits with constant effort get flat priors."""
    train, grid = (pl.read_parquet(run_dir / f"{name}.parquet") for name in ("train", "grid"))
    squares = grid.select(KEYS).unique().sort(KEYS)
    Z, plane = spline.basis(squares)
    at = squares.with_row_index("i")
    by_fit = lambda d: {
        k[0]: x for k, x in d.join(at, on=KEYS).sort("fit", "i").partition_by("fit", as_dict=True).items()
    }
    train, grid = by_fit(train), by_fit(grid)
    count = {f: int(d["obs"].sum()) for f, d in train.items()}
    names = [f for f in train if count[f] >= min_squares]
    jobs = {}
    for f in names:
        i = train[f]["i"].to_numpy()
        jobs[f] = (
            i,
            columns(train[f]["effort"].to_numpy(), plane[i]),
            train[f]["obs"].to_numpy().astype(float),
        )
    with workers(Z, cores) as pool:
        prior = learn([jobs[f] for f in names if f in set(learn_from)], LEARNT, pool)
        flat = Prior.flat(plane.shape[1])
        priors = [prior if jobs[f][1].shape[1] == len(LEARNT) else flat for f in names]
        fits = list(pool.map(_fit, jobs.values(), priors, chunksize=4))
        rows = [grid[f]["i"].to_numpy() for f in names]
        cols = [columns(grid[f]["effort"].to_numpy(), plane[i]) if len(p.mean) == len(LEARNT) else plane[i]
                for f, i, p in zip(names, rows, priors, strict=True)]  # fmt: skip
        ps = list(pool.map(_predict, fits, rows, cols, chunksize=4))
    pl.concat(
        grid[f].select("fit", *KEYS).with_columns(p=pl.Series(p)) for f, p in zip(names, ps, strict=True)
    ).write_parquet(run_dir / "fields.parquet")
    status = {f: "ok" if r.converged else "not converged" for f, r in zip(names, fits, strict=True)}
    smooth = {f: float(r.weight @ LOG_LAMBDA) for f, r in zip(names, fits, strict=True)}
    pl.DataFrame(
        [(f, status.get(f, "too few"), count[f], len(train[f]), smooth.get(f)) for f in train],
        schema={"fit": str, "status": str, "n_obs": int, "n": int, "log_lambda": float},
        orient="row",
    ).write_parquet(run_dir / "fits.parquet")
