"""The YKJ (EPSG:2393) 10 km grid. A square is (n, e), its south-west corner in units of 10 km."""

import polars as pl

from .paths import STATIC

IN_FINLAND = (
    pl.col("n").is_between(650, 780, closed="none")
    & pl.col("e").is_between(300, 380, closed="none")
    & (pl.col("n") - pl.col("e") > 310)
)


def squares() -> pl.DataFrame:
    """Squares of the Finnish plant atlas. Lacks some southernmost ones, e.g. around Hanko."""
    return pl.read_csv(STATIC / "squares.csv", schema={"n": pl.Int32, "e": pl.Int32})


def prediction_squares(observed: pl.DataFrame) -> pl.DataFrame:
    """Atlas squares plus every square with observations."""
    return pl.concat([squares(), observed.select("n", "e")]).unique().sort("n", "e")


def border() -> pl.DataFrame:
    """Outline of Finland and Åland as rings of (e, n) points, in grid units."""
    return pl.read_parquet(STATIC / "border.parquet")


# Coastal squares that count as land when Åland is drawn. The first four are on the mainland
# and count as land always.
MAINLAND_COAST = [(666, 333), (665, 328), (666, 328), (666, 326)]
ALAND = [(667, 310), (667, 311), (667, 312), (668, 309), (668, 310), (669, 308), (669, 309),
         (669, 310), (669, 311), (670, 309), (670, 310), (670, 311), (670, 312), (671, 310),
         (672, 310)]  # fmt: skip


def sea_squares(keep_aland: bool) -> pl.DataFrame:
    """Classify squares as open sea (1) or not (0).

    The data only tell whether a square touches the sea. A coastal square is taken as sea if all
    its eight neighbours that exist in the grid are coastal too.
    """
    coastal = pl.read_csv(
        STATIC / "coastal_squares.csv", schema={"n": pl.Int32, "e": pl.Int32, "coastal": pl.Int32}
    )
    value = {(n, e): c for n, e, c in coastal.iter_rows()}
    land = set(MAINLAND_COAST + (ALAND if keep_aland else []))
    steps = [(dn, de) for dn in (-1, 0, 1) for de in (-1, 0, 1)]
    sea = [
        int((n, e) not in land and all(value.get((n + dn, e + de), 1) for dn, de in steps)) for n, e in value
    ]
    return coastal.select("n", "e").with_columns(sea=pl.Series(sea, dtype=pl.Int32))
