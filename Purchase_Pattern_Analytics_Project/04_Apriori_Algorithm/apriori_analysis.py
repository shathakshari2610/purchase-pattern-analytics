# %% [markdown]
# # Week 3: Apriori algorithm, frequent itemsets and association rules
# I wrote the Apriori algorithm myself (level by level, with the Apriori pruning rule) so every step is visible.
# If `mlxtend` is installed, the result is cross-checked against its implementation.

# %%
import sys
from itertools import combinations
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])) if "__file__" in globals() else sys.path.insert(0, str(Path.cwd().parent))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from common import BASKET_CSV, FIG_DIR, ROOT, MIN_SUPPORT, MIN_CONFIDENCE, MIN_LIFT, save_result

sns.set_theme(style="whitegrid")
OUT = ROOT / "04_Apriori_Algorithm"
AFIG = FIG_DIR / "apriori"

def save_fig(name):
    plt.tight_layout()
    plt.savefig(AFIG / f"{name}.png", dpi=150, bbox_inches="tight")
    plt.close()

# %% [markdown]
# ## 1. Load the basket matrix (one row per UK bill, one True/False column per product)

# %%
basket = pd.read_csv(BASKET_CSV, index_col=0).astype(bool)
n_bills, n_items = basket.shape
print(f"{n_bills:,} bills x {n_items} products")

# %% [markdown]
# ## 2. Apriori from scratch
# Idea: if an itemset is frequent, all its subsets must be frequent too.
# So I only build bigger candidates from itemsets that were already frequent, and discard any candidate with an infrequent subset.

# %%
def apriori_scratch(onehot, min_support):
    X = onehot.values
    cols = list(onehot.columns)
    n = X.shape[0]
    support_1 = X.mean(axis=0)
    frequent = {(i,): s for i, s in enumerate(support_1) if s >= min_support}
    all_sets = dict(frequent)
    prev = sorted(frequent)
    k = 2
    while prev:
        prev_set = set(prev)
        items = sorted({i for t in prev for i in t})
        candidates = set()
        for a in prev:                                   # join step
            for i in items:
                if i > a[-1]:
                    c = a + (i,)
                    if all(sub in prev_set for sub in combinations(c, k - 1)):   # prune step
                        candidates.add(c)
        current = []
        for c in candidates:                              # count step
            s = X[:, list(c)].all(axis=1).mean()
            if s >= min_support:
                all_sets[c] = s
                current.append(c)
        print(f"size {k}: {len(candidates):>6} candidates -> {len(current):>4} frequent")
        prev = sorted(current)
        k += 1
    out = pd.DataFrame({"itemsets": [frozenset(cols[i] for i in c) for c in all_sets],
                        "support": list(all_sets.values())})
    out["size"] = out["itemsets"].apply(len)
    return out.sort_values(["size", "support"], ascending=[True, False]).reset_index(drop=True)

frequent_itemsets = apriori_scratch(basket, MIN_SUPPORT)
frequent_itemsets.head()

# %% [markdown]
# ## 3. Cross-check with mlxtend (only if it is installed)

# %%
crosscheck = "mlxtend not installed, cross-check skipped"
try:
    from mlxtend.frequent_patterns import apriori as mlx_apriori
    ref = mlx_apriori(basket, min_support=MIN_SUPPORT, use_colnames=True)
    a = {fs: round(s, 10) for fs, s in zip(frequent_itemsets["itemsets"], frequent_itemsets["support"])}
    b = {fs: round(s, 10) for fs, s in zip(ref["itemsets"], ref["support"])}
    crosscheck = f"mlxtend gives {len(b)} itemsets, mine gives {len(a)}; identical = {a == b}"
except ImportError:
    pass
print(crosscheck)

# %% [markdown]
# ## 4. Association rules
# For every frequent itemset with 2+ items, I try every way to split it into antecedent (A) -> consequent (B):
# - support = share of bills with A and B together
# - confidence = support(A and B) / support(A)
# - lift = confidence / support(B)

# %%
support = {fs: s for fs, s in zip(frequent_itemsets["itemsets"], frequent_itemsets["support"])}
rows = []
for fs, s in support.items():
    if len(fs) < 2:
        continue
    items = list(fs)
    for r in range(1, len(items)):
        for ante in combinations(items, r):
            ante = frozenset(ante)
            cons = fs - ante
            sa, sc = support[ante], support[cons]
            rows.append({"antecedents": ante, "consequents": cons, "antecedent_support": sa,
                         "consequent_support": sc, "support": s, "confidence": s / sa,
                         "lift": (s / sa) / sc, "leverage": s - sa * sc})
