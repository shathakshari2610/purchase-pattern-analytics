"""
Purchase Pattern Analytics dashboard.
Run from this folder:   streamlit run app.py
Needs the outputs of the cleaning and Apriori scripts (02_Data_Cleaning and 04_Apriori_Algorithm).
"""
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "02_Data_Cleaning" / "cleaned_transactions.csv"
RULES = ROOT / "04_Apriori_Algorithm" / "association_rules_all.csv"
ITEMSETS = ROOT / "04_Apriori_Algorithm" / "frequent_itemsets.csv"

st.set_page_config(page_title="Purchase Pattern Analytics", layout="wide")


@st.cache_data
def load_data():
    cols = ["BillNo", "Itemname", "Present_Date", "Country", "Revenue", "Quantity_original"]
    return pd.read_csv(CLEAN, usecols=cols, parse_dates=["Present_Date"])


@st.cache_data
def load_rules():
    return pd.read_csv(RULES)


data = load_data()
rules = load_rules()

st.title("Purchase Pattern Analytics")
st.caption("Retail transactions, Dec 2010 to Dec 2011 (December 2011 is a partial month)")

# ---- sidebar filters
st.sidebar.header("Filters")
countries = sorted(data["Country"].unique())
chosen = st.sidebar.multiselect("Country", countries, default=["United Kingdom"])
d_min, d_max = data["Present_Date"].min().date(), data["Present_Date"].max().date()
date_range = st.sidebar.date_input("Date range", (d_min, d_max), min_value=d_min, max_value=d_max)

view = data[data["Country"].isin(chosen)] if chosen else data.iloc[0:0]
if len(date_range) == 2:
    view = view[(view["Present_Date"].dt.date >= date_range[0]) & (view["Present_Date"].dt.date <= date_range[1])]

tab1, tab2, tab3 = st.tabs(["Overview and trends", "Products", "Association rules"])

# ---- tab 1
with tab1:
    c1, c2, c3, c4 = st.columns(4)
    bills = view["BillNo"].nunique()
    c1.metric("Bills", f"{bills:,}")
    c2.metric("Revenue", f"{view['Revenue'].sum():,.0f}")
    c3.metric("Products sold", f"{view['Itemname'].nunique():,}")
    c4.metric("Avg items per bill", f"{(len(view) / bills if bills else 0):.1f}")

    monthly = view.assign(Month=view["Present_Date"].dt.to_period("M").astype(str)).groupby("Month").agg(
        Bills=("BillNo", "nunique"), Revenue=("Revenue", "sum"))
    left, right = st.columns(2)
    left.subheader("Bills per month")
    left.line_chart(monthly["Bills"])
    right.subheader("Revenue per month")
    right.line_chart(monthly["Revenue"])

    hour = view.drop_duplicates("BillNo").groupby(view["Present_Date"].dt.hour)["BillNo"].count()
    st.subheader("Bills by hour of day")
    st.bar_chart(hour)

# ---- tab 2
with tab2:
    metric = st.radio("Rank products by", ["Number of bills", "Units sold", "Revenue"], horizontal=True)
    n = st.slider("How many products", 5, 30, 10)
    if metric == "Number of bills":
        top = view.groupby("Itemname")["BillNo"].nunique().sort_values(ascending=False).head(n)
    elif metric == "Units sold":
        top = view.groupby("Itemname")["Quantity_original"].sum().sort_values(ascending=False).head(n)
    else:
        top = view.groupby("Itemname")["Revenue"].sum().sort_values(ascending=False).head(n)
    st.bar_chart(top)
    st.dataframe(top.rename(metric))

# ---- tab 3
with tab3:
    st.write("Rules were mined on United Kingdom bills with minimum support of 2%.")
    a, b, c = st.columns(3)
    min_conf = a.slider("Minimum confidence", 0.0, 1.0, 0.5, 0.05)
    min_lift = b.slider("Minimum lift", 1.0, 30.0, 3.0, 0.5)
    min_sup = c.slider("Minimum support", 0.02, 0.10, 0.02, 0.005)
    f = rules[(rules["confidence"] >= min_conf) & (rules["lift"] >= min_lift) & (rules["support"] >= min_sup)]
    st.write(f"{len(f)} rules match")
    search = st.text_input("Search for a product (for example TEACUP)")
    if search:
        s = search.upper()
        f = f[f["antecedents_str"].str.contains(s) | f["consequents_str"].str.contains(s)]
    st.dataframe(f[["antecedents_str", "consequents_str", "support", "confidence", "lift"]]
                 .rename(columns={"antecedents_str": "If the customer buys", "consequents_str": "They also buy"})
                 .round(3), use_container_width=True)
    st.scatter_chart(f, x="support", y="confidence", color="lift")
