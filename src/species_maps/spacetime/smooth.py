"""Smooth surfaces and curves: low-rank roots L of Gaussian processes, so that L @ N(0, I) is a random smooth one of variance 1."""

import numpy as np

MAP = ((30, 1.0), (10, 0.3)), 300  # Matern 3/2 kernels as (scale in 10 km, weight), and the rank of the root
CHANGE = ((25, 1.0),), 80
TIME = 4.0  # periods


def matern(x, y, scales):
    r = np.sqrt(((x[:, None] - y[None]) ** 2).sum(-1))
    K = sum(v * (1 + np.sqrt(3) * r / l) * np.exp(-np.sqrt(3) * r / l) for l, v in scales)
    return K / sum(v for _, v in scales)


def _eigen(x, scales, rank):
    w, V = np.linalg.eigh(matern(x, x, scales))
    return w[::-1][:rank], V[:, ::-1][:, :rank]


def root(x, kernel):
    w, V = _eigen(x, *kernel)
    return V * np.sqrt(np.maximum(w, 0))


def extension(new, old, kernel, constant=False):
    """Matrix that carries a surface of root(old, kernel), perhaps plus a constant, to other squares."""
    w, V = _eigen(old, *kernel)
    L, far = V * np.sqrt(w), matern(new, old, kernel[0]) @ V / np.sqrt(w)
    if constant:
        L, far = (np.column_stack([np.ones(len(x)), x]) for x in (L, far))
    return far @ np.linalg.pinv(L)


def time_root(periods, scale=TIME):
    """The same for curves in time, centred: the mean over time belongs to the map."""
    t = np.arange(periods, dtype=float)
    r = np.abs(t[:, None] - t[None])
    H = np.eye(periods) - 1 / periods
    w, V = np.linalg.eigh(H @ ((1 + np.sqrt(3) * r / scale) * np.exp(-np.sqrt(3) * r / scale)) @ H)
    k = w > 1e-3
    return (V[:, k] * np.sqrt(w[k])).astype(np.float32)
