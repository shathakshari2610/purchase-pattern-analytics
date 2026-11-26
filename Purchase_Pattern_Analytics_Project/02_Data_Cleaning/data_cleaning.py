# %% [markdown]
# # Week 2: Data cleaning and transformation
# Every cleaning step is counted and written to `cleaning_log.csv`, so nothing is hidden.

# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent)) if "__file__" not in globals() else sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from common import RAW_CSV, CLEAN_CSV, BASKET_CSV, MIN_SUPPORT, save_result

# %% [markdown]
# ## 1. Load the raw file
# Read everything as text first. The export has 2 broken rows and a Price column with mixed types,
# so I convert the types myself and decide what to drop.

# %%
raw = pd.read_csv(RAW_CSV, dtype=str)
df = raw.copy()
df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce")
df["Present_Date"] = pd.to_datetime(df["Present_Date"], format="%d-%m-%Y %H:%M", errors="coerce")
print("Raw rows:", len(df))

# %% [markdown]
# ## 2. Cleaning steps (each one logged)

# %%
log = []
def step(category, what, before, after, why):
    log.append({"step": len(log) + 1, "category": category, "action": what,
                "rows_before": before, "rows_after": after,
                "rows_affected": before - after, "reason": why})

d = df.copy()

# 1. broken rows
n = len(d)
d = d.dropna(subset=["Quantity", "Price", "Present_Date", "Country"])
step("Inconsistency", "Drop rows broken during export", n, len(d),
     "Field values spilled into the wrong columns, so Quantity/Price/Date/Country could not be read.")

# 2. missing item names
n = len(d)
d = d.dropna(subset=["Itemname"])
step("Missing values", "Drop rows with no Itemname", n, len(d),
     "A basket row without a product cannot be used in market basket analysis.")

# 3. product-name consistency (same product written with extra spaces)
before_names = d["Itemname"].nunique()
cleaned_names = d["Itemname"].str.replace(r"\s+", " ", regex=True).str.strip().str.upper()
rows_changed = int((cleaned_names != d["Itemname"]).sum())
d["Itemname"] = cleaned_names
step("Inconsistency", f"Standardise product names (trim, single spaces, upper case): {before_names} -> {d['Itemname'].nunique()} unique names",
     len(d), len(d), f"{rows_changed:,} rows had inconsistent spacing; the same product was counted as different items.")

# 4. country labels
country_map = {"RSA": "South Africa", "USA": "United States"}
changed = int(d["Country"].isin(country_map).sum())
d["Country"] = d["Country"].replace(country_map)
step("Inconsistency", "Spell out country codes (RSA, USA)", len(d), len(d),
     f"{changed:,} rows used abbreviations while other rows use full names.")

# 5. duplicates
n = len(d)
d = d.drop_duplicates()
step("Inconsistency", "Drop exact duplicate rows", n, len(d), "Identical rows are repeated entries.")

# 6. non-product lines
non_products = ["POSTAGE", "DOTCOM POSTAGE", "MANUAL", "NEXT DAY CARRIAGE", "CARRIAGE", "DISCOUNT",
                "SAMPLES", "BANK CHARGES", "AMAZON FEE", "CRUK COMMISSION", "ADJUSTMENT",
                "ADJUST BAD DEBT", "AMAZON", "CHECK", "?", "DAMAGED", "DAMAGES", "FOUND",
                "SOLD AS SET ON DOTCOM", "UNSALEABLE, DESTROYED."]
n = len(d)
d = d[~d["Itemname"].isin(non_products)]
step("Inconsistency", "Drop non-product lines (postage, fees, adjustments, stock notes)", n, len(d),
     "They are not products customers chose, and postage would appear to go with everything.")

# 7. returns and zero prices
n = len(d)
d = d[(d["Quantity"] > 0) & (d["Price"] > 0)]
step("Inconsistency", "Drop Quantity <= 0 or Price <= 0", n, len(d),
     "Returns and write-offs are not purchases; zero prices are free stock adjustments.")

# 8. adjustment bills
n = len(d)
d = d[d["BillNo"].str.fullmatch(r"\d+")]
step("Inconsistency", "Drop bills with a letter in the number (accounting adjustments)", n, len(d),
     "Bill numbers starting with a letter are bad-debt adjustments, not sales.")

# %% [markdown]
# ## 3. Missing values that are kept
# `CustomerID` is empty on many rows. Basket analysis works per bill, so I keep these rows and add a flag column.

