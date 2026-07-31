"""
Step 7 (Case requirement #8): Dock count and truck type strategy.

4 outbound cutoffs/day (10am, 12pm, 2pm, 4pm), load assumed even across cutoffs.
Customer distance mix: 40% <=15km, 40% 16-30km, 20% (rest) up to 50km.
Box: 0.30 x 0.15 x 0.20 m = 0.009 cbm, 0.15 kg (incl. box).
"""
import pandas as pd
import numpy as np

req2 = {}
with open("../data/req2_daily_volume.txt") as f:
    for line in f:
        k, v = line.strip().split(",")
        req2[k] = float(v)
peak_daily_y2 = req2["max_daily_wh_y2"]

CUTOFFS = 4
DIST_MIX = {"<=15km": 0.40, "16-30km": 0.40, "31-50km": 0.20}

BOX_VOL_M3 = 0.30 * 0.15 * 0.20
BOX_WEIGHT_KG = 0.15

boxes_per_cutoff = peak_daily_y2 / CUTOFFS

vehicle_spec = {
    "<=15km": dict(name="Electric 3-wheeler cargo loader", usable_cbm=1.5, usable_kg=400),
    "16-30km": dict(name="Mini-LCV (e.g. Tata Ace class)", usable_cbm=3.5, usable_kg=1000),
    "31-50km": dict(name="LCV pickup (e.g. Bolero Pickup class)", usable_cbm=5.5, usable_kg=1500),
}

rows = []
for zone, pct in DIST_MIX.items():
    boxes = boxes_per_cutoff * pct
    vol = boxes * BOX_VOL_M3
    wt = boxes * BOX_WEIGHT_KG
    spec = vehicle_spec[zone]
    veh_by_vol = np.ceil(vol / spec["usable_cbm"])
    veh_by_wt = np.ceil(wt / spec["usable_kg"])
    vehicles = int(max(veh_by_vol, veh_by_wt, 1))
    rows.append(dict(zone=zone, boxes_per_cutoff=boxes, volume_cbm=vol, weight_kg=wt,
                      vehicle_type=spec["name"], vehicles_needed=vehicles,
                      binding_constraint="volume" if veh_by_vol >= veh_by_wt else "weight"))

fleet_df = pd.DataFrame(rows)
print("=== Requirement 8: Per-cutoff load & fleet ===")
print(fleet_df.to_string(index=False))
fleet_df.to_csv("../data/req8_fleet_by_zone.csv", index=False)

concurrent_vehicles = int(fleet_df["vehicles_needed"].sum())
fleet_with_spare = concurrent_vehicles + 1  # 1 spare/backup vehicle for reliability
print(f"\nConcurrent vehicles needed per cutoff (peak day): {concurrent_vehicles}")
print(f"Recommended owned/leased fleet size (incl. 1 spare): {fleet_with_spare}")

# ---- Docks ----
outbound_docks = concurrent_vehicles  # one dock per simultaneously-loading vehicle at the busiest cutoff

# Inbound: weekly shipment volume/weight -> truck sizing
weekly_inbound_boxes = req2["avg_daily_wh_y2"] * 7
inbound_vol = weekly_inbound_boxes * BOX_VOL_M3
inbound_wt = weekly_inbound_boxes * BOX_WEIGHT_KG
INBOUND_TRUCK_CBM = 55   # 20ft container truck, usable
inbound_trucks = int(np.ceil(inbound_vol / INBOUND_TRUCK_CBM))
inbound_docks = max(2, inbound_trucks + 1)  # +1 for schedule flexibility/redundancy within the 6h window

print(f"\nWeekly inbound volume: {inbound_vol:.1f} cbm, weight: {inbound_wt:.0f} kg -> {inbound_trucks} x 20ft truck(s)/week")
print(f"Inbound docks: {inbound_docks}")
print(f"Outbound docks: {outbound_docks}")

total_docks = inbound_docks + outbound_docks
DOCK_APRON_SQFT = 300  # dock door + staging lane + truck maneuvering allowance, per dock
dock_area = total_docks * DOCK_APRON_SQFT
print(f"Total docks: {total_docks}  ->  Dock/staging area: {dock_area:,.0f} sqft")

pd.Series(dict(
    concurrent_vehicles=concurrent_vehicles, fleet_with_spare=fleet_with_spare,
    outbound_docks=outbound_docks, inbound_docks=inbound_docks, total_docks=total_docks,
    dock_area_sqft=dock_area, inbound_trucks_per_week=inbound_trucks,
)).to_csv("../data/req8_docks.csv")
