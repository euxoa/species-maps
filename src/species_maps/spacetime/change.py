"""Numbers of change of a species: squares, fronts and their speed, with uncertainty from the runs.

Change is the mean of the last two periods (2021-26) minus the mean of the first three (1991-99). A front is where p crosses one
half; its speed is the area won per year divided by the length of the front: positive when the species spreads.
"""

import numpy as np

from .data import STEP

EARLY, LATE = slice(0, 3), slice(-2, None)
RECENT = 5  # period 2006-08
COLUMNS = [
    "early",
    "late",
    "log_ratio",
    "log_ratio_sd",
    "gained",
    "lost",
    "front",
    "front_sd",
    "recent",
    "recent_sd",
]


def fade(ratio):
    """How strongly a change is shown, by its size in standard deviations: 0 up to one, 1 from three on. A cut would draw a line of
    its own on the maps. As in web/app.js."""
    t = np.clip((np.abs(ratio) - 1) / 2, 0, 1)
    return t * t * (3 - 2 * t)


def fronts(P, ne):
    """Squares with p > 1/2 and length of the edge between them and the rest, for square x period.

    Length from the number of neighbours on different sides, in four directions (Crofton): within 5 to 6% whatever way the front runs.
    With the two directions of the grid alone, a front straight from west to east would be 21% too short.
    """
    g = np.zeros((122, 74, P.shape[1]), np.int8)
    g[ne[:, 0] - 659, ne[:, 1] - 304] = np.where(P > 0.5, 1, -1)
    differ = lambda x, y: (x * y == -1).sum((0, 1))
    straight = differ(g[1:], g[:-1]) + differ(g[:, 1:], g[:, :-1])
    slanted = differ(g[1:, 1:], g[:-1, :-1]) + differ(g[1:, :-1], g[:-1, 1:])
    return (P > 0.5).sum(0), np.pi / 8 * (straight + slanted / np.sqrt(2))


def speed(area, length, a, b):
    """km per year between periods a and b."""
    mean = (length[a:b] + length[a + 1 : b + 1]).sum() / 2
    return 10 * (area[b] - area[a]) / (STEP * mean) if mean > 8 * (b - a) else np.nan


def numbers(P, shown, ne):
    """The COLUMNS for one species. P: run x square x period; shown: change by square, faded where uncertain."""
    F, last = [fronts(p, ne) for p in P], P.shape[2] - 1
    v = np.array([speed(*f, 0, last) for f in F])
    w = np.array([speed(*f, RECENT, last) for f in F])
    total = P.sum(1)
    early, late = total[:, EARLY].mean(1), total[:, LATE].mean(1)
    both = lambda x: [float(x.mean()), float(x.std(ddof=1))] if np.isfinite(x).all() else [None, None]
    return [
        float(early.mean()),
        float(late.mean()),
        *both(np.log(late / early)),
        float(shown.clip(0).sum()),
        float(-shown.clip(None, 0).sum()),
        *both(v),
        *both(w),
    ]