rules = pd.DataFrame(rows)
rules = rules[rules["lift"] > 1].sort_values("lift", ascending=False).reset_index(drop=True)
fmt = lambda s: ", ".join(sorted(s))
rules["antecedents_str"] = rules["antecedents"].apply(fmt)
rules["consequents_str"] = rules["consequents"].apply(fmt)

strong = rules[(rules["confidence"] >= MIN_CONFIDENCE) & (rules["lift"] >= MIN_LIFT)].copy()
print(f"rules with lift > 1: {len(rules)} | strong rules: {len(strong)}")

# %% [markdown]
# ## 5. Plain-English explanation of each strong rule

# %%
def explain(r):
    A, C = r["antecedents_str"].title(), r["consequents_str"].title()
    return (f"Of the bills that contain {A}, {r['confidence']:.0%} also contain {C}. "
            f"That is {r['lift']:.1f} times more often than normal ({r['consequent_support']:.1%} of all bills contain it). "
            f"The two appear together on {r['support']:.1%} of all UK bills.")
strong["plain_english"] = strong.apply(explain, axis=1)

cols = ["antecedents_str", "consequents_str", "antecedent_support", "consequent_support", "support", "confidence", "lift", "leverage"]
frequent_itemsets.assign(itemsets=frequent_itemsets["itemsets"].apply(fmt)).to_csv(OUT / "frequent_itemsets.csv", index=False)
rules[cols].round(4).to_csv(OUT / "association_rules_all.csv", index=False)
strong[cols + ["plain_english"]].round(4).to_csv(OUT / "strong_association_rules.csv", index=False)

# one row per unordered product group, for the report (the same pair shows up in both directions)
strong["group"] = strong.apply(lambda r: " | ".join(sorted(r["antecedents"] | r["consequents"])), axis=1)
distinct_groups = strong.sort_values("lift", ascending=False).drop_duplicates("group")
distinct_groups[["group", "support", "confidence", "lift", "plain_english"]].round(4).to_csv(OUT / "top_distinct_rules.csv", index=False)

# %% [markdown]
# ## 6. Sensitivity: how the thresholds change the result

# %%
sens = []
for ms in [0.05, 0.04, 0.03, 0.02]:
    keep = basket.columns[basket.mean() >= ms]
    fi = apriori_scratch(basket[keep], ms) if len(keep) else frequent_itemsets.iloc[0:0]
    multi = fi[fi["size"] >= 2]
    sens.append({"min_support": ms, "items_above_support": len(keep), "frequent_itemsets": len(fi),
                 "itemsets_with_2_plus_items": len(multi)})
sens = pd.DataFrame(sens)
sens.to_csv(OUT / "sensitivity_min_support.csv", index=False)
sens

# %% [markdown]
# ## 7. Visualise the Apriori results

# %%
# 7.1 frequent itemsets by size and top single products
sizes = frequent_itemsets["size"].value_counts().sort_index()
fig, axes = plt.subplots(1, 2, figsize=(15, 5))
axes[0].bar(sizes.index.astype(str), sizes.values, color="#3182bd")
for i, v in enumerate(sizes.values):
    axes[0].text(i, v, str(v), ha="center", va="bottom")
axes[0].set_title("Frequent itemsets found (support >= 2%)"); axes[0].set_xlabel("Number of products in the itemset"); axes[0].set_ylabel("Number of itemsets")
top_items = frequent_itemsets[frequent_itemsets["size"] == 1].assign(item=lambda x: x["itemsets"].apply(fmt)).head(10)
axes[1].barh(top_items["item"][::-1], top_items["support"][::-1] * 100, color="#e6550d")
axes[1].set_title("Top 10 single products by support"); axes[1].set_xlabel("% of UK bills containing the product")
save_fig("01_frequent_itemsets")

# 7.2 support vs confidence, coloured by lift
plt.figure(figsize=(8.5, 6))
sc = plt.scatter(rules["support"] * 100, rules["confidence"], c=rules["lift"], cmap="viridis", s=40, alpha=.8)
plt.colorbar(sc, label="Lift")
plt.axhline(MIN_CONFIDENCE, color="red", ls="--", lw=1)
plt.text(rules["support"].max() * 100, MIN_CONFIDENCE + .01, "confidence = 0.5", ha="right", color="red", fontsize=9)
plt.title("Association rules: support vs confidence (colour = lift)")
plt.xlabel("Support (% of bills)"); plt.ylabel("Confidence")
save_fig("02_rules_scatter")

# 7.3 top distinct pair groups by lift
pairs = rules[(rules["antecedents"].apply(len) == 1) & (rules["consequents"].apply(len) == 1)].copy()
pairs["pair"] = pairs.apply(lambda r: " + ".join(sorted([r["antecedents_str"], r["consequents_str"]])), axis=1)
top_pairs = pairs.sort_values("lift", ascending=False).drop_duplicates("pair").head(10)
plt.figure(figsize=(12, 6))
sns.barplot(data=top_pairs, y="pair", x="lift", color="#3182bd")
plt.title("Top 10 product pairs by lift"); plt.xlabel("Lift (times more likely than chance)"); plt.ylabel("")
plt.yticks(fontsize=8)
save_fig("03_top_pairs_lift")

