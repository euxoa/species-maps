# /// script
# requires-python = ">=3.12"
# dependencies = ["polars", "requests", "shapely"]
# ///
"""Make static/border.parquet: `uv run static/make_border.py`.

The outline is dissolved from the major regions of Finland, 1:1 000 000, by Statistics Finland (CC BY 4.0),
which are cut along the coastline. The service projects them to YKJ.
"""

from pathlib import Path

import polars as pl
import requests
from shapely.geometry import shape
from shapely.ops import unary_union

URL = "https://geo.stat.fi/geoserver/tilastointialueet/wfs"
PARAMS = {
    "service": "WFS",
    "version": "2.0.0",
    "request": "GetFeature",
    "typeNames": "tilastointialueet:suuralue1000k_2026",
    "outputFormat": "application/json",
    "srsName": "EPSG:2393",
}
MIN_AREA = 4e6  # m2; smaller islands would only clutter the map
TOLERANCE = 100  # m

regions = requests.get(URL, params=PARAMS, timeout=120).json()["features"]
# The small buffer closes slivers between the regions.
country = unary_union([shape(r["geometry"]).buffer(1) for r in regions]).buffer(-1)
rings = [p.simplify(TOLERANCE).exterior.coords for p in country.geoms if p.area > MIN_AREA]
rows = [(i + 1, round(e / 1e4, 4), round(n / 1e4, 4)) for i, ring in enumerate(rings) for e, n in ring]
border = pl.DataFrame(rows, schema=["ring", "e", "n"], orient="row")
border.write_parquet(Path(__file__).parent / "border.parquet", compression="zstd")
print(f"{len(rings)} rings, {border.height} points")