# %%
d["CustomerID_missing"] = d["CustomerID"].isna()
missing_cust_rows = int(d["CustomerID_missing"].sum())
step("Missing values", "Keep rows with missing CustomerID and add flag column 'CustomerID_missing'", len(d), len(d),
     f"{missing_cust_rows:,} rows have no customer. Dropping them would lose valid baskets.")

# %% [markdown]
# ## 4. Outliers
# Quantity and Price have extreme values. The basket matrix only uses present / not present,
# so outliers do not change Apriori. They do distort revenue and averages, so I cap
# (winsorise) both columns at the 99.9th percentile and keep the original values in separate columns.

# %%
d["Quantity_original"] = d["Quantity"]
d["Price_original"] = d["Price"]
q_cap = float(d["Quantity"].quantile(0.999))
p_cap = float(d["Price"].quantile(0.999))
q_n = int((d["Quantity"] > q_cap).sum())
p_n = int((d["Price"] > p_cap).sum())
d["Quantity"] = d["Quantity"].clip(upper=q_cap)
d["Price"] = d["Price"].clip(upper=p_cap)
step("Outliers", f"Cap Quantity at the 99.9th percentile ({q_cap:.0f} units)", len(d), len(d),
     f"{q_n:,} rows had a larger quantity (maximum before capping: {d['Quantity_original'].max():,.0f}).")
step("Outliers", f"Cap Price at the 99.9th percentile ({p_cap:.2f})", len(d), len(d),
     f"{p_n:,} rows had a higher unit price (maximum before capping: {d['Price_original'].max():,.2f}).")

# %% [markdown]
# ## 5. Derived columns

# %%
# 41 bills have lines stamped a minute apart, so use the first timestamp as the bill time
bill_time = d.groupby("BillNo")["Present_Date"].transform("min")
multi_time = int((d.groupby("BillNo")["Present_Date"].nunique() > 1).sum())
d["Present_Date"] = bill_time
step("Inconsistency", "Use one timestamp per bill (earliest line)", len(d), len(d),
     f"{multi_time} bills had lines with slightly different timestamps.")

d["Revenue"] = d["Quantity"] * d["Price"]
d["Month"] = d["Present_Date"].dt.to_period("M").astype(str)
d["Weekday"] = d["Present_Date"].dt.day_name()
d["Hour"] = d["Present_Date"].dt.hour
d["CustomerID"] = d["CustomerID"].astype("Int64")

cleaning_log = pd.DataFrame(log)
cleaning_log.to_csv(CLEAN_CSV.parent / "cleaning_log.csv", index=False)
cleaning_log

# %% [markdown]
# ## 6. Transform for Market Basket Analysis
# One row per bill, one True/False column per product. UK bills only (the large majority of the data, and
# baskets differ by market). Products under the minimum support can never be in a frequent itemset, so they are left out of the matrix.

# %%
uk = d[d["Country"] == "United Kingdom"]
n_baskets = uk["BillNo"].nunique()
item_support = uk.groupby("Itemname")["BillNo"].nunique() / n_baskets
keep = item_support[item_support >= MIN_SUPPORT].index

basket = (uk[uk["Itemname"].isin(keep)].assign(v=True)
          .pivot_table(index="BillNo", columns="Itemname", values="v", aggfunc="max", fill_value=False)
          .reindex(uk["BillNo"].unique(), fill_value=False).astype(bool))
print("Basket matrix:", basket.shape)

# %% [markdown]
# ## 7. Save outputs

# %%
d.to_csv(CLEAN_CSV, index=False)
basket.astype(int).to_csv(BASKET_CSV)

summary = {
    "raw_rows": int(len(df)), "clean_rows": int(len(d)),
    "rows_removed": int(len(df) - len(d)),
    "pct_removed": round(100 * (len(df) - len(d)) / len(df), 2),
    "raw_bills": int(df["BillNo"].nunique()), "clean_bills": int(d["BillNo"].nunique()),
    "raw_products": int(df["Itemname"].nunique()), "clean_products": int(d["Itemname"].nunique()),
    "missing_customer_rows_kept": missing_cust_rows,
    "quantity_cap": q_cap, "quantity_capped_rows": q_n,
    "price_cap": p_cap, "price_capped_rows": p_n,
    "uk_bills": int(n_baskets), "uk_share_bills_pct": round(100 * n_baskets / d["BillNo"].nunique(), 1),
    "basket_matrix_shape": list(basket.shape), "frequent_items_in_matrix": int(len(keep)),
    "uk_products_total": int(uk["Itemname"].nunique()),
}
save_result("cleaning", summary)
print(summary)
