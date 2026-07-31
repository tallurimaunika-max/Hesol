"""
Step 8 (Case requirement #7): Total warehouse size rollup + building dimensions (L:W = 4:1).
Step 9 (Case requirement #10): CAPEX & OPEX for facility start-up.
"""
import pandas as pd
import numpy as np

storage_area = None
with open("../data/req3_selected.txt") as f:
    for line in f:
        k, v = line.strip().split(",")
        if k == "storage_area_sqft": storage_area = float(v)
        if k == "mezzanine_capex": mezz_capex = float(v)
        if k == "total_locations": total_locations = float(v)

req4 = pd.read_csv("../data/req4_throughput.csv", index_col=0).squeeze("columns")
req5 = pd.read_csv("../data/req5_returns.csv", index_col=0).squeeze("columns")
req6 = pd.read_csv("../data/req6_staffing.csv", index_col=0).squeeze("columns")
req8 = pd.read_csv("../data/req8_docks.csv", index_col=0).squeeze("columns")

processing_area = req4["processing_area_total_sqft"]
returns_area = req5["returns_area_sqft"]
office_area = req6["office_area_sqft"]
dock_area = req8["dock_area_sqft"]

subtotal = storage_area + processing_area + returns_area + office_area + dock_area
CIRCULATION_PCT = 0.20   # main aisles / cross-aisles connecting zones, fire lanes, column allowances
circulation_area = subtotal * CIRCULATION_PCT
total_area = subtotal + circulation_area

print("=== Requirement 7: Total warehouse size ===")
areas = pd.Series(dict(
    Storage=storage_area, Processing_InboundOutbound=processing_area, Returns=returns_area,
    Office=office_area, Docks_Staging=dock_area, Circulation_20pct=circulation_area,
))
print(areas.round(0))
print(f"TOTAL WAREHOUSE AREA: {total_area:,.0f} sqft")

W = np.sqrt(total_area / 4)
L = 4 * W
print(f"Building dimensions (L:W=4:1): {L:.0f} ft x {W:.0f} ft  (check area = {L*W:,.0f} sqft)")

areas.to_csv("../data/req7_area_breakdown.csv")
pd.Series(dict(total_area_sqft=total_area, length_ft=L, width_ft=W)).to_csv("../data/req7_building_dims.csv")

# =========================================================
# Requirement 10: CAPEX & OPEX
# =========================================================
SHELL_MEP_COST_PER_SQFT = 2200     # civil shell + MEP + fire suppression, INR/sqft (footprint, incl. mezzanine deck load design)
OFFICE_FITOUT_PER_SQFT = 1200

shell_capex = total_area * SHELL_MEP_COST_PER_SQFT
office_fitout = office_area * OFFICE_FITOUT_PER_SQFT
racking_mezz_capex = mezz_capex   # from step 4 (racking + mezzanine deck + trolleys)

dock_equip = req8["total_docks"] * 250000     # dock leveler + dock door + dock seal
misc_mhe = 300000                              # pallet truck, wrap machine, scale, etc.
wms_it = 1500000                               # WMS software + barcode scanners + printers + network

vehicle_costs = {"Electric 3-wheeler cargo loader": 350000, "Mini-LCV (e.g. Tata Ace class)": 750000,
                  "LCV pickup (e.g. Bolero Pickup class)": 950000}
fleet_df = pd.read_csv("../data/req8_fleet_by_zone.csv")
fleet_capex = sum(row.vehicles_needed * vehicle_costs[row.vehicle_type] for row in fleet_df.itertuples())
fleet_capex += 700000  # 1 spare vehicle, avg cost

capex_items = pd.Series({
    "Civil shell + MEP + fire (incl. mezzanine deck loading)": shell_capex,
    "Racking / bin shelving + mezzanine deck + hand trolleys": racking_mezz_capex,
    "Office fit-out": office_fitout,
    "Dock equipment (levelers/doors/seals)": dock_equip,
    "Misc. MHE (pallet truck, wrap machine, scale)": misc_mhe,
    "WMS software + barcode/scanning hardware": wms_it,
    "Delivery fleet (5 vehicles incl. 1 spare)": fleet_capex,
})
total_capex = capex_items.sum()
print("\n=== Requirement 10: CAPEX (facility start-up) ===")
print(capex_items.round(0))
print(f"TOTAL CAPEX: INR {total_capex:,.0f}")
capex_items.to_csv("../data/req10_capex.csv")

# ---- OPEX (annual, facility operating - excludes inventory carrying cost, covered separately in Req 1/2) ----
associate_monthly = 21000
supervisor_monthly = 42000
manager_monthly = 75000
admin_monthly = 38000

inbound_hc, outbound_hc, inventory_hc = req6["inbound_hc"], req6["outbound_hc"], req6["inventory_hc"]
supervisors, mgmt_hc = req6["supervisors"], req6["management_hc"]
associates = inbound_hc + outbound_hc + inventory_hc
staff_cost_annual = (
    associates * associate_monthly * 12
    + supervisors * supervisor_monthly * 12
    + 1 * manager_monthly * 12
    + 1 * admin_monthly * 12
)

UTILITIES_PER_SQFT_YR = 60          # power, lighting, MHE charging
MAINTENANCE_PCT_OF_CAPEX = 0.04     # racking/MHE/fleet upkeep
INSURANCE_PCT_OF_CAPEX = 0.015

utilities_annual = total_area * UTILITIES_PER_SQFT_YR
maintenance_annual = (racking_mezz_capex + dock_equip + misc_mhe + fleet_capex) * MAINTENANCE_PCT_OF_CAPEX
insurance_annual = total_capex * INSURANCE_PCT_OF_CAPEX

opex_items = pd.Series({
    "Staff cost (salaries, all roles)": staff_cost_annual,
    "Utilities (power, MHE charging)": utilities_annual,
    "Maintenance (racking/MHE/fleet)": maintenance_annual,
    "Insurance": insurance_annual,
})
total_opex = opex_items.sum()
print("\n=== Requirement 10: OPEX (annual, facility) ===")
print(opex_items.round(0))
print(f"TOTAL ANNUAL OPEX: INR {total_opex:,.0f}")
print("(Note: excludes inventory carrying cost, already quantified separately under Req 1/2)")
opex_items.to_csv("../data/req10_opex.csv")
