"""A project is projects/<name>.toml plus, optionally, projects/<name>.csv listing its species.

A project may use the list of another one: species_list = "<name>".
"""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from .paths import OUTPUT, PROJECTS, RUNS


@dataclass
class Effort:
    method: str = "count"  # "count": species seen in the square, within grp. "topics": see effort.py
    topics: int = 3
    borrow: dict[str, str] = field(default_factory=dict)  # grp -> grp whose effort it uses


@dataclass
class Draw:
    formats: list[str] = field(default_factory=lambda: ["png"])
    border: str | None = "#808080"
    border_width: float = 0.5
    grid: bool = False  # 100 km grid lines
    contours: bool = False
    dots: tuple[float, float] = (1.3, 2.6)  # diameter in squares: on a field, on an empty map


@dataclass
class Project:
    name: str
    title: str
    obs: str
    years: tuple[int, int] | None = None
    sea: str = "keep"  # "keep"; "fade": fade sea squares; "fade-aland": fade Åland too
    min_squares: int = 4  # with fewer observed squares only dots are drawn
    skip: list[str] = field(default_factory=list)  # species drawn as dots only
    two_year: list[str] = field(default_factory=list)  # also mapped by even and odd years
    species: list[str] | None = None  # None: all
    book_names: dict[str, str] = field(default_factory=dict)  # species -> its name in the book
    effort: Effort = field(default_factory=Effort)
    draw: Draw = field(default_factory=Draw)

    @property
    def run_dir(self) -> Path:
        return RUNS / self.name

    @property
    def map_dir(self) -> Path:
        return OUTPUT / self.name


def names() -> list[str]:
    return sorted(p.stem for p in PROJECTS.glob("*.toml"))


def load(name: str) -> Project:
    c = tomllib.loads((PROJECTS / f"{name}.toml").read_text())
    c["effort"] = Effort(**c.get("effort", {}))
    c["draw"] = Draw(**c.get("draw", {}))
    if (table := PROJECTS / f"{c.pop('species_list', name)}.csv").exists():
        d = pl.read_csv(table)
        c["species"] = d["species"].to_list()
        c["book_names"] = dict(d.select("species", "book_name").iter_rows())
        c["two_year"] = d.filter(pl.col("two_year") == 1)["species"].to_list()
    return Project(name=name, **c)
