# Hesol Footwear — New Warehouse Design & Operations Plan

A full warehouse network design study built from a single 6-month sales export: inventory policy, storage
system and MHE selection, throughput and staffing, dock/fleet sizing, block layout, and a CAPEX/OPEX
build-out — for a footwear retailer whose sales outgrew its current warehouse.

**[Read the full report (PDF)](report/Hesol_Warehouse_Design_Report.pdf)**

## The brief

Hesol Footwear Inc. manufactures, stocks, and ships footwear directly to customers from one main
warehouse. Sales grew "multi-fold" and the current warehouse is about to run out of space. The board
decided to build a brand-new warehouse, sized for 2 years of projected growth, ready in 9 months — and
hired an external consultant (me, in this exercise) to design it, with nothing to go on but 6 months
of day-wise sales data and a short set of operating constraints. This project (Case Ref# H18-SC1806WO,
Hesol Consulting) is a warehouse design case study I worked through as an analytical exercise; it's
reproduced here as a portfolio project with attribution to Hesol Consulting, not as the original case
document itself.

## Headline results

| | |
|---|---|
| SKUs analyzed | 3,954, from 104,582 order lines over 6 months |
| Fast-movers (top 20% of SKUs) | 65% of volume |
| Max stock @ 95% fill (today) | 16,054 pairs / INR 1.05 Cr |
| Max stock @ 95% fill (Year 2) | 22,522 pairs / INR 1.47 Cr (+40%) |
| Storage locations needed (Year 2) | 7,114 (1 SKU per location) |
| Selected storage system | 2-level mezzanine, static bin shelving, 4 tiers |
| Total warehouse size | ~6,300 sqft (159 ft x 40 ft, 4:1 L:W) |
| Max lines/day, Inbound + Outbound (Year 2) | ~8,130 |
| Headcount | 16 (13 operational + 3 management) |
| Docks | 6 (2 inbound, 4 outbound) + 5-vehicle delivery fleet |
| CAPEX (facility start-up) | ~INR 2.72 Cr |
| OPEX (annual, facility) | ~INR 64 lakh |

## Repo structure

```
data/                   raw source file + every intermediate/derived dataset the analysis produces
notebooks/              4 notebooks, run in order, each one a stage of the design
  01_data_cleaning_and_eda.ipynb       load, clean, demand trend, SKU/Pareto segmentation
  02_inventory_planning.ipynb         max stock & cost @ 95%/99.5% fill, 2-year growth projection
  03_facility_design.ipynb            storage/MHE selection, throughput, returns, staffing, docks
  04_capex_opex_summary.ipynb         CAPEX & OPEX roll-up
src/                    the same logic as flat .py scripts (run standalone, or used to generate the notebooks)
visuals/                all charts + the block layout / material-flow diagram (PNG + SVG)
report/                 the final write-up as a single PDF, in the order the brief asks for
```

## Method, in short

- **Inventory policy**: periodic-review, order-up-to-level model (weekly replenishment + 15-18 day lead
  time), safety stock scaled by the case's stated demand-variability assumptions (20% fast-movers /
  10% rest), not the noisy 6-month empirical std-dev.
- **Storage**: one-SKU-per-location constraint, box/stack geometry from the spec, three storage/MHE
  options evaluated on footprint vs. capex vs. pick productivity; a 2-level mezzanine came out ahead of
  both plain floor shelving (4x the footprint) and high-bay narrow-aisle racking (2.6x the capex for a
  productivity downgrade on this each-pick order profile).
- **Throughput**: the asymmetry between weekly inbound (a whole week's replenishment landing in one
  6-hour window) and daily outbound (sized off the peak day, not the average) drives workstation counts,
  processing area, and headcount.
- **Docks/fleet**: 4 delivery cutoffs, load split by customer distance band, three vehicle classes
  matched to distance/volume per band.

Every assumption that isn't directly stated in the brief (holding-cost rate, aisle/utilization factors,
construction cost/sqft, staffing ratios, etc.) is called out and justified inline in the notebooks and
in the PDF report — nothing is a black box.

## Reproducing this

```bash
pip install -r requirements.txt
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 01_data_cleaning_and_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace 02_inventory_planning.ipynb
jupyter nbconvert --to notebook --execute --inplace 03_facility_design.ipynb
jupyter nbconvert --to notebook --execute --inplace 04_capex_opex_summary.ipynb
```

Each notebook reads/writes CSVs under `data/`, so they must run in order the first time.

## Attribution

Original case brief: *Warehouse Layout & Operations Design for a Footwear Retail Business*, Case Ref#
H18-SC1806WO, © Hesol India Private Limited / Hesol Consulting (hesol.co.in). This repo contains my own
independent analysis and design work based on that brief and the accompanying sales dataset — not the
case document itself.
