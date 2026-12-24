"""Checks that need neither the data directory nor R."""

import polars as pl
import pytest

from species_maps import draw, effort, grid, laji, model, project, sources

D = pl.DataFrame(
    {
        "species": ["A a", "A a", "B b", "B b", "C c"],
        "grp": ["f", "f", "f", "f", "g"],
        "n": [670, 670, 670, 680, 670],
        "e": [330, 330, 330, 340, 330],
        "year": [2000, 2001, 2000, 2001, 2001],
        "n_records": [5, 1, 1, 1, 9],
    },
    schema_overrides={"n": pl.Int32, "e": pl.Int32, "year": pl.Int32},
)


def seen(method="count", borrow=None):
    borrow = borrow or {}
    s = effort.seen(D, effort.shares(D, method, 2, borrow), borrow)
    return {r[:3]: r[3] for r in s.iter_rows()}


def test_effort_counts_species_not_records():
    assert seen() == {("f", 670, 330): 2, ("f", 680, 340): 1, ("g", 670, 330): 1}


def test_borrowing_group_adds_no_effort_of_its_own():
    assert seen(borrow={"g": "f"}) == {("f", 670, 330): 2, ("f", 680, 340): 1}


def test_topic_shares_sum_to_one_and_keep_species_count():
    share = effort.family_topics(D, 2)
    assert share.group_by("grp").agg(pl.col("share").sum())["share"].to_list() == pytest.approx([1, 1])
    assert sum(seen("topics").values()) == pytest.approx(4)


def test_parity_split():
    p = project.Project("x", "x", "x", species=["A a", "B b"], two_year=["B b"])
    t = model.targets(p, D)
    assert t["fit"].to_list() == ["A_a", "B_b", "B_b_0", "B_b_1"]
    s = model.presences(D, t)
    where = lambda f: s.filter(pl.col("fit") == f).select("n", "e").rows()
    assert where("B_b_0") == [(670, 330)]
    assert where("B_b_1") == [(680, 340)]
    assert len(where("A_a")) == 1


def test_dots_are_the_most_surprising_squares():
    n = list(range(660, 690))
    field = pl.DataFrame({"n": n, "e": 330, "p": [i / 100 for i in range(30)]})
    assert draw.dots(field, field.select("n", "e"))["n"].to_list() == n[: draw.MAX_DOTS]
    assert draw.dots(None, field.select("n", "e")).height == 30


def test_sea_squares_match_the_2017_code():
    assert grid.sea_squares(keep_aland=True)["sea"].sum() == 328
    assert grid.sea_squares(keep_aland=False)["sea"].sum() == 343


def test_all_projects_load():
    assert {project.load(n).name for n in project.names()} == set(project.names())


def test_laji_pages(monkeypatch):
    key = dict(
        zip(laji.FIELDS, ["http://tun.fi/MX.1", "A a", "http://tun.fi/MX.2", "2020", "667.0", "333.0"])
    )
    pages = {
        1: {"lastPage": 2, "results": [{"aggregateBy": key, "count": 3}]},
        2: {
            "lastPage": 2,
            "results": [{"aggregateBy": key | {"gathering.conversions.ykj10km.lat": ""}, "count": 1}],
        },
    }
    monkeypatch.setattr(laji, "get", lambda s, path, params: pages[params["page"]])
    monkeypatch.setattr(laji.time, "sleep", lambda s: None)
    assert laji.fetch_year(None, 2020).rows() == [("MX.1", "A a", "MX.2", 2020, 667, 333, 3)]


def test_download_becomes_observations(tmp_path, monkeypatch):
    monkeypatch.setattr(sources, "RAW", tmp_path)
    out = tmp_path / "laji_2026-01-01"
    out.mkdir()
    row = {"species_id": "MX.0", "name": "A a", "family_id": "MX.2", "year": 2020, "n": 667, "e": 333}
    renamed = row | {"species_id": "MX.61560", "name": "Speranza brunneata"}
    foreign = row | {"species_id": "7F86B"}
    rows = [
        row | {"n_records": 3},
        row | {"n_records": 1},
        renamed | {"n_records": 1},
        foreign | {"n_records": 9},
    ]
    pl.DataFrame(rows).write_parquet(out / "2020.parquet")
    assert sources.laji_latest().rows() == [
        ("A a", "MX.2", 667, 333, 2020, 4),
        ("Macaria brunneata", "MX.2", 667, 333, 2020, 1),
    ]


def test_species_list_of_another_project():
    old, new = project.load("lepidoptera-2024"), project.load("lepidoptera-2026")
    assert new.species == old.species and new.two_year == old.two_year
    assert len(new.species) == 266
