"""Thin plate regression spline over the squares (Wood 2003), as in mgcv's s(e, n, k = 100)."""

import numpy as np
import polars as pl
from scipy.sparse.linalg import eigsh


def basis(squares: pl.DataFrame, k: int = 100) -> tuple[np.ndarray, np.ndarray]:
    """Bending part and plane of the surface at the given squares, one row per square.

    The bending part has k - 3 columns. With independent normal coefficients of variance 1 / lambda, minus twice the
    log prior is lambda times the bending energy; units are such that lambda = 1 gives surfaces of sd 1.
    The plane has the northing and the easting in units of 100 km, centred.
    """
    x = squares.select("n", "e").to_numpy() / 10
    x -= x.mean(axis=0)
    r2 = ((x[:, None] - x[None]) ** 2).sum(axis=2)
    radial = 0.5 * r2 * np.log(np.where(r2 > 0, r2, 1))
    val, vec = eigsh(radial, k, which="LM", v0=np.ones(len(x)))
    flat = np.column_stack([np.ones(len(x)), x])
    free = np.linalg.qr((flat.T @ vec).T, mode="complete")[0][:, 3:]  # combinations with no flat part
    energy, rot = np.linalg.eigh(free.T @ (val[:, None] * free))
    Z = (vec * val) @ free @ rot / np.sqrt(energy)
    Z -= flat @ np.linalg.lstsq(flat, Z, rcond=None)[0]  # the plane takes care of this
    return Z / np.sqrt((Z**2).sum(axis=1).mean()), x
