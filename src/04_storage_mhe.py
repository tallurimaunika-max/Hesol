"""
Step 4 (Case requirement #3): Storage area (sq ft) at Y2, 95% fill, and MHE/storage-method selection.

Box footprint: 30cm x 15cm = 0.045 sqm (stored L&W-down, height 20cm). Max stack = 5 high -> 1.0m stack.
Rule: 1 SKU per location; a location = one footprint spot at one shelf tier, capacity 5 boxes (vertical stack).
So locations needed for SKU i = ceil(MaxStock_i / 5).  A location does NOT grow taller than 5 boxes --
extra tiers of shelving are additional, separate locations (can hold a different SKU), which is how vertical
cube beyond 1.0m gets used on a warehouse with 16 ft (4.88 m) clear height.

Three storage/MHE options evaluated (space vs efficiency vs capital):
  A. Ground-level static bin shelving, single tier band (~1.0-1.2m used of 4.88m clear height)
  B. Two-level mezzanine, static bin shelving, 2 tiers per floor (4 tiers total, ~4.4-4.6m used)  <- selected
  C. High-bay narrow-aisle racking, order-picker trucks, 4 tiers in a single tall bay
"""
import pandas as pd
import numpy as np

sku = pd.read_csv("../data/sku_master_with_y2.csv")

BOX_FOOTPRINT_SQM = 0.30 * 0.15          # 0.045 sqm
SQM_TO_SQFT = 10.7639

sku["Locations_Y2"] = np.ceil(sku["MaxStock_Y2_95%"] / 5).astype(int)
total_locations = int(sku["Locations_Y2"].sum())
net_footprint_sqm = total_locations * BOX_FOOTPRINT_SQM

print(f"Total SKUs: {len(sku)}")
print(f"Total storage locations needed (Y2, 95% fill): {total_locations:,}")
print(f"Net footprint (bins only, no aisles): {net_footprint_sqm:,.1f} sqm = {net_footprint_sqm*SQM_TO_SQFT:,.0f} sqft")

options = []

# --- Option A: single-tier ground shelving ---
tiers_A = 1
util_A = 0.42   # net-to-gross ratio incl. picking aisles/cross-aisles for single-deep pedestrian bin shelving
area_A_sqm = (net_footprint_sqm / tiers_A) / util_A
options.append(dict(
    option="A. Ground-level static shelving (1 tier)",
    tiers=tiers_A, utilization=util_A,
    area_sqft=area_A_sqm * SQM_TO_SQFT,
))

# --- Option B: 2-level mezzanine, 2 tiers/floor = 4 tiers total (RECOMMENDED) ---
tiers_B = 4
util_B = 0.42
area_B_sqm = (net_footprint_sqm / tiers_B) / util_B
options.append(dict(
    option="B. 2-level mezzanine, static shelving (4 tiers)",
    tiers=tiers_B, utilization=util_B,
    area_sqft=area_B_sqm * SQM_TO_SQFT,
))

# --- Option C: high-bay narrow-aisle racking + order-picker trucks (4 tiers, single tall bay) ---
tiers_C = 4
util_C = 0.50   # narrower aisles raise density, but need clear truck turning/lift zones at end-of-aisle
area_C_sqm = (net_footprint_sqm / tiers_C) / util_C
options.append(dict(
    option="C. High-bay narrow-aisle racking + order pickers (4 tiers)",
    tiers=tiers_C, utilization=util_C,
    area_sqft=area_C_sqm * SQM_TO_SQFT,
))

opt_df = pd.DataFrame(options)
print("\n--- Storage option comparison (area only) ---")
print(opt_df)

# ---- illustrative capital cost per option (documented assumptions, INR) ----
# Bin shelving unit: assume one bay = 1m (W) x 0.5m (D), 2 tiers per bay-face -> holds ~ (1/0.30)~3 locations wide x 2 tiers = 6 locations/bay-face at ~INR 3,500/bay-face equivalent cost, simplified to per-location racking cost:
COST_PER_LOCATION_STATIC = 550      # INR per bin location, boltless shelving, incl. install
COST_PER_LOCATION_HIGHBAY = 1450    # INR per location, selective pallet-light/high-bay racking, incl install
MEZZANINE_COST_PER_SQFT = 950        # INR/sqft of mezzanine deck (steel deck, columns, stairs, handrails)
HIGHBAY_MHE_UNITS = 6                # order-picker trucks needed (Option C) - sized later against throughput
ORDER_PICKER_TRUCK_COST = 950000     # INR per unit (electric order picker / turret truck)
HAND_TROLLEY_COST = 4500             # per unit, Options A/B pickers use pick-carts
N_HAND_TROLLEYS = 60

capex = {}
capex["A. Ground-level static shelving (1 tier)"] = total_locations * COST_PER_LOCATION_STATIC + N_HAND_TROLLEYS*HAND_TROLLEY_COST
capex["B. 2-level mezzanine, static shelving (4 tiers)"] = (
    total_locations * COST_PER_LOCATION_STATIC
    + area_B_sqm * SQM_TO_SQFT * MEZZANINE_COST_PER_SQFT   # one mezzanine deck level (floor 1) needed, floor 0 is the slab
    + N_HAND_TROLLEYS*HAND_TROLLEY_COST
)
capex["C. High-bay narrow-aisle racking + order pickers (4 tiers)"] = (
    total_locations * COST_PER_LOCATION_HIGHBAY
    + HIGHBAY_MHE_UNITS * ORDER_PICKER_TRUCK_COST
)

for k, v in capex.items():
    print(f"{k}: INR {v:,.0f}")

opt_df["capex_inr"] = opt_df["option"].map(capex)
opt_df.to_csv("../data/req3_storage_options.csv", index=False)

print("\nSelected option: B (2-level mezzanine, static shelving)")
print(f"Storage area required: {area_B_sqm*SQM_TO_SQFT:,.0f} sqft (building footprint; mezzanine adds a 2nd usable floor above it)")

with open("../data/req3_selected.txt", "w") as f:
    f.write(f"total_locations,{total_locations}\n")
    f.write(f"storage_area_sqft,{area_B_sqm*SQM_TO_SQFT}\n")
    f.write(f"tiers,{tiers_B}\n")
    f.write(f"mezzanine_capex,{capex['B. 2-level mezzanine, static shelving (4 tiers)']}\n")
