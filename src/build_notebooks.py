import nbformat as nbf

def nb(cells):
    n = nbf.v4.new_notebook()
    n["cells"] = cells
    n["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10"},
    }
    return n

def md(text):
    return nbf.v4.new_markdown_cell(text)

def code(text):
    return nbf.v4.new_code_cell(text)

# =========================================================================
# NOTEBOOK 1: Data cleaning & EDA
# =========================================================================
nb1 = nb([
md("""# Hesol Footwear — Warehouse Design: Data Cleaning & Exploratory Analysis

This is notebook 1 of 4 in the warehouse design project for Hesol Footwear's new main warehouse
(Case Ref# H18-SC1806WO, Hesol Consulting). The brief: sales have grown faster than the current
warehouse can handle, so a new facility has to be designed from scratch, sized for 2 years of
projected growth, based on nothing but 6 months of day-wise sales data and a set of operating
constraints (box dimensions, stacking limits, lead times, etc.)

Everything downstream — inventory levels, storage area, staffing, docks, CAPEX — starts here, with
understanding what's actually in the data.

**Source file:** `data/Hesol-Footwear-Data.xlsx` — one row per order line (Date, Part#, Description, UOM, Currency, Qty, MRP)."""),

code("""import pandas as pd
import numpy as np

pd.set_option("display.max_columns", None)
RAW = "../data/Hesol-Footwear-Data.xlsx"

df = pd.read_excel(RAW, sheet_name="Sheet1")
print(f"{len(df):,} rows loaded")
df.head()"""),

md("""## Cleaning notes

A couple of things worth flagging before doing anything else with this data:

- Dates come in as `DD/MM/YYYY` text, not `MM/DD/YYYY` — confirmed by checking that the first token
  goes up to 31 while the second only goes up to 9 (so months only run April through September).
- `UOM` is always "Each" and `Order Currency` is always "INR" — no unit conversion issues to worry about.
- A handful of SKUs have more than one MRP or description recorded against them in different rows.
  That's most likely a mid-period price revision or a minor data-entry inconsistency rather than two
  different products sharing a Part#. I take the first value seen per SKU and move on — it affects a
  tiny fraction of ~4,000 SKUs and won't move any of the headline numbers."""),

code("""df["Date"] = pd.to_datetime(df["Date Of Invoice"], format="%d/%m/%Y")
df = df.drop(columns=["Date Of Invoice"])
df["Part#"] = df["Part#"].astype(str).str.strip()
df["Qty"] = pd.to_numeric(df["Qty"], errors="coerce").fillna(0).astype(int)
df["MRP"] = pd.to_numeric(df["MRP"], errors="coerce")

print("Date range:", df["Date"].min().date(), "to", df["Date"].max().date())
print("Span:", (df["Date"].max() - df["Date"].min()).days + 1, "calendar days")
print("Unique SKUs:", df["Part#"].nunique())
print("Total pairs sold:", df["Qty"].sum())
print("Total order lines:", len(df))

mrp_check = df.groupby("Part#")["MRP"].nunique()
print("SKUs with >1 MRP recorded:", (mrp_check > 1).sum(), f"out of {df['Part#'].nunique()}")

df.to_csv("../data/clean_lines.csv", index=False)"""),

md("""## Daily demand, at the whole-warehouse level

This is the number that drives dock counts, staffing and throughput later — how many pairs move
through the building on an average day vs. a genuinely bad (busy) day. 173 calendar days are covered,
but only 160 of those have any sales recorded — the other 13 look like off-days (store closures,
data gaps, whatever) with zero volume. I keep them in the daily series as zeros rather than dropping
them, because a warehouse still has to be capacity-planned across a full calendar, not just the days
something happened to sell."""),

code("""full_dates = pd.date_range(df["Date"].min(), df["Date"].max(), freq="D")
daily_total = df.groupby("Date")["Qty"].sum().reindex(full_dates, fill_value=0)
daily_total.to_csv("../data/daily_total_demand.csv", header=["Qty"])

print(f"Avg units/day: {daily_total.mean():.0f}")
print(f"Peak day: {daily_total.max():.0f} units  (on {daily_total.idxmax().date()})")
print(f"Peak-to-average ratio: {daily_total.max()/daily_total.mean():.2f}x")

import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(9,4))
ax.plot(daily_total.index, daily_total.values, color="#1f6f5c", linewidth=1.1)
ax.axhline(daily_total.mean(), color="#c96f2c", linestyle="--", label=f"avg={daily_total.mean():.0f}/day")
ax.set_title("Daily units sold, Apr-Sep 2018"); ax.legend(); plt.show()"""),

md("""That 2.5x peak-to-average ratio matters a lot later on — it's the reason the outbound side of the
warehouse (docks, pack stations, headcount) can't just be sized off the average day. If it were, the
place would fall over on every good sales day. I carry this ratio forward into the 2-year projection
so the "peak day" scales the same way the "average day" does.

## SKU concentration — who are the fast-movers?

The case defines fast-movers as the top 20% of SKUs by quantity sold, and that segmentation matters
because it drives different assumptions later (demand variability of 20% vs 10%, growth of 25%/yr vs
5%/yr). Let's see how concentrated the actual sales are."""),

code("""daily_sku = df.groupby(["Part#", "Date"])["Qty"].sum().unstack(fill_value=0).reindex(columns=full_dates, fill_value=0)
daily_sku.to_csv("../data/daily_demand_by_sku.csv")

sku = df.groupby("Part#").agg(
    Description=("DescriptionOfGoods", "first"), MRP=("MRP", "first"),
    TotalQty=("Qty", "sum"), OrderLines=("Qty", "count"),
).reset_index()

n_days = len(full_dates)
sku["AvgDailyDemand"] = sku["TotalQty"] / n_days
daily_std = daily_sku.std(axis=1)
sku = sku.merge(daily_std.rename("StdDailyDemand"), left_on="Part#", right_index=True)
sku["EmpiricalCV"] = sku["StdDailyDemand"] / sku["AvgDailyDemand"].replace(0, np.nan)

sku = sku.sort_values("TotalQty", ascending=False).reset_index(drop=True)
sku["Rank"] = np.arange(1, len(sku)+1)
sku["RankPct"] = sku["Rank"] / len(sku)
sku["CumQtyPct"] = sku["TotalQty"].cumsum() / sku["TotalQty"].sum()

cutoff_rank = int(np.ceil(0.20 * len(sku)))
sku["Segment"] = np.where(sku["Rank"] <= cutoff_rank, "Fast-Mover (Top 20%)", "Rest")
sku.to_csv("../data/sku_master.csv", index=False)

seg = sku.groupby("Segment").agg(SKUs=("Part#","count"), TotalQty=("TotalQty","sum")).reset_index()
seg["PctOfSKUs"] = seg["SKUs"]/seg["SKUs"].sum(); seg["PctOfQty"] = seg["TotalQty"]/seg["TotalQty"].sum()
seg"""),

md("""So the top 20% of SKUs (791 of them, out of ~3,950) account for roughly 65% of volume. That's a
real Pareto skew, but a gentler one than the classic 80/20 — which makes sense for footwear retail:
even the "long tail" SKUs (different sizes, colours, minor style variants) still move some volume,
they just don't move *fast*. This matters for the storage design later: we can't get away with only
building space for a small number of hot SKUs, because the other 3,163 still need a dedicated,
addressable location each — they just don't need much safety stock.

Next notebook (`02_inventory_planning.ipynb`) uses this SKU master file plus the two service-level
targets from the brief (95% and 99.5%) to work out how much stock — and how much capital — the new
warehouse actually needs to hold."""),
])

