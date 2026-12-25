"""Common names and systematic order of Finnish Lepidoptera -> static/names_lepidoptera.csv, by laji.fi id.

laji.fi has Finnish names for nearly all, Swedish ones for about half of the larger species and hardly any English
ones. The gaps are filled from Wikidata (CC0), matched by scientific name: titles of Wikipedia articles, and for
English also the "taxon common name" property.
"""

import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import polars as pl
import requests

from . import laji
from .paths import STATIC

PATH = STATIC / "names_lepidoptera.csv"
FIELDS = "id,scientificName,vernacularName,parent,taxonomicOrder"
WIKIDATA = "https://query.wikidata.org/sparql"
QUERY = """
SELECT ?name ?en ?sv (GROUP_CONCAT(?c; separator="|") AS ?common) WHERE {
  VALUES ?name { %s }
  ?x wdt:P225 ?name .
  OPTIONAL { ?x wdt:P1843 ?c FILTER(LANG(?c) = "en") }
  OPTIONAL { ?a schema:about ?x; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?en }
  OPTIONAL { ?b schema:about ?x; schema:isPartOf <https://sv.wikipedia.org/>; schema:name ?sv }
} GROUP BY ?name ?en ?sv"""
BATCH = 300
CAPITALS = """Camberwell Spain Lapland Arctic Baltic Chinese European Essex Scotch Kentish Jersey V Arran December
Glanville Freija Frigga Niobe Hecla Jutta"""
PROPER = {p.lower(): p for p in CAPITALS.split()}
MISSPELT = {"pale cloudedyyellow": "pale clouded yellow", "deaths head hawkmoth": "death's-head hawkmoth"}


def fetch() -> Path:
    d = from_laji()
    genera = {n.split()[0] for n in d["name"]}
    wiki = from_wikidata(d["name"].to_list())
    fill = {
        "sv": {n: swedish(w, genera) for n, w in wiki.items()},
        "en": {n: english(w, genera) for n, w in wiki.items()},
    }
    look = lambda c: pl.col("name").replace_strict(fill[c], default=None, return_dtype=pl.String)
    d.with_columns(pl.coalesce(c, look(c)).alias(c) for c in fill).write_csv(PATH)
    return PATH


def from_laji() -> pl.DataFrame:
    rows, page, last = [], 1, 1
    with requests.Session() as s:
        s.headers.update({"Authorization": f"Bearer {laji.token()}", "API-Version": "1"})
        while page <= last:
            params = {"lang": "multi", "pageSize": 1000, "selectedFields": FIELDS, "page": page}
            r = laji.get(s, f"/taxa/{laji.LEPIDOPTERA}/species", params)
            rows += [_row(x) for x in r["results"]]
            last = r["lastPage"]
            page += 1
    text = {c: pl.String for c in ("fi", "sv", "en", "family_fi", "family_sv", "family_en")}
    return pl.DataFrame(rows, schema_overrides=text, infer_schema_length=None).sort("order", "mx")


def _row(taxon: dict) -> dict:
    family = taxon.get("parent", {}).get("family", {})
    common = lambda x, prefix: {prefix + c: x.get("vernacularName", {}).get(c) for c in ("fi", "sv", "en")}
    return (
        {"mx": taxon["id"], "name": taxon["scientificName"], "order": taxon.get("taxonomicOrder")}
        | common(taxon, "")
        | {"family": family.get("scientificName")}
        | common(family, "family_")
    )


def from_wikidata(names: list[str]) -> dict[str, dict]:
    batches = [names[i : i + BATCH] for i in range(0, len(names), BATCH)]
    with ThreadPoolExecutor(4) as pool:
        return {b["name"]: b for part in pool.map(_ask_wikidata, batches) for b in part}


def _ask_wikidata(names: list[str]) -> list[dict]:
    query = QUERY % " ".join(f'"{n}"' for n in names)
    agent = {"User-Agent": "species-names-script/0.1"}
    r = requests.post(WIKIDATA, data={"query": query, "format": "json"}, headers=agent, timeout=120)
    r.raise_for_status()
    return [{k: v["value"] for k, v in b.items()} for b in r.json()["results"]["bindings"]]


def _title(w: dict, language: str, genera: set[str]) -> str | None:
    """An article title without "(moth)", or nothing if it is a scientific name, present or old."""
    words = re.sub(r" \(.*\)$", "", w.get(language, "")).split()
    latin = not words or words[0] in genera or words[-1] == w["name"].split()[-1]
    return None if latin else " ".join(words)


def swedish(w: dict, genera: set[str]) -> str | None:
    t = _title(w, "sv", genera)
    return t and t[0].lower() + t[1:]


def english(w: dict, genera: set[str]) -> str | None:
    """The article title, or else the commonest of the names given, the shortest if tied."""
    names = Counter(x.lower() for x in w.get("common", "").split("|") if x)
    best = min(names, key=lambda x: (-names[x], len(x), x)) if names else None
    t = _title(w, "en", genera) or best
    return t and " ".join(PROPER.get(x, x) for x in MISSPELT.get(t.lower(), t.lower()).split())
