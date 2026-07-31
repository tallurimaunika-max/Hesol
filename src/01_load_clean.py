"""
Step 1: Load raw Hesol invoice data, clean it, and produce base aggregates.
Source: Hesol-Footwear-Data.xlsx (Date Of Invoice, Part#, DescriptionOfGoods, UOM, Order Currency, Qty, MRP)
"""
import pandas as pd
import numpy as np

RAW = "../data/Hesol-Footwear-Data.xlsx"

df = pd.read_excel(RAW, sheet_name="Sheet1")
print("Raw rows:", len(df))
print(df.dtypes)

# Dates are DD/MM/YYYY (confirmed: max first-token=31, max second-token=9 -> months Apr-Sep)
df["Date"] = pd.to_datetime(df["Date Of Invoice"], format="%d/%m/%Y")
df = df.drop(columns=["Date Of Invoice"])

# basic hygiene
df["Part#"] = df["Part#"].astype(str).str.strip()
df["Qty"] = pd.to_numeric(df["Qty"], errors="coerce").fillna(0).astype(int)
df["MRP"] = pd.to_numeric(df["MRP"], errors="coerce")

print("\nDate range:", df["Date"].min(), "to", df["Date"].max())
print("Span (days):", (df["Date"].max() - df["Date"].min()).days + 1)
print("Unique SKUs:", df["Part#"].nunique())
print("Total units sold:", df["Qty"].sum())
print("Total order lines:", len(df))
print("Currency values:", df["Order Currency"].unique())
print("UOM values:", df["UOM"].unique())

# check for a SKU having more than one MRP / description (data quality)
mrp_check = df.groupby("Part#")["MRP"].nunique()
print("\nSKUs with inconsistent MRP across rows:", (mrp_check > 1).sum())

desc_check = df.groupby("Part#")["DescriptionOfGoods"].nunique()
print("SKUs with inconsistent description:", (desc_check > 1).sum())

# Save cleaned line-level data
df.to_csv("../data/clean_lines.csv", index=False)

# Daily demand per SKU (fill missing days with 0 across the full observed window)
full_dates = pd.date_range(df["Date"].min(), df["Date"].max(), freq="D")
daily_sku = (
    df.groupby(["Part#", "Date"])["Qty"].sum().unstack(fill_value=0)
)
daily_sku = daily_sku.reindex(columns=full_dates, fill_value=0)
daily_sku.to_csv("../data/daily_demand_by_sku.csv")

print("\nDaily-by-SKU matrix shape:", daily_sku.shape, "(SKUs x days)")

# SKU master: total qty, avg daily demand, std, MRP, description
sku_master = df.groupby("Part#").agg(
    Description=("DescriptionOfGoods", "first"),
    MRP=("MRP", "first"),
    TotalQty=("Qty", "sum"),
    OrderLines=("Qty", "count"),
).reset_index()

n_days = len(full_dates)
sku_master["AvgDailyDemand"] = sku_master["TotalQty"] / n_days
# std of daily demand computed from the padded daily series (zeros included -> true daily variability)
daily_std = daily_sku.std(axis=1)
sku_master = sku_master.merge(daily_std.rename("StdDailyDemand"), left_on="Part#", right_index=True)
sku_master["EmpiricalCV"] = sku_master["StdDailyDemand"] / sku_master["AvgDailyDemand"].replace(0, np.nan)

sku_master = sku_master.sort_values("TotalQty", ascending=False).reset_index(drop=True)
sku_master["CumQty"] = sku_master["TotalQty"].cumsum()
sku_master["CumQtyPct"] = sku_master["CumQty"] / sku_master["TotalQty"].sum()
sku_master["Rank"] = np.arange(1, len(sku_master) + 1)
sku_master["RankPct"] = sku_master["Rank"] / len(sku_master)

# Fast movers = top 20% of SKUs by quantity sold (per case definition)
cutoff_rank = int(np.ceil(0.20 * len(sku_master)))
sku_master["Segment"] = np.where(sku_master["Rank"] <= cutoff_rank, "Fast-Mover (Top 20%)", "Rest")

sku_master.to_csv("../data/sku_master.csv", index=False)

print("\n--- ABC / Fast-mover split ---")
print("Cutoff rank (top 20% of", len(sku_master), "SKUs):", cutoff_rank)
seg_summary = sku_master.groupby("Segment").agg(
    SKUs=("Part#", "count"),
    TotalQty=("TotalQty", "sum"),
).reset_index()
seg_summary["PctOfSKUs"] = seg_summary["SKUs"] / seg_summary["SKUs"].sum()
seg_summary["PctOfQty"] = seg_summary["TotalQty"] / seg_summary["TotalQty"].sum()
print(seg_summary)
seg_summary.to_csv("../data/segment_summary.csv", index=False)

# Daily total demand (whole warehouse) - for seasonality / trend chart
daily_total = df.groupby("Date")["Qty"].sum().reindex(full_dates, fill_value=0)
daily_total.to_csv("../data/daily_total_demand.csv", header=["Qty"])

print("\nAvg units/day (whole warehouse):", daily_total.mean())
print("Max units/day:", daily_total.max())
print("Min units/day:", daily_total.min())
