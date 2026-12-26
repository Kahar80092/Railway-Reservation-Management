from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DOCS = ROOT / "docs"
REPORTS = ROOT / "reports"
STATIONS = pd.read_csv(DATA / "stations.csv")
CODES = STATIONS.code.tolist()
N_LEGS = len(CODES) - 1
CAPACITY = {"SL": 144, "3A": 72, "2A": 48}
HORIZON = 7
TEST_START = pd.Timestamp("2025-01-01")
SEED = 20807
