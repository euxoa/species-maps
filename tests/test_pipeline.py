"""Checks that do not need the data directory."""

import numpy as np
import polars as pl
import pytest

from species_maps import (
    draw,
    effort,
    engine,
    grid,
    heldout,
    laji,
    model,
    names,
    project,
    sources,
    spline,
    web,
)
from species_maps.paths import STATIC
from species_maps.spacetime import change, gauge, maps, smooth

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


def test_species_of_the_site_are_listed_once():
    t = pl.read_csv(STATIC / "site_species.csv")
    assert t["species"].is_unique().all() and set(t["list"].drop_nulls()) == {"easy", "macros", "micros"}
    assert (
        t.filter(pl.col("list").is_null())["two_year"] == 1
    ).all()  # on the page anyway, here for the cycle
    assert t.filter(pl.col("list") == "easy").height == len(project.load("lepidoptera-2024").species)


def test_own_record_is_what_the_species_adds():
    share = effort.shares(D, "count", 0, {"g": "f"})
    assert dict(effort.own(share, {"g": "f"}).iter_rows()) == {"f": 1, "g": 0}


def test_full_lists_find_the_trend_of_complete_squares():
    # Squares on two latitudes with 40 and 20 species, all seen every year, and beginnings of lists elsewhere.
    rows = [
        (f"s{k}", "f", n, e, year, 1)
        for n, e, size, years in [(670, 330, 40, 5), (670, 340, 40, 5), (770, 330, 20, 5), (770, 340, 20, 5)]
        + [(700 + i, 335, 3, 1) for i in range(9)]
        for k in range(size)
        for year in range(2000, 2000 + years)
    ]
    d = pl.DataFrame(rows, schema=D.schema, orient="row")
    squares = pl.DataFrame(
        {"n": [670, 720, 770], "e": [330, 335, 340]}, schema={"n": pl.Int32, "e": pl.Int32}
    )
    full = effort.full_lists(d, effort.shares(d, "count", 0, {}), {}, squares)
    assert full["expected"].to_list() == pytest.approx([40, 800**0.5, 20])


SQUARES = pl.DataFrame(
    [(n, e) for n in range(660, 700) for e in range(320, 340)], schema=["n", "e"], orient="row"
)


def test_spline_bends_and_leaves_the_plane_out():
    Z, plane = spline.basis(SQUARES, k=30)
    assert Z.shape == (800, 27) and plane.shape == (800, 2)
    assert np.abs(plane.T @ Z).max() < 1e-6 and np.abs(Z.sum(axis=0)).max() < 1e-6


def test_model_recovers_range_and_effort():
    rng = np.random.default_rng(0)
    Z, plane = spline.basis(SQUARES, k=30)
    E = rng.lognormal(3, 1, 800)
    logit = -4 - 3 * plane[:, 0] + 1.5 * np.log(E)
    y = (rng.random(800) < 1 / (1 + np.exp(-logit))).astype(float)
    F = engine.columns(E, plane)
    p = engine.predict(engine.fit_map(Z, F, y, engine.Prior.vague(engine.LEARNT)), Z, F)
    assert np.abs(p - 1 / (1 + np.exp(-logit))).mean() < 0.05


def test_prior_keeps_a_species_with_few_squares_sane():
    Z, plane = spline.basis(SQUARES, k=30)
    y = np.zeros(800)
    y[[5, 6, 25, 26]] = 1
    F = engine.columns(np.full(800, 20.0) + np.arange(800) % 7, plane)
    f = engine.fit_map(Z, F, y, engine.Prior.vague(engine.LEARNT))
    assert f.converged and np.abs(f.g[:3]).max() < 6


