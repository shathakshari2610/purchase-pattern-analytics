# %% [markdown]
# # Week 1 and Week 3: EDA, statistics, outliers, missing values and trends
# Part A uses the RAW data (what the client gave us). Part B uses the CLEANED data.

# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])) if "__file__" in globals() else sys.path.insert(0, str(Path.cwd().parent))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from common import RAW_CSV, CLEAN_CSV, FIG_DIR, ROOT, save_result

sns.set_theme(style="whitegrid")
OUT = ROOT / "03_EDA_Analysis"
EDA_FIG = FIG_DIR / "eda"
TREND_FIG = FIG_DIR / "trends"

def save_fig(folder, name):
    plt.tight_layout()
    plt.savefig(folder / f"{name}.png", dpi=150, bbox_inches="tight")
    plt.close()

res = {}

# %% [markdown]
# ## Part A: raw data

# %%
raw = pd.read_csv(RAW_CSV, dtype=str)
df = raw.copy()
for c in ["Quantity", "Price", "CustomerID"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df["Present_Date"] = pd.to_datetime(df["Present_Date"], format="%d-%m-%Y %H:%M", errors="coerce")

res["raw_rows"], res["raw_cols"] = df.shape
res["raw_bills"] = int(df["BillNo"].nunique())
res["raw_products"] = int(df["Itemname"].nunique())
res["raw_customers"] = int(df["CustomerID"].nunique())
res["raw_countries"] = int(df["Country"].nunique())
res["date_min"] = str(df["Present_Date"].min())
res["date_max"] = str(df["Present_Date"].max())
res["raw_duplicates"] = int(df.duplicated().sum())

# %% [markdown]
# ### A1. Key statistics: mean, median, mode and more

# %%
rows = []
for c in ["Quantity", "Price"]:
    s = df[c].dropna()
    rows.append({
        "column": c, "count": int(s.count()), "mean": s.mean(), "median": s.median(),
        "mode": s.mode().iloc[0], "std": s.std(), "min": s.min(), "q1": s.quantile(.25),
        "q3": s.quantile(.75), "max": s.max(), "skewness": s.skew(), "kurtosis": s.kurt(),
    })
stats = pd.DataFrame(rows).round(3)
stats.to_csv(OUT / "summary_statistics_raw.csv", index=False)
res["stats"] = stats.set_index("column").to_dict("index")
stats

# %% [markdown]
# ### A2. Missing values

# %%
missing = pd.DataFrame({"missing_count": df.isna().sum(), "missing_percent": (df.isna().mean() * 100).round(2)})
missing.to_csv(OUT / "missing_values_raw.csv")
res["missing"] = missing.to_dict("index")

fig, ax = plt.subplots(figsize=(8, 4))
m = missing.sort_values("missing_percent")
ax.barh(m.index, m["missing_percent"], color="#c0392b")
for i, v in enumerate(m["missing_percent"]):
    ax.text(v + 0.3, i, f"{v:.1f}%", va="center")
ax.set_title("Missing values by column (raw data)")
ax.set_xlabel("Percent of rows missing")
save_fig(EDA_FIG, "01_missing_values")

# %% [markdown]
# ### A3. Outliers (IQR rule and z-score)

# %%
out_rows = []
for c in ["Quantity", "Price"]:
    s = df[c].dropna()
    q1, q3 = s.quantile(.25), s.quantile(.75)
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    z = (s - s.mean()) / s.std()
    out_rows.append({"column": c, "iqr_lower_fence": low, "iqr_upper_fence": high,
                     "iqr_outliers": int(((s < low) | (s > high)).sum()),
                     "iqr_outlier_pct": round(100 * ((s < low) | (s > high)).mean(), 2),
                     "zscore_gt_3": int((z.abs() > 3).sum()),
                     "min": s.min(), "max": s.max()})
outliers = pd.DataFrame(out_rows).round(2)
outliers.to_csv(OUT / "outlier_summary_raw.csv", index=False)
res["outliers"] = outliers.set_index("column").to_dict("index")
res["neg_qty_rows"] = int((df["Quantity"] < 0).sum())
res["zero_or_neg_price_rows"] = int((df["Price"] <= 0).sum())

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
sns.boxplot(x=df["Quantity"].dropna(), ax=axes[0], color="#6baed6", fliersize=2)
axes[0].set_title("Quantity (raw): extreme values on both sides")
axes[0].set_xlabel("Quantity per line")
sns.boxplot(x=df["Price"].dropna(), ax=axes[1], color="#fd8d3c", fliersize=2)
axes[1].set_title("Unit price (raw): a few very high prices")
axes[1].set_xlabel("Unit price")
save_fig(EDA_FIG, "02_outliers_boxplots_raw")

# %% [markdown]
# ## Part B: cleaned data

# %%
d = pd.read_csv(CLEAN_CSV, parse_dates=["Present_Date"], low_memory=False)

# distributions
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
sns.histplot(d["Quantity"], bins=60, log_scale=(False, True), ax=axes[0], color="#3182bd")
axes[0].set_title("Quantity per line (cleaned, capped at 99.9th percentile)")
axes[0].set_xlabel("Quantity")
axes[0].set_ylabel("Number of lines (log scale)")
sns.histplot(d["Price"], bins=60, log_scale=(False, True), ax=axes[1], color="#e6550d")
axes[1].set_title("Unit price (cleaned, capped at 99.9th percentile)")
axes[1].set_xlabel("Unit price")
axes[1].set_ylabel("Number of lines (log scale)")
save_fig(EDA_FIG, "03_distributions_clean")

clean_stats = d[["Quantity", "Price", "Revenue"]].agg(["mean", "median", "std", "min", "max"]).T.round(3)
clean_stats["mode"] = [d[c].mode().iloc[0] for c in clean_stats.index]
clean_stats.to_csv(OUT / "summary_statistics_clean.csv")
res["clean_stats"] = clean_stats.to_dict("index")

# product occurrences
bills_per_item = d.groupby("Itemname")["BillNo"].nunique().sort_values(ascending=False)
units_per_item = d.groupby("Itemname")["Quantity_original"].sum().sort_values(ascending=False)
rev_per_item = d.groupby("Itemname")["Revenue"].sum().sort_values(ascending=False)
pd.DataFrame({"bills": bills_per_item, "units": units_per_item, "revenue": rev_per_item}).sort_values("bills", ascending=False).head(50).round(2).to_csv(OUT / "top_50_products.csv")
res["top_items_by_bills"] = bills_per_item.head(10).to_dict()
res["top_items_by_units"] = units_per_item.head(10).to_dict()
res["top_items_by_revenue"] = rev_per_item.head(10).round(0).to_dict()

fig, axes = plt.subplots(1, 3, figsize=(20, 6))
for ax, s, title, xl, col in [
    (axes[0], bills_per_item.head(10), "Top 10 products by number of bills", "Bills containing the product", "#3182bd"),
    (axes[1], units_per_item.head(10), "Top 10 products by units sold", "Units sold", "#e6550d"),
    (axes[2], rev_per_item.head(10), "Top 10 products by revenue", "Revenue", "#31a354")]:
    s[::-1].plot(kind="barh", ax=ax, color=col)
    ax.set_title(title); ax.set_xlabel(xl); ax.set_ylabel("")
save_fig(EDA_FIG, "04_product_occurrences")

# basket size
basket_size = d.groupby("BillNo")["Itemname"].nunique()
res["basket_size"] = basket_size.describe().round(2).to_dict()
res["single_item_bills_pct"] = round(100 * (basket_size == 1).mean(), 1)
plt.figure(figsize=(8, 4.5))
sns.histplot(basket_size[basket_size <= 100], bins=50, color="#3182bd")
plt.axvline(basket_size.median(), color="red", ls="--", label=f"median = {basket_size.median():.0f}")
plt.title("Distinct products per bill (bills with up to 100 items)")
plt.xlabel("Distinct products in the basket"); plt.ylabel("Number of bills"); plt.legend()
save_fig(EDA_FIG, "05_basket_size")

# countries
cb = d.groupby("Country")["BillNo"].nunique().sort_values(ascending=False)
cr = d.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
res["uk_bill_share"] = round(100 * cb["United Kingdom"] / cb.sum(), 1)
res["uk_revenue_share"] = round(100 * cr["United Kingdom"] / cr.sum(), 1)
res["top_countries_by_bills"] = cb.head(5).to_dict()
res["top_countries_by_revenue"] = cr.head(5).round(0).to_dict()
res["countries_clean"] = int(d["Country"].nunique())
pd.DataFrame({"bills": cb, "revenue": cr.round(2)}).to_csv(OUT / "country_summary.csv")
fig, axes = plt.subplots(1, 2, figsize=(15, 5))
cb.head(10)[::-1].plot(kind="barh", ax=axes[0], color="#3182bd"); axes[0].set_title("Top 10 countries by number of bills"); axes[0].set_xlabel("Bills"); axes[0].set_ylabel("")
cr.head(10)[::-1].plot(kind="barh", ax=axes[1], color="#e6550d"); axes[1].set_title("Top 10 countries by revenue"); axes[1].set_xlabel("Revenue"); axes[1].set_ylabel("")
save_fig(EDA_FIG, "06_countries")

# %% [markdown]
# ## Part C: trends

# %%
bill_level = d.groupby("BillNo").agg(date=("Present_Date", "first"), revenue=("Revenue", "sum"), items=("Itemname", "nunique")).reset_index()
bill_level["Month"] = bill_level["date"].dt.to_period("M").astype(str)
monthly = bill_level.groupby("Month").agg(bills=("BillNo", "nunique"), revenue=("revenue", "sum")).reset_index()
monthly.round(2).to_csv(OUT / "monthly_trend.csv", index=False)
res["monthly"] = monthly.round(0).to_dict("records")
res["peak_month_bills"] = monthly.loc[monthly["bills"].idxmax(), "Month"]
res["peak_month_revenue"] = monthly.loc[monthly["revenue"].idxmax(), "Month"]

fig, axes = plt.subplots(1, 2, figsize=(15, 4.5))
axes[0].plot(monthly["Month"], monthly["bills"], marker="o", color="#3182bd")
axes[0].set_title("Number of bills per month"); axes[0].set_ylabel("Bills")
axes[1].plot(monthly["Month"], monthly["revenue"], marker="o", color="#e6550d")
axes[1].set_title("Revenue per month"); axes[1].set_ylabel("Revenue")
for ax in axes:
    ax.tick_params(axis="x", rotation=60); ax.set_xlabel("Month")
save_fig(TREND_FIG, "01_monthly_trend")

order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
bill_level["Weekday"] = bill_level["date"].dt.day_name()
bill_level["Hour"] = bill_level["date"].dt.hour
wk = bill_level.groupby("Weekday")["BillNo"].nunique().reindex(order)
hr = bill_level.groupby("Hour")["BillNo"].nunique()
res["weekday_bills"] = wk.dropna().to_dict()
res["no_trade_days"] = [k for k, v in wk.items() if pd.isna(v)]
res["busiest_weekday"] = wk.idxmax()
res["quietest_weekday"] = wk.dropna().idxmin()
res["peak_hour"] = int(hr.idxmax())
res["hour_bills"] = hr.to_dict()
res["share_bills_10_to_15"] = round(100 * hr.loc[10:15].sum() / hr.sum(), 1)

fig, axes = plt.subplots(1, 2, figsize=(15, 4.5))
wk.dropna().plot(kind="bar", ax=axes[0], color="#31a354"); axes[0].set_title("Bills per weekday"); axes[0].set_ylabel("Bills"); axes[0].set_xlabel("")
axes[0].tick_params(axis="x", rotation=0)
hr.plot(kind="bar", ax=axes[1], color="#756bb1"); axes[1].set_title("Bills per hour of day"); axes[1].set_ylabel("Bills"); axes[1].set_xlabel("Hour of day (24h)")
save_fig(TREND_FIG, "02_weekday_hour")

heat = bill_level.pivot_table(index="Weekday", columns="Hour", values="BillNo", aggfunc="nunique").reindex(order).dropna(how="all")
plt.figure(figsize=(13, 4.5))
sns.heatmap(heat, cmap="YlGnBu", annot=True, fmt=".0f", linewidths=.4, cbar_kws={"label": "Bills"})
plt.title("When customers shop: bills by weekday and hour")
plt.xlabel("Hour of day"); plt.ylabel("")
save_fig(TREND_FIG, "03_weekday_hour_heatmap")

# product trends: top 5 products by bills, bills per month
top5 = bills_per_item.head(5).index
pt = (d[d["Itemname"].isin(top5)].groupby(["Month", "Itemname"])["BillNo"].nunique().unstack().fillna(0))
fig, ax = plt.subplots(figsize=(13, 5))
for c in pt.columns:
    ax.plot(pt.index, pt[c], marker="o", label=c.title())
ax.set_title("Monthly bills for the 5 most common products")
ax.set_ylabel("Bills containing the product"); ax.set_xlabel("Month"); ax.tick_params(axis="x", rotation=60)
ax.legend(fontsize=8, loc="upper left")
save_fig(TREND_FIG, "04_top5_product_trend")

# seasonal: Christmas items rise
xmas = d[d["Itemname"].str.contains("CHRISTMAS|SNOWMAN|ADVENT|SANTA", regex=True)]
xm = xmas.groupby("Month")["BillNo"].nunique().reindex(monthly["Month"]).fillna(0)
all_m = monthly.set_index("Month")["bills"]
share = (100 * xm / all_m)
res["xmas_share_by_month"] = share.round(1).to_dict()
plt.figure(figsize=(11, 4.5))
plt.bar(share.index, share.values, color="#c0392b")
plt.title("Share of bills that include a Christmas-themed product")
plt.ylabel("Percent of the month's bills"); plt.xlabel("Month"); plt.xticks(rotation=60)
save_fig(TREND_FIG, "05_christmas_seasonality")

save_result("eda", res)
print("EDA done")

from pathlib import Path
from IPython.display import display, Image

charts_folder = Path(
    r"C:\Users\shath\OneDrive\Desktop\Purchase_Pattern_Analytics_Project_Final"
    r"\Purchase_Pattern_Analytics_Project\05_Visualizations"
)

for folder in ["eda", "trends"]:
    for chart in sorted((charts_folder / folder).glob("*.png")):
        print(chart.name)
        display(Image(filename=str(chart), width=900))
