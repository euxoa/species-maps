"""The model of all species through time: which species live where, since 1991. See METHOD.md.

    schemes     the national monitoring schemes, whose effort is known (monitoring.py downloads them)
    data        species x square x period, and the search behind them
    fit         the model, fitted eight times with random weights for parts of the country
    gauge       the level of trends where no scheme fixes it
    added       even and odd years of two-year species, and a species split off midway
    maps        probabilities at equal search, with uncertainty; change.py has the numbers of change
    atlas       a PDF of the maps of change

`run()` does it all. Files are in data/runs/spacetime/.
"""


def run(runs: int = 8) -> None:
    from . import added, data, fit, maps

    data.prepare()
    fit.run(range(runs))
    added.run(range(runs))
    maps.run(range(runs))
