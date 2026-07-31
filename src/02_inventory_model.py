"""
Step 2 (Case requirement #1): Max stock per SKU + total inventory cost at 95% and 99.5% service fill.

Model: periodic-review, order-up-to-level system.
  - Review period R = 7 days (inbound shipment arrives once/week per case Key Info)
  - Lead time L = 18 days (upper end of the 15-18 day supply lead-time range; capacity/space design
    should use the conservative end since under-building physical space is far costlier to fix later
    than a purely operational reorder-point tweak)
  - Demand variability (CV = std/mean of daily demand) is taken from the case's stated assumption:
    20% for fast-movers (top 20% of SKUs by qty), 10% for the rest -- used instead of the noisy
    6-month empirical std because many SKUs have too few selling days for a stable estimate.

  Max Stock (S) = d_avg * (R + L)  +  z * CV * d_avg * sqrt(R + L)
                = d_avg * (R + L) * [1 + z*CV / sqrt(R+L) ... ] -- computed directly below, not simplified

  z(95%) = 1.645, z(99.5%) = 2.576
"""
import pandas as pd
import numpy as np

sku = pd.read_csv("../data/sku_master.csv")

R = 7
L = 18
Z = {"95%": 1.645, "99.5%": 2.576}
CV_BY_SEGMENT = {"Fast-Mover (Top 20%)": 0.20, "Rest": 0.10}

sku["CV_assumed"] = sku["Segment"].map(CV_BY_SEGMENT)

results = {}
for label, z in Z.items():
    mean_rl = sku["AvgDailyDemand"] * (R + L)
    sigma_daily = sku["CV_assumed"] * sku["AvgDailyDemand"]
    ss = z * sigma_daily * np.sqrt(R + L)
    max_stock = mean_rl + ss
    sku[f"SafetyStock_{label}"] = ss
    sku[f"MaxStock_{label}"] = max_stock
    sku[f"InvValue_{label}"] = max_stock * sku["MRP"]
    results[label] = {
        "total_pairs": max_stock.sum(),
        "total_safety_stock_pairs": ss.sum(),
        "total_inv_value_inr": (max_stock * sku["MRP"]).sum(),
    }

sku.to_csv("../data/sku_master_with_maxstock.csv", index=False)

summary = pd.DataFrame(results).T
summary["total_pairs"] = summary["total_pairs"].round(0)
summary["total_safety_stock_pairs"] = summary["total_safety_stock_pairs"].round(0)
summary["total_inv_value_inr"] = summary["total_inv_value_inr"].round(0)

# annualized holding cost assumption (documented): 20% of inventory value per annum
# (industry rule-of-thumb for footwear/apparel retail carrying cost: capital + obsolescence/fashion
# risk + insurance + shrinkage; footwear carries above-average obsolescence risk vs staple goods)
HOLDING_COST_RATE = 0.20
summary["annual_holding_cost_inr"] = summary["total_inv_value_inr"] * HOLDING_COST_RATE

print("=== Requirement 1: Max Stock & Inventory Cost @ 95% vs 99.5% service fill ===")
print(summary)
summary.to_csv("../data/req1_service_level_comparison.csv")

pct_increase_pairs = (summary.loc["99.5%","total_pairs"] / summary.loc["95%","total_pairs"] - 1) * 100
pct_increase_value = (summary.loc["99.5%","total_inv_value_inr"] / summary.loc["95%","total_inv_value_inr"] - 1) * 100
print(f"\nGoing from 95% -> 99.5% fill increases stock by {pct_increase_pairs:.1f}% "
      f"and inventory value by {pct_increase_value:.1f}%")

# by-segment breakdown at 95% (used going forward as the design service level per case req #2)
seg_95 = sku.groupby("Segment").agg(
    SKUs=("Part#", "count"),
    TotalMaxStock=("MaxStock_95%", "sum"),
    TotalInvValue=("InvValue_95%", "sum"),
).reset_index()
print("\n--- @95% fill, by segment ---")
print(seg_95)
seg_95.to_csv("../data/req1_segment_breakdown_95.csv", index=False)
