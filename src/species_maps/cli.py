import argparse
from pathlib import Path

import polars as pl

from . import project, sources


def main() -> None:
    ap = argparse.ArgumentParser(prog="maps", description="Effort-corrected species maps of Finland")
    sub = ap.add_subparsers(dest="step", required=True)
    for step, text in (
        ("fit", "fit the models of a project"),
        ("draw", "draw the maps of a fitted project"),
        ("all", "fit and draw"),
        ("test", "predict left-out squares with the model of a fitted project"),
    ):
        s = sub.add_parser(step, help=text)
        s.add_argument("project", choices=project.names())
        s.add_argument("--cores", type=int, default=8)
    s = sub.add_parser("model", help="fit the model of all species through time, for the site and the atlas")
    s.add_argument("--runs", type=int, default=8)
    s = sub.add_parser("web", help="make the web site from the maps of `model`")
    s.add_argument(
        "--out", type=Path, help="folder, if not output/web, which is the one that `publish` takes"
    )
    sub.add_parser(
        "site", help="everything from the download to the web site: ingest laji_latest, model, web"
    )
    sub.add_parser("atlas", help="draw the PDF of the maps of change")
    s = sub.add_parser("ingest", help="rebuild data/obs from data/raw")
    s.add_argument("source", nargs="*", metavar="SOURCE")
    s = sub.add_parser("fetch", help="download Lepidoptera records from laji.fi (needs LAJI_TOKEN)")
    s.add_argument("first_year", type=int)
    s.add_argument("last_year", type=int)
    sub.add_parser("names", help="update common names from laji.fi (needs LAJI_TOKEN) and Wikidata")
    sub.add_parser("publish", help="put the web site made with `web` on GitHub Pages")
    a = ap.parse_args()

    if a.step == "ingest":
        for name in a.source or [s for s in sources.SOURCES if s != "laji_latest"]:
            d = sources.load(name, rebuild=True)
            print(
                f"{name}: {d.height} rows, {d['species'].n_unique()} species, {d.select('n', 'e').n_unique()} squares"
            )
    elif a.step == "fetch":
        from . import laji

        print(laji.fetch(a.first_year, a.last_year))
        print(laji.fetch_border(a.first_year, a.last_year))
        from .spacetime import monitoring

        print(monitoring.fetch(a.last_year))
    elif a.step == "model":
        from . import spacetime

        spacetime.run(a.runs)
    elif a.step == "site":
        from . import spacetime, web

        sources.load("laji_latest", rebuild=True)
        spacetime.run()
        print(web.build())
    elif a.step == "atlas":
        from .spacetime import atlas

        atlas.draw()
    elif a.step == "web":
        from . import web

        print(web.build(a.out or web.OUT))
    elif a.step == "publish":
        from . import web

        print(web.publish())
    elif a.step == "names":
        from . import names

        print(names.fetch())
    else:
        from . import draw, model

        p = project.load(a.project)
        if a.step in ("fit", "all"):
            fits = model.fit(p, a.cores)
            print(fits["status"].value_counts(sort=True))
            print(fits.filter(~pl.col("status").is_in(["ok", "too few"])))
        if a.step in ("draw", "all"):
            print(f"{draw.draw(p)} maps in {p.map_dir}")
        if a.step == "test":
            from . import heldout

            left_out = heldout.predictions(p, a.cores)
            left_out.write_parquet(p.run_dir / "heldout.parquet")
            print(heldout.by_size(heldout.loss(left_out)))