# 7.4 lift heatmap for the 15 most popular products (computed directly from baskets, so every pair is shown)
top15 = basket.mean().sort_values(ascending=False).head(15).index
Xt = basket[top15].values.astype(float)
co = Xt.T @ Xt / n_bills
p = Xt.mean(axis=0)
lift_arr = co / np.outer(p, p)
np.fill_diagonal(lift_arr, np.nan)
lift_m = pd.DataFrame(lift_arr, index=top15, columns=top15)
short = [c.title()[:24] for c in top15]
plt.figure(figsize=(12, 9))
sns.heatmap(lift_m.values, xticklabels=short, yticklabels=short, cmap="RdYlGn", center=1, annot=True, fmt=".1f", linewidths=.4, cbar_kws={"label": "Lift (1 = no relationship)"})
plt.title("Lift between the 15 most popular products")
save_fig("04_lift_heatmap_top15")

# 7.5 co-occurrence counts
cnt_arr = Xt.T @ Xt
np.fill_diagonal(cnt_arr, 0)
cnt = pd.DataFrame(cnt_arr, index=short, columns=short)
plt.figure(figsize=(12, 9))
sns.heatmap(cnt, cmap="Blues", annot=True, fmt=".0f", linewidths=.4, cbar_kws={"label": "Bills containing both"})
plt.title("How many bills contain both products (15 most popular products)")
save_fig("05_cooccurrence_top15")

# 7.6 network of strong rules
G = nx.Graph()
for _, r in distinct_groups.head(40).iterrows():
    its = r["group"].split(" | ")
    if len(its) == 2:
        G.add_edge(its[0].title()[:26], its[1].title()[:26], lift=r["lift"])
if G.number_of_edges():
    plt.figure(figsize=(15, 11))
    pos = nx.spring_layout(G, k=1.1, seed=7)
    widths = [G[u][v]["lift"] / 5 for u, v in G.edges]
    nx.draw_networkx_edges(G, pos, width=widths, alpha=.5, edge_color="#636363")
    nx.draw_networkx_nodes(G, pos, node_size=500, node_color="#3182bd")
    nx.draw_networkx_labels(G, pos, font_size=7)
    plt.title("Network of strongly linked products (line thickness = lift)")
    plt.axis("off")
    save_fig("06_rules_network")

# 7.7 top rules table as chart-friendly bar: confidence of the top 10 distinct rules
t10 = strong.sort_values("lift", ascending=False).drop_duplicates("group").head(10).copy()
t10["label"] = t10["antecedents_str"].str.title().str[:30] + "  ->  " + t10["consequents_str"].str.title().str[:30]
plt.figure(figsize=(13, 6))
sns.barplot(data=t10, y="label", x="confidence", color="#31a354")
plt.title("Confidence of the 10 strongest rules"); plt.xlabel("Confidence"); plt.ylabel(""); plt.xlim(0, 1)
plt.yticks(fontsize=8)
save_fig("07_top_rules_confidence")

# %% [markdown]
# ## 8. Save numbers for the reports

# %%
def fam(s):
    return s.split()[0] + " " + s.split()[1] if len(s.split()) > 1 else s
res = {
    "baskets": int(n_bills), "items_in_matrix": int(n_items),
    "min_support": MIN_SUPPORT, "min_confidence": MIN_CONFIDENCE, "min_lift": MIN_LIFT,
    "itemsets_by_size": {int(k): int(v) for k, v in sizes.items()},
    "total_itemsets": int(len(frequent_itemsets)),
    "rules_lift_gt_1": int(len(rules)), "strong_rules": int(len(strong)),
    "distinct_strong_groups": int(len(distinct_groups)),
    "lift_median_strong": round(float(strong["lift"].median()), 1),
    "lift_max_strong": round(float(strong["lift"].max()), 1),
    "conf_max_strong": round(float(strong["confidence"].max()), 3),
    "conf_median_strong": round(float(strong["confidence"].median()), 3),
    "crosscheck": crosscheck,
    "sensitivity": sens.to_dict("records"),
    "top_rules": t10[["antecedents_str", "consequents_str", "support", "confidence", "lift"]].round(4).to_dict("records"),
    "top_rules_plain": strong.sort_values("lift", ascending=False).drop_duplicates("group").head(10)["plain_english"].tolist(),
}
save_result("apriori", res)
print({k: v for k, v in res.items() if k not in ("top_rules", "top_rules_plain", "sensitivity")})
