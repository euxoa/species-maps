from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "static"
PROJECTS = ROOT / "projects"
R_SCRIPT = ROOT / "r" / "gam.R"
RAW = ROOT / "data" / "raw"
OBS = ROOT / "data" / "obs"
RUNS = ROOT / "data" / "runs"
OUTPUT = ROOT / "output"