def test_folds_keep_blocks_together():
    f = SQUARES.with_columns(
        fold=pl.Series(heldout.folds(SQUARES)), block=pl.struct(pl.col("n") // 5, pl.col("e") // 5)
    )
    assert f.group_by("block").agg(pl.col("fold").n_unique())["fold"].max() == 1
    assert f["fold"].n_unique() == heldout.FOLDS


def test_similar_maps_are_placed_side_by_side():
    south, north = np.array([1.0, 1, 0, 0]), np.array([0.0, 0, 1, 1])
    place = web.likeness_order(np.array([south, north, south * 0.9, north * 0.9]))
    assert abs(place[0] - place[2]) == abs(place[1] - place[3]) == 1


def test_scientific_article_titles_are_not_common_names():
    w = {"name": "Eilema depressa", "en": "Katha depressa", "sv": "Grå lavspinnare (fjäril)"}
    assert names.english(w, {"Eilema"}) is None
    assert names.swedish(w, {"Eilema"}) == "grå lavspinnare"
    w = {"name": "Issoria lathonia", "en": "Issoria lathonia", "common": "Queen of Spain Fritillary"}
    assert names.english(w, {"Issoria"}) == "queen of Spain fritillary"


def test_groups_of_the_page_may_overlap():
    assert web.groups("Nymphalidae", "easy") == ["easy", "butterflies"]
    assert web.groups("Erebidae", "easy") == ["easy"]
    assert web.groups("Erebidae", "macros") == ["owlets"]
    assert web.groups("Tortricidae", "micros") == ["tortricoidea"]
    assert web.groups("Coleophoridae", "") == ["gelechioidea"]


def test_steady_finds_are_all_marked_and_others_fill_up_to_the_limit():
    n = list(range(660, 690))
    field = pl.DataFrame({"n": n, "e": [330] * 30, "p": [0.001 * k for k in range(29)] + [0.9]})
    years = pl.DataFrame(
        [(k, 330, y) for k in n[-3:] for y in (2015, 2018, 2022)], ["n", "e", "year"], orient="row"
    )
    old = pl.DataFrame(
        {"n": n[:1] * 3, "e": [330] * 3, "year": [2012, 2014, 2022]}
    )  # only one year since 2015
    x = web.marks(field, field.select("n", "e"), pl.concat([years, old]))
    assert len(x) == draw.MAX_DOTS
    assert [k for _, k, steady in x if steady] == n[-3:-1]  # the last one is no surprise
    assert [k for _, k, steady in x if not steady] == n[:10]
    many = pl.DataFrame(
        [(k, 330, y) for k in n for y in (2015, 2018, 2022)], ["n", "e", "year"], orient="row"
    )
    assert len(web.marks(field, field.select("n", "e"), many)) == 29
    assert len(web.marks(None, field.select("n", "e"), many)) == 30


def test_page_loads_its_own_version():
    page = web.versioned((web.PAGE / "index.html").read_text(), "abc")
    assert 'src="app.js?v=abc"' in page and 'href="style.css?v=abc"' in page


def test_border_records_get_the_square_with_most_of_them(tmp_path, monkeypatch):
    box = lambda n0, n1, e0, e1: {"n0": n0, "n1": n1, "e0": e0, "e1": e1}
    boxes = [
        box(6_669_000, 6_672_000, 3_331_000, 3_332_000),  # two thirds in 667:333
        box(6_668_000, 6_671_000, 3_331_000, 3_332_000),  # two thirds in 666:333
        box(6_669_500, 6_670_500, 3_339_500, 3_340_500),  # a quarter in each of four squares
        box(6_665_000, 6_690_000, 3_331_000, 3_332_000),  # too wide
        box(6_670_000, 6_680_000, 3_330_000, 3_340_000),  # exactly one square
        box("", "", "", ""),
    ]
    rows = [
        {"species_id": "http://tun.fi/MX.1", "name": "A b", "family_id": "http://tun.fi/MX.2", "coll": "c"}
        | {k: str(v) for k, v in b.items()}
        | {"acc": "1000", "n_records": i + 1, "year": 2020}
        for i, b in enumerate(boxes)
    ]
    (tmp_path / "border_2026-01-01").mkdir()
    pl.DataFrame(rows).write_parquet(tmp_path / "border_2026-01-01/2020.parquet")
    monkeypatch.setattr(sources, "RAW", tmp_path)
    got = sources.border().select("n_records", "n", "e").rows()
    assert got == [(1, 667, 333), (2, 666, 333), (5, 667, 333)]


def test_packed_maps_are_near_the_model():
    rng = np.random.default_rng(0)
    A, S, T = 90, 300, 12
    x = np.einsum("ak,ks->as", rng.normal(size=(A, 5)), rng.normal(size=(5, S)))[..., None] - 2
    x = (
        x
        + rng.normal(size=(A, 1, T))
        + np.einsum("ak,kst->ast", rng.normal(size=(A, 2)), rng.normal(size=(2, S, T)))
    )
    meta, raw = web.pack(x, np.exp(rng.normal(size=(A, 1)) + 0.2 * rng.normal(size=S)), np.arange(40))
    part, at = {}, 0
    for name, m in meta["parts"].items():
        n = m["rows"] * m["columns"]
        rows = np.frombuffer(raw, np.int8, n, at).reshape(m["rows"], m["columns"])
        part[name], at = rows * np.array(m["factors"])[:, None], at + n
    assert at == len(raw)
    moving = part["moving"].reshape(web.MOVING, T, S)
    back = (
        np.array(meta["level"])[:, None, None]
        + (part["loadings"].T @ part["standing"])[..., None]
        + part["own"].T[:, None]
    )
    back = back + np.einsum("ja,jts->ast", part["changes"], moving)
    assert np.abs(back - x).max() < 0.3 and np.corrcoef(back.ravel(), x.ravel())[0, 1] > 0.999


def test_smooth_surfaces_carry_over_to_other_squares():
    old = np.array([(n, e) for n in range(660, 700, 2) for e in range(320, 340, 2)], float)
    new, kernel = old[::3] + 1.0, (((25, 1.0),), 40)
    x = smooth.root(old, kernel) @ np.random.default_rng(0).normal(size=40) + 2
    same = smooth.extension(old, old, kernel, constant=True) @ x
    near = smooth.extension(new, old, kernel, constant=True) @ x
    assert np.abs(same - x).max() < 1e-3
    assert np.abs(near - x[::3]).max() < 0.5


def test_curves_in_time_have_no_level_of_their_own():
    assert np.abs(smooth.time_root(12).sum(0)).max() < 1e-4


def test_gauge_finds_a_drift_when_most_species_stand_still():
    rng = np.random.default_rng(0)
    slope = rng.uniform(0.5, 2, 400)
    own = np.where(rng.random(400) < 0.25, rng.normal(1.5, 0.5, 400), 0) + rng.normal(0, 0.05, 400)
    q, _ = gauge.drift(own + 0.3 * slope, slope[:, None], np.zeros(400, bool))
    assert q == pytest.approx(0.3, abs=0.03)


def test_good_observers_are_those_nearby():
    ne = np.array([[670, 330], [770, 340]])
    z = {"ne": ne, "us": np.repeat([0, 1], 20), "n": np.r_[np.arange(100, 120), np.arange(1, 21)]}
    z["R"] = np.r_[np.zeros(20), np.where(np.arange(20) >= 18, 5.0, 1.0)][:, None].astype(np.float32)
    assert maps.observers(z, ne)[:, 0] == pytest.approx([0, 5], abs=1e-3)


@pytest.mark.parametrize("degrees", [0, 20, 45, 70, 90])
def test_front_of_a_spreading_species(degrees):
    ne = np.array([(n, e) for n in range(660, 760) for e in range(310, 370)])
    a = np.radians(degrees)
    x = ne[:, 0] * np.cos(a) + ne[:, 1] * np.sin(a)
    front = np.median(x) - 15 + 3.0 * np.arange(12)  # 30 km a period, 10 km a year
    p = 1 / (1 + np.exp((x[:, None] - front) / 2))
    assert change.speed(*change.fronts(p, ne), 0, 11) == pytest.approx(10, rel=0.1)


def test_change_is_pale_where_uncertain():
    assert change.fade(np.array([-0.5, 1, 2, -3, 9])).tolist() == [0, 0, 0.5, 1, 1]


def test_two_year_species_have_a_group_of_their_own():
    from species_maps import web

    assert web.groups("Crambidae", "micros", True) == ["pyraloidea", "twoyear"]
    assert web.groups("Crambidae", "micros") == ["pyraloidea"]
    assert web.groups("Incurvariidae", "", True) == ["micros", "twoyear"]