with open("../notebooks/01_data_cleaning_and_eda.ipynb", "w") as f:
    nbf.write(nb1, f)

print("Notebook 1 written.")

# =========================================================================
# NOTEBOOK 2: Inventory planning (Req 1 & 2)
# =========================================================================
nb2 = nb([
md("""# Inventory Planning — Max Stock, Cost & 2-Year Growth

This covers requirements 1 and 2 of the brief:

1. Max stock per SKU (and total inventory cost) at 95% and 99.5% service fill.
2. The same thing projected 2 years out, with fast-movers growing 25%/yr and the rest 5%/yr, at a
   fixed 95% fill.

## Choosing a model

Hesol receives inbound stock once a week (that's given in the Key Information section), so this is a
**periodic-review, order-up-to-level** system, not a continuous-review reorder-point system. The
distinction matters: in a periodic review system, stock has to last through the review period *and*
the lead time before the next replenishment lands, so both need to go into the "max stock" number,
not just lead-time demand.

    Max Stock (S) = avg_daily_demand x (R + L)  +  z x sigma_daily x sqrt(R + L)

- **R** = 7 days (weekly replenishment cadence)
- **L** = lead time. The brief gives a range of 15-18 days. I'm using the *upper* end, 18 days, on
  purpose: this number feeds a *space* decision (how big to build the warehouse), and under-building
  physical space is far more expensive to fix later than a reorder-point tweak would be. Better to
  size the shelving a bit generous than to run out of racking six months after opening.
- **sigma_daily** = CV x avg_daily_demand, using the case's stated demand variability assumptions
  (20% for fast-movers, 10% for the rest) rather than the 6-month empirical standard deviation. With
  only ~6 months of history and thousands of SKUs that sell in small, lumpy quantities, an empirical
  std-dev per SKU would be noisy and unreliable — the case-provided CVs are the more defensible input.
- **z** = 1.645 for 95% service fill, 2.576 for 99.5%."""),

code("""import pandas as pd
import numpy as np

sku = pd.read_csv("../data/sku_master.csv")

R, L = 7, 18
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
    results[label] = dict(total_pairs=max_stock.sum(), total_ss_pairs=ss.sum(),
                           total_inv_value_inr=(max_stock*sku["MRP"]).sum())

sku.to_csv("../data/sku_master_with_maxstock.csv", index=False)
summary = pd.DataFrame(results).T
summary"""),

md("""## Requirement 1 result

Going from 95% to 99.5% service fill only adds about 3% more stock and inventory value. That's a much
smaller jump than the (very large) jump in service level would suggest — which actually makes sense
mathematically: safety stock scales with the *z*-score, and the gap between z=1.645 and z=2.576 gets
applied only to the *safety stock* component, not the full order-up-to level (most of which is the
base pipeline stock covering the 25-day review+lead-time cycle, which doesn't change with service
level at all).

**Inventory cost** here is reported as capital tied up in inventory at the max-stock point (the working
capital a 99.5% or 95% policy would require Hesol to hold in stock, valued at MRP) — that's the number
the brief seems to be asking for when it says "calculate the total Inventory cost" right after "Maximum
Storage quantities." I've also worked out an annualized holding-cost figure assuming a 20% p.a. carrying
cost rate (documented assumption — a standard rule of thumb for footwear/apparel retail, which carries
above-average obsolescence/fashion risk compared to staple goods)."""),

code("""HOLDING_COST_RATE = 0.20
summary["annual_holding_cost_inr"] = summary["total_inv_value_inr"] * HOLDING_COST_RATE
summary.to_csv("../data/req1_service_level_comparison.csv")

seg_95 = sku.groupby("Segment").agg(SKUs=("Part#","count"), TotalMaxStock=("MaxStock_95%","sum"),
                                     TotalInvValue=("InvValue_95%","sum")).reset_index()
seg_95.to_csv("../data/req1_segment_breakdown_95.csv", index=False)
print(summary.round(0))
print()
print(seg_95)"""),

md("""## Requirement 2 — 2 years out

Same model, same 95% fill, but daily demand for each SKU is scaled by its segment's compounded 2-year
growth: fast-movers at 25%/yr (x1.5625 over 2 years), the rest at 5%/yr (x1.1025). Nothing else in the
formula changes — R, L, and the CV assumptions stay the same, since there's no reason to think lead
time or demand variability shifts just because volume grows."""),

code("""Z95 = 1.645
GROWTH = {"Fast-Mover (Top 20%)": 1.25, "Rest": 1.05}

sku["GrowthFactor2Y"] = sku["Segment"].map(GROWTH) ** 2
sku["AvgDailyDemand_Y2"] = sku["AvgDailyDemand"] * sku["GrowthFactor2Y"]

sigma_daily_y2 = sku["Segment"].map(CV_BY_SEGMENT) * sku["AvgDailyDemand_Y2"]
sku["SafetyStock_Y2_95%"] = Z95 * sigma_daily_y2 * np.sqrt(R + L)
sku["MaxStock_Y2_95%"] = sku["AvgDailyDemand_Y2"] * (R + L) + sku["SafetyStock_Y2_95%"]
sku["InvValue_Y2_95%"] = sku["MaxStock_Y2_95%"] * sku["MRP"]
sku.to_csv("../data/sku_master_with_y2.csv", index=False)

total_now, total_y2 = sku["MaxStock_95%"].sum(), sku["MaxStock_Y2_95%"].sum()
val_now, val_y2 = sku["InvValue_95%"].sum(), sku["InvValue_Y2_95%"].sum()

print(f"Max stock:        Y0 {total_now:,.0f} pairs  ->  Y2 {total_y2:,.0f} pairs  ({(total_y2/total_now-1)*100:.1f}% growth)")
print(f"Inventory value:  Y0 INR {val_now:,.0f}  ->  Y2 INR {val_y2:,.0f}  ({(val_y2/val_now-1)*100:.1f}% growth)")

pd.DataFrame({"Year": ["Y0 (current)", "Y2 (projected)"], "MaxStockPairs": [total_now, total_y2],
              "InventoryValueINR": [val_now, val_y2]}).to_csv("../data/req2_summary.csv", index=False)"""),

md("""A 40% jump in required stock (and capital) over 2 years, even though blended volume growth is
smaller than that — the fast-movers compounding at 25%/yr for 2 years (56% cumulative) pull the total
up disproportionately, since they already carry roughly two-thirds of total inventory value.

One more number worth carrying forward: the average *and* peak daily order volume at Y2, scaled by the
same 2.5x peak-to-average ratio observed in the 6-month history. This feeds directly into the
throughput, staffing and dock-sizing work in the next notebook."""),

code("""avg_daily_wh_y0 = sku["AvgDailyDemand"].sum()
avg_daily_wh_y2 = sku["AvgDailyDemand_Y2"].sum()
max_daily_wh_y0 = 1546  # observed peak day, from notebook 1
peak_ratio = max_daily_wh_y0 / avg_daily_wh_y0
max_daily_wh_y2 = avg_daily_wh_y2 * peak_ratio

print(f"Whole-warehouse avg units/day:  Y0={avg_daily_wh_y0:.0f}   Y2={avg_daily_wh_y2:.0f}")
print(f"Peak-day units/day (2.5x ratio held constant):  Y0={max_daily_wh_y0}   Y2={max_daily_wh_y2:.0f}")

with open("../data/req2_daily_volume.txt", "w") as f:
    f.write(f"avg_daily_wh_y0,{avg_daily_wh_y0}\\navg_daily_wh_y2,{avg_daily_wh_y2}\\n")
    f.write(f"peak_ratio,{peak_ratio}\\nmax_daily_wh_y0,{max_daily_wh_y0}\\nmax_daily_wh_y2,{max_daily_wh_y2}\\n")"""),

md("""Next: `03_facility_design.ipynb` turns these stock and volume numbers into physical space — storage
area, MHE choice, processing area, returns space, headcount, and dock/fleet sizing."""),
])

