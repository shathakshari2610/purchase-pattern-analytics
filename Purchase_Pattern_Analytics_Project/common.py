"""Shared paths and small helpers used by every script in this project."""
import json
from pathlib import Path

try:
    ROOT = Path(__file__).resolve().parent
except NameError:                       # running inside a notebook
    ROOT = Path.cwd()
    if not (ROOT / "common.py").exists():
        ROOT = ROOT.parent

RAW_CSV      = ROOT / "01_Database_Exploration" / "transaction_data_raw.csv"
CLEAN_CSV    = ROOT / "02_Data_Cleaning" / "cleaned_transactions.csv"
BASKET_CSV   = ROOT / "02_Data_Cleaning" / "basket_matrix_uk.csv"
FIG_DIR      = ROOT / "05_Visualizations"
RESULTS_JSON = ROOT / "10_Evidence" / "pipeline_results.json"

MIN_SUPPORT    = 0.02   # an itemset must appear in at least 2% of UK bills
MIN_CONFIDENCE = 0.50   # "strong" rule filter
MIN_LIFT       = 3.0    # "strong" rule filter


def save_result(section, values):
    """Store numbers from a script so the reports can quote them exactly."""
    data = json.loads(RESULTS_JSON.read_text()) if RESULTS_JSON.exists() else {}
    data[section] = values
    RESULTS_JSON.write_text(json.dumps(data, indent=2, default=str))


def load_results():
    return json.loads(RESULTS_JSON.read_text())
