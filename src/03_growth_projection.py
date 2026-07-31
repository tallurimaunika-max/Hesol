"""
Step 3 (Case requirement #2): 2-year-out Max Stock & Inventory Cost at 95% service fill.
Growth: Fast-movers (top 20% by qty) +25% YoY compounded; Rest +5% YoY compounded. Service fill fixed at 95%.
"""
import pandas as pd
import numpy as np

sku = pd.read_csv("../data/sku_master_with_maxstock.csv")

R, L, Z95 = 7, 18, 1.645
GROWTH = {"Fast-Mover (Top 20%)": 1.25, "Rest": 1.05}
CV_BY_SEGMENT = {"Fast-Mover (Top 20%)": 0.20, "Rest": 0.10}

sku["GrowthFactor2Y"] = sku["Segment"].map(GROWTH) ** 2   # compounded 2 years
sku["AvgDailyDemand_Y2"] = sku["AvgDailyDemand"] * sku["GrowthFactor2Y"]

sigma_daily_y2 = sku["Segment"].map(CV_BY_SEGMENT) * sku["AvgDailyDemand_Y2"]
sku["SafetyStock_Y2_95%"] = Z95 * sigma_daily_y2 * np.sqrt(R + L)
sku["MaxStock_Y2_95%"] = sku["AvgDailyDemand_Y2"] * (R + L) + sku["SafetyStock_Y2_95%"]
sku["InvValue_Y2_95%"] = sku["MaxStock_Y2_95%"] * sku["MRP"]

sku.to_csv("../data/sku_master_with_y2.csv", index=False)

total_now = sku["MaxStock_95%"].sum()
total_y2 = sku["MaxStock_Y2_95%"].sum()
val_now = sku["InvValue_95%"].sum()
val_y2 = sku["InvValue_Y2_95%"].sum()

print("=== Requirement 2: Year-0 vs Year-2 (95% fill) ===")
print(f"Max stock (pairs):  Y0 = {total_now:,.0f}   ->   Y2 = {total_y2:,.0f}   ({(total_y2/total_now-1)*100:.1f}% growth)")
print(f"Inventory value:    Y0 = INR {val_now:,.0f}   ->   Y2 = INR {val_y2:,.0f}   ({(val_y2/val_now-1)*100:.1f}% growth)")

seg = sku.groupby("Segment").agg(
    SKUs=("Part#", "count"),
    MaxStock_Y0=("MaxStock_95%", "sum"),
    MaxStock_Y2=("MaxStock_Y2_95%", "sum"),
    InvValue_Y0=("InvValue_95%", "sum"),
    InvValue_Y2=("InvValue_Y2_95%", "sum"),
).reset_index()
print("\n--- by segment ---")
print(seg)
seg.to_csv("../data/req2_growth_by_segment.csv", index=False)

summary = pd.DataFrame({
    "Year": ["Y0 (current)", "Y2 (projected)"],
    "MaxStockPairs": [total_now, total_y2],
    "InventoryValueINR": [val_now, val_y2],
})
summary.to_csv("../data/req2_summary.csv", index=False)

# Also carry forward avg daily units/day (whole wh) at Y2 for later throughput calcs
avg_daily_wh_y0 = sku["AvgDailyDemand"].sum()
avg_daily_wh_y2 = sku["AvgDailyDemand_Y2"].sum()
print(f"\nWhole-warehouse avg units/day: Y0={avg_daily_wh_y0:.0f}  Y2={avg_daily_wh_y2:.0f}")
max_daily_wh_y0 = 1546  # observed peak day from EDA
peak_ratio = max_daily_wh_y0 / avg_daily_wh_y0 if avg_daily_wh_y0 else np.nan
max_daily_wh_y2 = avg_daily_wh_y2 * peak_ratio
print(f"Peak/avg ratio observed Y0 = {peak_ratio:.2f}x -> projected Y2 peak day units/day = {max_daily_wh_y2:.0f}")

with open("../data/req2_daily_volume.txt", "w") as f:
    f.write(f"avg_daily_wh_y0,{avg_daily_wh_y0}\n")
    f.write(f"avg_daily_wh_y2,{avg_daily_wh_y2}\n")
    f.write(f"peak_ratio,{peak_ratio}\n")
    f.write(f"max_daily_wh_y0,{max_daily_wh_y0}\n")
    f.write(f"max_daily_wh_y2,{max_daily_wh_y2}\n")