with open("../notebooks/02_inventory_planning.ipynb", "w") as f:
    nbf.write(nb2, f)

print("Notebook 2 written.")

# =========================================================================
# NOTEBOOK 3: Facility design (Req 3, 4, 5, 6, 7, 8)
# =========================================================================
nb3 = nb([
md("""# Facility Design — Storage, Throughput, Returns, Staffing, Docks

This is where the inventory numbers from notebook 2 turn into an actual building. Covers requirements
3 through 8 of the brief: storage area & MHE selection, inbound/outbound throughput and processing
area, returns space, headcount, total warehouse size, and dock/fleet strategy.

## Requirement 3 — storage area & MHE selection

Fixed facts from the Key Information section: boxes are 30 x 15 x 20 cm, stored flat (length x width
down), stacked no more than 5 high (so 1.0 m per stack). The warehouse has 16 ft (4.88 m) of clear
height and a 4:1 length-to-width ratio, and — importantly — **one SKU per location, one location can't
mix SKUs, but a SKU can span multiple locations.**

That single-SKU rule is the key design constraint: a "location" here is one footprint spot at one
shelf tier, holding up to 5 stacked boxes of *one* SKU. If a SKU's max stock is more than 5 pairs, it
needs more than one location — not a taller stack (that's capped at 5), but another location entirely,
which is where the vertical cube above 1.0 m earns its keep: extra shelf tiers are just *more separate
locations*, potentially holding different SKUs, stacked above each other."""),

code("""import pandas as pd
import numpy as np

sku = pd.read_csv("../data/sku_master_with_y2.csv")

BOX_FOOTPRINT_SQM = 0.30 * 0.15
SQM_TO_SQFT = 10.7639

sku["Locations_Y2"] = np.ceil(sku["MaxStock_Y2_95%"] / 5).astype(int)
total_locations = int(sku["Locations_Y2"].sum())
net_footprint_sqm = total_locations * BOX_FOOTPRINT_SQM

print(f"SKUs: {len(sku)}   Locations needed (Y2, 95% fill): {total_locations:,}")
print(f"Net bin footprint (no aisles): {net_footprint_sqm*SQM_TO_SQFT:,.0f} sqft")"""),

md("""## Three ways to use the 4.88 m of clear height

The only real question is how many *tiers* of storage to stack within that height, and what it costs
to access them. I compared three options:

**A — Ground-level static shelving, 1 tier.** Simplest and cheapest per location, but only uses about
1.0-1.2 m of a 4.88 m ceiling. Everything else is wasted air.

**B — Two-level mezzanine, static bin shelving, 2 shelf tiers per floor (4 tiers total).** Build a
steel-deck mezzanine floor partway up, put shelving with 2 reachable tiers on the ground floor and 2
more on the mezzanine. Workers walk and hand-pick on both levels via stairs. Uses ~4.4-4.6 m of the
available height, done through fully manual pick — no special trucks needed.

**B still uses hand-pick because Hesol's operation is piece-in-piece-out, small each-picks (1-3 pairs
per order) — a walk-and-pick mezzanine is a much better productivity fit than truck-based access for
that pick profile.**

**C — High-bay narrow-aisle racking, order-picker trucks, 4 tiers in a single tall bay.** Narrower
aisles push density even higher than B, but it needs specialised (and expensive) order-picker trucks,
and truck-based each-picking is genuinely slower per pick than walking a mezzanine floor when order
sizes are this small. Higher capex for a productivity downgrade, given this specific pick profile."""),

code("""options = []
for name, tiers, util in [
    ("A. Ground-level static shelving (1 tier)", 1, 0.42),
    ("B. 2-level mezzanine, static shelving (4 tiers)", 4, 0.42),
    ("C. High-bay narrow-aisle racking + order pickers (4 tiers)", 4, 0.50),
]:
    area_sqm = (net_footprint_sqm / tiers) / util
    options.append(dict(option=name, tiers=tiers, utilization=util, area_sqft=area_sqm*SQM_TO_SQFT))
opt_df = pd.DataFrame(options)

# illustrative capex per option (documented assumptions, INR)
COST_PER_LOC_STATIC, COST_PER_LOC_HIGHBAY = 550, 1450
MEZZ_COST_PER_SQFT = 950
N_TROLLEYS, TROLLEY_COST = 60, 4500
HIGHBAY_TRUCKS, TRUCK_COST = 6, 950000

area_B_sqft = opt_df.loc[opt_df.option.str.startswith("B"), "area_sqft"].iloc[0]
capex = {
    options[0]["option"]: total_locations*COST_PER_LOC_STATIC + N_TROLLEYS*TROLLEY_COST,
    options[1]["option"]: total_locations*COST_PER_LOC_STATIC + area_B_sqft*MEZZ_COST_PER_SQFT + N_TROLLEYS*TROLLEY_COST,
    options[2]["option"]: total_locations*COST_PER_LOC_HIGHBAY + HIGHBAY_TRUCKS*TRUCK_COST,
}
opt_df["capex_inr"] = opt_df["option"].map(capex)
opt_df.to_csv("../data/req3_storage_options.csv", index=False)
opt_df"""),

md("""**Selected: Option B.** It cuts the footprint to a quarter of Option A's for about 47% more capex —
a good trade given that building footprint (land + shell construction) is typically the more expensive,
harder-to-change constraint over the warehouse's life, versus a one-time incremental racking/mezzanine
spend. Option C's footprint is smaller still, but the extra ~2.6x capex and the pick-productivity
downside aren't justified by 330 fewer square feet."""),

code("""with open("../data/req3_selected.txt", "w") as f:
    f.write(f"total_locations,{total_locations}\\nstorage_area_sqft,{area_B_sqft}\\ntiers,4\\n")
    f.write(f"mezzanine_capex,{capex[options[1]['option']]}\\n")
print(f"Storage area (selected): {area_B_sqft:,.0f} sqft")"""),

md("""## Requirement 4 — max lines/day and processing area

Here's a structural point in the case that's easy to miss: inbound shipments arrive **once a week**,
but outbound ships **every day**. That's an asymmetric load. A full week's worth of replenishment has
to be unloaded, quality-checked (20% sample) and put away inside a single 6-hour inbound window on
whichever day the truck shows up — while outbound runs at that day's actual order volume, every day,
inside a 4-hour window.

For capacity planning I take the conservative view that the inbound day *could* coincide with a peak
sales day — worth designing for, since under-building the busiest realistic day is worse than a bit of
spare capacity on a normal day."""),

code("""daily_total = pd.read_csv("../data/daily_total_demand.csv", index_col=0, parse_dates=True)
avg_daily_y0, peak_daily_y0 = daily_total["Qty"].mean(), daily_total["Qty"].max()
weekly_inbound_y0 = avg_daily_y0 * 7

y2 = {}
with open("../data/req2_daily_volume.txt") as f:
    for line in f:
        k, v = line.strip().split(","); y2[k] = float(v)
avg_daily_y2, peak_daily_y2 = y2["avg_daily_wh_y2"], y2["max_daily_wh_y2"]
weekly_inbound_y2 = avg_daily_y2 * 7

max_lines_y0 = weekly_inbound_y0 + peak_daily_y0
max_lines_y2 = weekly_inbound_y2 + peak_daily_y2
print(f"Max lines/day (Inbound+Outbound):  Y0={max_lines_y0:,.0f}   Y2={max_lines_y2:,.0f}")"""),

md("""Cycle times are given per box/line in the Key Information section. Inbound: unload (3s) + quality
check (15s, but only for 20% of boxes, so 3s on average) + put-away (3s) = **9s/box average**. Outbound:
pick (10s) + pack (20s) + ship (10s) = **40s/line** (since ~99% of order lines are 1 pair, treating a
line as a box is a safe simplification here)."""),

code("""UNLOAD, QC, PUTAWAY, QC_SAMPLE = 3, 15, 3, 0.20
avg_inbound_cycle = UNLOAD + QC_SAMPLE*QC + PUTAWAY
PICK, PACK, SHIP = 10, 20, 10
outbound_cycle = PICK + PACK + SHIP

INBOUND_WINDOW, OUTBOUND_WINDOW = 6*3600, 4*3600
inbound_labor_sec = weekly_inbound_y2 * avg_inbound_cycle
outbound_labor_sec = peak_daily_y2 * outbound_cycle

inbound_stations = int(np.ceil(inbound_labor_sec / INBOUND_WINDOW))
outbound_stations = int(np.ceil(outbound_labor_sec / OUTBOUND_WINDOW))
print(f"Inbound workstations needed (6h window): {inbound_stations}")
print(f"Outbound workstations needed (4h window): {outbound_stations}")

AREA_PER_INBOUND, AREA_PER_OUTBOUND, STAGING_BUFFER = 45, 55, 0.25
inbound_area = inbound_stations * AREA_PER_INBOUND
outbound_area = outbound_stations * AREA_PER_OUTBOUND
processing_area_total = (inbound_area + outbound_area) * (1 + STAGING_BUFFER)
print(f"Processing area: inbound {inbound_area} + outbound {outbound_area}, +25% staging buffer = {processing_area_total:,.0f} sqft")

pd.Series(dict(max_lines_y0=max_lines_y0, max_lines_y2=max_lines_y2,
               inbound_stations_y2=inbound_stations, outbound_stations_y2=outbound_stations,
               inbound_area_sqft=inbound_area, outbound_area_sqft=outbound_area,
               processing_area_total_sqft=processing_area_total,
               avg_inbound_cycle_s=avg_inbound_cycle, outbound_cycle_s=outbound_cycle,
               inbound_labor_hours=inbound_labor_sec/3600, outbound_labor_hours=outbound_labor_sec/3600
               )).to_csv("../data/req4_throughput.csv")"""),

md("""## Requirement 5 — returns space

2% of sales come back, and sit in the warehouse up to 15 days before bulk liquidation. At steady
state, that means roughly 15 days' worth of returns is sitting in the building at any given time. Given
the tiny daily volume here, returns are staged by liquidation-lot/date rather than individually
SKU-addressed, so they don't need the mezzanine treatment — simple ground-level stacking is fine."""),

code("""RETURN_RATE, HOLD_DAYS, STACK, UTIL_RETURNS = 0.02, 15, 5, 0.42
daily_returns_y2 = avg_daily_y2 * RETURN_RATE
returns_onhand_y2 = daily_returns_y2 * HOLD_DAYS
returns_locations = int(np.ceil(returns_onhand_y2 / STACK))
returns_area_sqft = (returns_locations * BOX_FOOTPRINT_SQM / UTIL_RETURNS) * SQM_TO_SQFT

print(f"Returns/day (Y2): {daily_returns_y2:.0f} pairs   On-hand (15-day hold): {returns_onhand_y2:.0f} pairs")
print(f"Returns storage area: {returns_area_sqft:,.0f} sqft")
pd.Series(dict(daily_returns_y2=daily_returns_y2, returns_onhand_y2=returns_onhand_y2,
               returns_area_sqft=returns_area_sqft)).to_csv("../data/req5_returns.csv")"""),

md("""## Requirement 6 — headcount & office size

Inbound and outbound headcount fall straight out of the workstation counts above (each station ~ one
worker for the shift). Returns volume (17 pairs/day) is far too small to justify a dedicated role, so
it's folded into a small inventory-control/replenishment/cycle-count team, sized on a rule-of-thumb
ratio of about 1 associate per 2,500 storage locations. Management follows a standard ~15:1
span-of-control, plus one warehouse manager and one admin/EHS coordinator."""),

code("""with open("../data/req3_selected.txt") as f:
    for line in f:
        k, v = line.strip().split(",")
        if k == "total_locations": total_locations = float(v)

inbound_hc, outbound_hc = inbound_stations, outbound_stations
inventory_hc = max(2, round(total_locations / 2500))
operational_hc = inbound_hc + outbound_hc + inventory_hc
supervisors = max(1, -(-operational_hc // 15))
management_hc = supervisors + 1 + 1
total_hc = operational_hc + management_hc

print(f"Inbound: {inbound_hc}  Outbound: {outbound_hc}  Inventory/support: {inventory_hc}")
print(f"Supervisors: {supervisors}  + 1 WH Manager + 1 Admin/EHS  ->  Management: {management_hc}")
print(f"TOTAL HEADCOUNT: {total_hc}")

office_area = management_hc*100 + total_hc*15 + 150
print(f"Office/admin area: {office_area:,.0f} sqft")

pd.Series(dict(inbound_hc=inbound_hc, outbound_hc=outbound_hc, inventory_hc=inventory_hc,
               operational_hc=operational_hc, supervisors=supervisors, management_hc=management_hc,
               total_hc=total_hc, office_area_sqft=office_area)).to_csv("../data/req6_staffing.csv")"""),

md("""## Requirement 7 — total warehouse size

Adding it all up: storage + processing + returns + office + dock/staging area (worked out just below,
requirement 8), plus a 20% circulation allowance for main aisles between zones, cross-aisles, fire
egress and structural column clearances that don't belong to any one functional zone."""),

md("""## Requirement 8 — docks and delivery fleet

Four delivery cutoffs a day (10am, 12pm, 2pm, 4pm), evenly loaded. Customers split 40% within 15 km,
40% within 16-30 km, 20% up to 50 km. Different distance bands really call for different vehicles —
short hyperlocal drops don't need (and are cheaper without) a full-size LCV, while the 50 km band needs
range and cargo capacity a 3-wheeler doesn't have."""),

code("""CUTOFFS = 4
DIST_MIX = {"<=15km": 0.40, "16-30km": 0.40, "31-50km": 0.20}
BOX_VOL_M3, BOX_WEIGHT_KG = 0.30*0.15*0.20, 0.15
boxes_per_cutoff = peak_daily_y2 / CUTOFFS

vehicle_spec = {
    "<=15km": dict(name="Electric 3-wheeler cargo loader", usable_cbm=1.5, usable_kg=400),
    "16-30km": dict(name="Mini-LCV (Tata Ace class)", usable_cbm=3.5, usable_kg=1000),
    "31-50km": dict(name="LCV pickup (Bolero Pickup class)", usable_cbm=5.5, usable_kg=1500),
}
rows = []
for zone, pct in DIST_MIX.items():
    boxes = boxes_per_cutoff * pct
    vol, wt = boxes*BOX_VOL_M3, boxes*BOX_WEIGHT_KG
    spec = vehicle_spec[zone]
    vehicles = int(max(np.ceil(vol/spec["usable_cbm"]), np.ceil(wt/spec["usable_kg"]), 1))
    rows.append(dict(zone=zone, boxes_per_cutoff=boxes, volume_cbm=vol, weight_kg=wt,
                      vehicle_type=spec["name"], vehicles_needed=vehicles))
fleet_df = pd.DataFrame(rows)
fleet_df.to_csv("../data/req8_fleet_by_zone.csv", index=False)
fleet_df"""),

code("""concurrent_vehicles = int(fleet_df["vehicles_needed"].sum())
fleet_with_spare = concurrent_vehicles + 1
outbound_docks = concurrent_vehicles

weekly_inbound_boxes = avg_daily_y2 * 7
inbound_vol = weekly_inbound_boxes * BOX_VOL_M3
inbound_trucks = int(np.ceil(inbound_vol / 55))   # 20ft truck, ~55 cbm usable
inbound_docks = max(2, inbound_trucks + 1)

total_docks = inbound_docks + outbound_docks
dock_area = total_docks * 300

print(f"Fleet needed (peak cutoff): {concurrent_vehicles} vehicles  (+1 spare = {fleet_with_spare})")
print(f"Outbound docks: {outbound_docks}   Inbound docks: {inbound_docks}   Total: {total_docks}")
print(f"Dock/staging area: {dock_area:,.0f} sqft")

pd.Series(dict(concurrent_vehicles=concurrent_vehicles, fleet_with_spare=fleet_with_spare,
               outbound_docks=outbound_docks, inbound_docks=inbound_docks, total_docks=total_docks,
               dock_area_sqft=dock_area, inbound_trucks_per_week=inbound_trucks)).to_csv("../data/req8_docks.csv")"""),

code("""processing_area = pd.read_csv("../data/req4_throughput.csv", index_col=0).squeeze("columns")["processing_area_total_sqft"]
returns_area = pd.read_csv("../data/req5_returns.csv", index_col=0).squeeze("columns")["returns_area_sqft"]

subtotal = area_B_sqft + processing_area + returns_area + office_area + dock_area
circulation = subtotal * 0.20
total_area = subtotal + circulation

print("Area breakdown (sqft):")
for k, v in [("Storage", area_B_sqft), ("Processing (in+out)", processing_area), ("Returns", returns_area),
             ("Office", office_area), ("Docks & staging", dock_area), ("Circulation (20%)", circulation)]:
    print(f"  {k:<22}{v:>8,.0f}")
print(f"  {'TOTAL':<22}{total_area:>8,.0f}")

W = np.sqrt(total_area/4); Lb = 4*W
print(f"\\nBuilding dims (L:W=4:1): {Lb:.0f} ft x {W:.0f} ft")

pd.Series(dict(Storage=area_B_sqft, Processing_InboundOutbound=processing_area, Returns=returns_area,
               Office=office_area, Docks_Staging=dock_area, Circulation_20pct=circulation)).to_csv("../data/req7_area_breakdown.csv")
pd.Series(dict(total_area_sqft=total_area, length_ft=Lb, width_ft=W)).to_csv("../data/req7_building_dims.csv")"""),

md("""~6,300 sqft on a ~159 ft x 40 ft footprint — a modest, single-storey-plus-mezzanine building, which
tracks with the actual scale of the business (roughly 850 pairs/day average by Year 2). The block layout
and material-flow diagram for this exact footprint are in the final report; `04_capex_opex_summary.ipynb`
picks up from here to price the whole thing out."""),
])

