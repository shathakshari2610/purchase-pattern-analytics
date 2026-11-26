"""Profile the raw dataset and write dataset_overview.md and column_profile.csv"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from common import RAW_CSV, ROOT

OUT = ROOT / "01_Database_Exploration"
raw = pd.read_csv(RAW_CSV, dtype=str)

prof = pd.DataFrame({
    "non_null": raw.notna().sum(),
    "missing": raw.isna().sum(),
    "unique_values": raw.nunique(),
    "example_1": raw.iloc[0],
    "example_2": raw.iloc[1],
})
prof.to_csv(OUT / "column_profile.csv")

dates = pd.to_datetime(raw["Present_Date"], format="%d-%m-%Y %H:%M", errors="coerce")
lines = [
    "# Raw dataset overview (transaction_data_raw.csv)", "",
    f"- Rows: {len(raw):,}", f"- Columns: {raw.shape[1]} ({', '.join(raw.columns)})",
    f"- Unique bills: {raw['BillNo'].nunique():,}", f"- Unique products: {raw['Itemname'].nunique():,}",
    f"- Unique customers: {raw['CustomerID'].nunique():,}", f"- Countries: {raw['Country'].nunique()}",
    f"- Date range: {dates.min()} to {dates.max()}", "",
    "## First 5 rows", "", raw.head().to_markdown(index=False), "",
    "## Column profile", "", prof.drop(columns=["example_2"]).to_markdown(),
]
(OUT / "dataset_overview.md").write_text("\n".join(lines))
print("written")
