"""
Step 5 (Case requirement #4): Max lines/day (Inbound + Outbound) and processing area, current & Y2.
Step 6 (Case requirement #5): Returns storage space.

Key structural read on the case:
  - Inbound shipment arrives ONCE A WEEK. That means a full week's worth of replenishment boxes must be
    unloaded / QC'd (20% sample) / put away inside a single 6-hour inbound window on the shipment day.
    Weekly inbound qty is approximated at "average weekly consumption" (steady-state replenishment).
  - Outbound happens every day, at the day's actual order-line volume. Each order line in the raw data is
    (date, SKU, qty) and 99%+ of lines are qty=1 pair, so 1 line ~= 1 box for cycle-time purposes.
  - For CAPACITY design we take the conservative (worst-case) view that the weekly inbound delivery day
    could coincide with a peak outbound sales day -> Max Lines/day = weekly inbound boxes + peak daily
    outbound lines. This is a documented, deliberately conservative design assumption.
"""
import pandas as pd
import numpy as np

sku = pd.read_csv("../data/sku_master_with_y2.csv")
daily_total = pd.read_csv("../data/daily_total_demand.csv", index_col=0, parse_dates=True)

# ---- current (Y0) ----
avg_daily_y0 = daily_total["Qty"].mean()
peak_daily_y0 = daily_total["Qty"].max()
weekly_inbound_y0 = avg_daily_y0 * 7

# ---- Y2 (from step 3 outputs) ----
y2 = {}
with open("../data/req2_daily_volume.txt") as f:
    for line in f:
        k, v = line.strip().split(",")
        y2[k] = float(v)
avg_daily_y2 = y2["avg_daily_wh_y2"]
peak_daily_y2 = y2["max_daily_wh_y2"]
weekly_inbound_y2 = avg_daily_y2 * 7

print("=== Requirement 4: Lines/day & processing area ===")
print(f"Y0: avg/day={avg_daily_y0:.0f}  peak/day={peak_daily_y0:.0f}  weekly inbound (1 shipment)={weekly_inbound_y0:.0f}")
print(f"Y2: avg/day={avg_daily_y2:.0f}  peak/day={peak_daily_y2:.0f}  weekly inbound (1 shipment)={weekly_inbound_y2:.0f}")

max_lines_y0 = weekly_inbound_y0 + peak_daily_y0
max_lines_y2 = weekly_inbound_y2 + peak_daily_y2
print(f"\nMax Lines/day (Inbound+Outbound), Y0 = {max_lines_y0:,.0f}")
print(f"Max Lines/day (Inbound+Outbound), Y2 = {max_lines_y2:,.0f}")

# ---- cycle times from case Key Information (per box) ----
UNLOAD, QC, PUTAWAY = 3, 15, 3          # seconds; QC only for 20% of boxes
QC_SAMPLE = 0.20
avg_inbound_cycle = UNLOAD + QC_SAMPLE * QC + PUTAWAY     # = 9s/box average

PICK, PACK, SHIP = 10, 20, 10           # seconds/line, outbound
outbound_cycle = PICK + PACK + SHIP     # = 40s/line

INBOUND_WINDOW_HR, OUTBOUND_WINDOW_HR = 6, 4
inbound_window_sec = INBOUND_WINDOW_HR * 3600
outbound_window_sec = OUTBOUND_WINDOW_HR * 3600

# workstations needed (Y2, worst-case day)
inbound_labor_sec_y2 = weekly_inbound_y2 * avg_inbound_cycle
outbound_labor_sec_y2 = peak_daily_y2 * outbound_cycle

inbound_stations_y2 = int(np.ceil(inbound_labor_sec_y2 / inbound_window_sec))
outbound_stations_y2 = int(np.ceil(outbound_labor_sec_y2 / outbound_window_sec))

print(f"\nAvg inbound cycle time/box = {avg_inbound_cycle}s -> total inbound labor-time (Y2, shipment day) = {inbound_labor_sec_y2/3600:.1f} labor-hours")
print(f"Outbound cycle time/line = {outbound_cycle}s -> total outbound labor-time (Y2, peak day) = {outbound_labor_sec_y2/3600:.1f} labor-hours")
print(f"Inbound workstations needed (6h window): {inbound_stations_y2}")
print(f"Outbound workstations needed (4h window): {outbound_stations_y2}")

# ---- processing area assumptions (documented) ----
AREA_PER_INBOUND_STATION_SQFT = 45   # unload/QC/putaway staging bench + immediate aisle
AREA_PER_OUTBOUND_STATION_SQFT = 55  # pick-to-cart + pack bench + ship staging
STAGING_BUFFER_PCT = 0.25            # extra floor for received-not-yet-putaway / packed-not-yet-shipped buffer

inbound_area = inbound_stations_y2 * AREA_PER_INBOUND_STATION_SQFT
outbound_area = outbound_stations_y2 * AREA_PER_OUTBOUND_STATION_SQFT
processing_area_core = inbound_area + outbound_area
processing_area_total = processing_area_core * (1 + STAGING_BUFFER_PCT)

print(f"\nInbound processing area: {inbound_area:,.0f} sqft")
print(f"Outbound processing area: {outbound_area:,.0f} sqft")
print(f"+ {STAGING_BUFFER_PCT*100:.0f}% staging buffer -> Total processing area: {processing_area_total:,.0f} sqft")

req4 = dict(
    max_lines_y0=max_lines_y0, max_lines_y2=max_lines_y2,
    inbound_stations_y2=inbound_stations_y2, outbound_stations_y2=outbound_stations_y2,
    inbound_area_sqft=inbound_area, outbound_area_sqft=outbound_area,
    processing_area_total_sqft=processing_area_total,
    avg_inbound_cycle_s=avg_inbound_cycle, outbound_cycle_s=outbound_cycle,
    inbound_labor_hours=inbound_labor_sec_y2/3600, outbound_labor_hours=outbound_labor_sec_y2/3600,
)
pd.Series(req4).to_csv("../data/req4_throughput.csv")

# =========================================================
# Requirement 5: Returns space
# =========================================================
RETURN_RATE = 0.02
HOLD_DAYS = 15

daily_returns_y2 = avg_daily_y2 * RETURN_RATE
returns_onhand_y2 = daily_returns_y2 * HOLD_DAYS   # steady-state pipeline: 15 days worth always on hand

BOX_FOOTPRINT_SQM = 0.30 * 0.15
SQM_TO_SQFT = 10.7639
STACK = 5
UTIL_RETURNS = 0.42  # returns are batch/date-lot staged (not per-SKU addressed), simple floor stacking, 1 tier

returns_locations = int(np.ceil(returns_onhand_y2 / STACK))
returns_footprint_sqm = returns_locations * BOX_FOOTPRINT_SQM
returns_area_sqft = (returns_footprint_sqm / UTIL_RETURNS) * SQM_TO_SQFT

print("\n=== Requirement 5: Returns space ===")
print(f"Daily returns volume (Y2, 2% of avg daily sales): {daily_returns_y2:.0f} pairs/day")
print(f"Steady-state returns on hand (15-day hold): {returns_onhand_y2:.0f} pairs")
print(f"Returns storage area: {returns_area_sqft:,.0f} sqft")

pd.Series(dict(
    daily_returns_y2=daily_returns_y2, returns_onhand_y2=returns_onhand_y2, returns_area_sqft=returns_area_sqft
)).to_csv("../data/req5_returns.csv")
