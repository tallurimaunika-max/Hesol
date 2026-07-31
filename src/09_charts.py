import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

plt.rcParams.update({"font.size": 10, "figure.dpi": 140, "axes.grid": True, "grid.alpha": 0.3})
COLOR_MAIN = "#1f6f5c"
COLOR_ACC = "#c96f2c"
OUT = "../visuals"

# ---- 1. Daily demand trend ----
daily = pd.read_csv("../data/daily_total_demand.csv", index_col=0, parse_dates=True)
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(daily.index, daily["Qty"], color=COLOR_MAIN, linewidth=1.1)
ax.axhline(daily["Qty"].mean(), color=COLOR_ACC, linestyle="--", linewidth=1, label=f"Avg = {daily['Qty'].mean():.0f}/day")
ax.set_title("Daily Units Sold - Apr to Sep 2018 (6-month sales history)")
ax.set_ylabel("Units sold/day")
ax.legend()
fig.tight_layout()
fig.savefig(f"{OUT}/01_daily_demand_trend.png")
plt.close(fig)

# ---- 2. Pareto / fast-mover split ----
sku = pd.read_csv("../data/sku_master.csv")
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.plot(sku["RankPct"] * 100, sku["CumQtyPct"] * 100, color=COLOR_MAIN, linewidth=2)
ax.axvline(20, color=COLOR_ACC, linestyle="--", linewidth=1)
ax.axhline(sku.loc[sku["Rank"] <= sku["Rank"].max()*0.2, "TotalQty"].sum() / sku["TotalQty"].sum() * 100,
           color=COLOR_ACC, linestyle="--", linewidth=1)
pct_at_20 = sku.loc[sku["RankPct"] <= 0.2005, "CumQtyPct"].max() * 100
ax.annotate(f"Top 20% of SKUs\n= {pct_at_20:.0f}% of volume", xy=(20, pct_at_20), xytext=(35, pct_at_20 - 25),
            arrowprops=dict(arrowstyle="->", color="gray"))
ax.set_xlabel("% of SKUs (ranked by qty sold, high to low)")
ax.set_ylabel("Cumulative % of units sold")
ax.set_title("SKU Concentration - Fast-Movers vs Rest")
fig.tight_layout()
fig.savefig(f"{OUT}/02_pareto_abc.png")
plt.close(fig)

# ---- 3. Service level comparison (Req 1) ----
comp = pd.read_csv("../data/req1_service_level_comparison.csv", index_col=0)
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
axes[0].bar(comp.index, comp["total_pairs"], color=[COLOR_MAIN, COLOR_ACC])
axes[0].set_title("Max Stock (pairs)")
for i, v in enumerate(comp["total_pairs"]):
    axes[0].text(i, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
axes[1].bar(comp.index, comp["total_inv_value_inr"] / 1e6, color=[COLOR_MAIN, COLOR_ACC])
axes[1].set_title("Inventory Value (INR, millions)")
for i, v in enumerate(comp["total_inv_value_inr"] / 1e6):
    axes[1].text(i, v, f"{v:,.1f}M", ha="center", va="bottom", fontsize=9)
fig.suptitle("Service Fill Level: 95% vs 99.5%")
fig.tight_layout()
fig.savefig(f"{OUT}/03_service_level_comparison.png")
plt.close(fig)

# ---- 4. Growth projection (Req 2) ----
summ = pd.read_csv("../data/req2_summary.csv")
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
axes[0].bar(summ["Year"], summ["MaxStockPairs"], color=[COLOR_MAIN, COLOR_ACC])
axes[0].set_title("Max Stock (pairs) @ 95% fill")
for i, v in enumerate(summ["MaxStockPairs"]):
    axes[0].text(i, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
axes[1].bar(summ["Year"], summ["InventoryValueINR"] / 1e6, color=[COLOR_MAIN, COLOR_ACC])
axes[1].set_title("Inventory Value (INR millions) @ 95% fill")
for i, v in enumerate(summ["InventoryValueINR"] / 1e6):
    axes[1].text(i, v, f"{v:,.1f}M", ha="center", va="bottom", fontsize=9)
fig.suptitle("Current vs 2-Year Growth Projection")
fig.tight_layout()
fig.savefig(f"{OUT}/04_growth_projection.png")
plt.close(fig)

# ---- 5. Storage option comparison ----
opts = pd.read_csv("../data/req3_storage_options.csv")
fig, ax1 = plt.subplots(figsize=(8, 4.5))
labels = [o.split(".")[0] for o in opts["option"]]
ax1.bar(labels, opts["area_sqft"], color=COLOR_MAIN, alpha=0.85, label="Footprint (sqft)")
ax1.set_ylabel("Footprint required (sqft)", color=COLOR_MAIN)
for i, v in enumerate(opts["area_sqft"]):
    ax1.text(i, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9, color=COLOR_MAIN)
ax2 = ax1.twinx()
ax2.plot(labels, opts["capex_inr"] / 1e6, color=COLOR_ACC, marker="o", linewidth=2, label="CAPEX (INR M)")
ax2.set_ylabel("CAPEX (INR, millions)", color=COLOR_ACC)
for i, v in enumerate(opts["capex_inr"] / 1e6):
    ax2.text(i, v, f"{v:,.1f}M", ha="center", va="top", fontsize=9, color=COLOR_ACC)
ax1.set_title("Storage Method / MHE Options: Footprint vs Capital Cost")
fig.tight_layout()
fig.savefig(f"{OUT}/05_storage_options.png")
plt.close(fig)

print("Charts saved to", OUT)