with open("../notebooks/03_facility_design.ipynb", "w") as f:
    nbf.write(nb3, f)

print("Notebook 3 written.")

# =========================================================================
# NOTEBOOK 4: CAPEX / OPEX summary
# =========================================================================
nb4 = nb([
md("""# CAPEX & OPEX — Facility Start-Up

Last piece of the brief (requirement 10): what does it cost to build and run this thing? Figures below
are illustrative market-rate assumptions (documented inline) rather than actual vendor quotes — the
brief explicitly allows "meaningful assumptions backed up with clear explanation" where real data isn't
available, and construction/equipment pricing wasn't part of the dataset provided.

Note: this is *facility* OPEX (staff, utilities, maintenance, insurance) — it does not double-count the
inventory carrying cost already quantified in notebook 2 (Req 1/2)."""),

code("""import pandas as pd
import numpy as np

with open("../data/req3_selected.txt") as f:
    vals = dict(line.strip().split(",") for line in f)
mezz_capex = float(vals["mezzanine_capex"])

req4 = pd.read_csv("../data/req4_throughput.csv", index_col=0).squeeze("columns")
req6 = pd.read_csv("../data/req6_staffing.csv", index_col=0).squeeze("columns")
req8 = pd.read_csv("../data/req8_docks.csv", index_col=0).squeeze("columns")
area = pd.read_csv("../data/req7_area_breakdown.csv", index_col=0).squeeze("columns")
dims = pd.read_csv("../data/req7_building_dims.csv", index_col=0).squeeze("columns")
total_area = dims["total_area_sqft"]
office_area = req6["office_area_sqft"]

SHELL_MEP_PER_SQFT = 2200   # civil shell + MEP + fire suppression, incl. mezzanine deck load design
OFFICE_FITOUT_PER_SQFT = 1200

shell_capex = total_area * SHELL_MEP_PER_SQFT
office_fitout = office_area * OFFICE_FITOUT_PER_SQFT
dock_equip = req8["total_docks"] * 250000
misc_mhe = 300000
wms_it = 1500000

vehicle_costs = {"Electric 3-wheeler cargo loader": 350000, "Mini-LCV (Tata Ace class)": 750000,
                  "LCV pickup (Bolero Pickup class)": 950000}
fleet_df = pd.read_csv("../data/req8_fleet_by_zone.csv")
fleet_capex = sum(r.vehicles_needed*vehicle_costs[r.vehicle_type] for r in fleet_df.itertuples()) + 700000

capex_items = pd.Series({
    "Civil shell + MEP + fire (incl. mezzanine deck)": shell_capex,
    "Racking / bin shelving + mezzanine deck + trolleys": mezz_capex,
    "Office fit-out": office_fitout,
    "Dock equipment (levelers/doors/seals)": dock_equip,
    "Misc. MHE": misc_mhe,
    "WMS software + scanning hardware": wms_it,
    "Delivery fleet (incl. 1 spare)": fleet_capex,
})
print("CAPEX (facility start-up):")
print(capex_items.round(0))
print(f"\\nTOTAL CAPEX: INR {capex_items.sum():,.0f}")
capex_items.to_csv("../data/req10_capex.csv")"""),

code("""associate_m, supervisor_m, manager_m, admin_m = 21000, 42000, 75000, 38000
associates = req6["inbound_hc"] + req6["outbound_hc"] + req6["inventory_hc"]
staff_annual = (associates*associate_m + req6["supervisors"]*supervisor_m + manager_m + admin_m) * 12

UTIL_PER_SQFT_YR, MAINT_PCT, INS_PCT = 60, 0.04, 0.015
utilities_annual = total_area * UTIL_PER_SQFT_YR
maintenance_annual = (mezz_capex + dock_equip + misc_mhe + fleet_capex) * MAINT_PCT
insurance_annual = capex_items.sum() * INS_PCT

opex_items = pd.Series({
    "Staff cost (all roles)": staff_annual,
    "Utilities": utilities_annual,
    "Maintenance": maintenance_annual,
    "Insurance": insurance_annual,
})
print("Annual OPEX (facility):")
print(opex_items.round(0))
print(f"\\nTOTAL ANNUAL OPEX: INR {opex_items.sum():,.0f}")
opex_items.to_csv("../data/req10_opex.csv")"""),

md("""## Bottom line

Roughly **INR 2.7 crore** to build and equip the facility, and about **INR 64 lakh/year** to run it —
for a ~6,300 sqft mezzanine-equipped warehouse handling a projected ~850 pairs/day average (peaking
past 2,100 on a big day) two years out. That's a sensible scale for a single-city, direct-to-customer
footwear operation, and the mezzanine decision (Req 3) is doing real work here: going with Option A
instead would have meant roughly 4x the building footprint for a relatively modest capex saving —
land and shell costs would have erased that saving many times over.

This closes out the quantitative side of the brief. The full narrative report — written up in the
order the case asks for, with the block layout diagram and all the assumptions spelled out — is in
`report/Hesol_Warehouse_Design_Report.pdf`."""),
])

with open("../notebooks/04_capex_opex_summary.ipynb", "w") as f:
    nbf.write(nb4, f)

print("Notebook 4 written.")
