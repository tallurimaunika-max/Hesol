"""
Step 6 (Case requirement #6): Headcount for Inbound / Inventory / Outbound / Returns + management, and office size.
"""
import pandas as pd

req4 = pd.read_csv("../data/req4_throughput.csv", index_col=0).squeeze("columns")
req3_locs = None
with open("../data/req3_selected.txt") as f:
    for line in f:
        k, v = line.strip().split(",")
        if k == "total_locations":
            req3_locs = float(v)

inbound_hc = int(req4["inbound_stations_y2"])      # 3 - staffed on the weekly shipment day
outbound_hc = int(req4["outbound_stations_y2"])    # 7 - staffed daily to cover peak-day volume

# Returns handling: tiny daily volume (17 pairs/day); folded into the inventory/support team rather
# than a dedicated headcount line (documented assumption - not enough volume to justify a dedicated role)
returns_labor_sec_per_day = 17 * (3+10+10+3 + 3+5)   # returns inbound(26s) + returns outbound(8s) per unit
print(f"Returns labor: {returns_labor_sec_per_day/3600:.2f} hrs/day (absorbed into inventory team)")

# Inventory control / replenishment / cycle-count team: rule of thumb 1 associate per ~2,500 locations
LOCATIONS_PER_INVENTORY_FTE = 2500
inventory_hc = max(2, int(round(req3_locs / LOCATIONS_PER_INVENTORY_FTE)))

operational_hc = inbound_hc + outbound_hc + inventory_hc

# Management: 1 supervisor per ~15 associates (span of control) + 1 warehouse manager + 1 EHS/admin coordinator
SPAN_OF_CONTROL = 15
supervisors = max(1, -(-operational_hc // SPAN_OF_CONTROL))  # ceil
management_hc = supervisors + 1 + 1   # + warehouse manager + admin/EHS coordinator

total_hc = operational_hc + management_hc

print("=== Requirement 6: Staffing ===")
print(f"Inbound crew (shipment-day): {inbound_hc}")
print(f"Outbound crew (daily, peak-day sized): {outbound_hc}")
print(f"Inventory / replenishment / cycle-count / returns support: {inventory_hc}")
print(f"Operational subtotal: {operational_hc}")
print(f"Supervisors: {supervisors}, + 1 Warehouse Manager + 1 Admin/EHS coordinator")
print(f"Management subtotal: {management_hc}")
print(f"TOTAL HEADCOUNT: {total_hc}")

# ---- Office size ----
SQFT_PER_ADMIN_DESK = 100     # desk + share of meeting/common space
SQFT_PER_STAFF_AMENITY = 15   # lockers/break-room allocation per total headcount
MEETING_ROOM_SQFT = 150

office_area = management_hc * SQFT_PER_ADMIN_DESK + total_hc * SQFT_PER_STAFF_AMENITY + MEETING_ROOM_SQFT
print(f"\nOffice/admin area: {office_area:,.0f} sqft")

pd.Series(dict(
    inbound_hc=inbound_hc, outbound_hc=outbound_hc, inventory_hc=inventory_hc,
    operational_hc=operational_hc, supervisors=supervisors, management_hc=management_hc,
    total_hc=total_hc, office_area_sqft=office_area,
)).to_csv("../data/req6_staffing.csv")
