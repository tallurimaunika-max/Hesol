"""
Step 9 (Case requirement #9): Block layout + material flow diagram, built as vector graphics (matplotlib).
Building: 159 ft x 40 ft (L:W = 4:1), docks on the length side only (per Key Information).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch
import pandas as pd

dims = pd.read_csv("../data/req7_building_dims.csv", index_col=0).squeeze("columns")
L, W = dims["length_ft"], dims["width_ft"]

fig, ax = plt.subplots(figsize=(16, 5))
ax.set_xlim(-8, L + 8)
ax.set_ylim(-8, W + 14)
ax.set_aspect("equal")
ax.axis("off")

# Outer building shell
ax.add_patch(patches.Rectangle((0, 0), L, W, fill=False, edgecolor="black", linewidth=2.5))
ax.text(L/2, W + 8, "HESOL FOOTWEAR — NEW MAIN WAREHOUSE — BLOCK LAYOUT (159 ft x 40 ft, L:W = 4:1)",
        ha="center", fontsize=13, fontweight="bold")
ax.text(L/2, W + 4.5, "Docks on the length (long) side only, per design brief  |  Material flow: Inbound (left) -> Storage (centre) -> Outbound (right)",
        ha="center", fontsize=9, style="italic", color="dimgray")

zones = [
    ("INBOUND\nDOCK & STAGING\n(2 docks)\n~14 x 40 ft", 0, 0, 14, W, "#e0c9a6"),
    ("INBOUND\nPROCESSING\nUnload / QC / Put-away\n~7 x 30 ft", 14, 0, 9, 30, "#f0ddb8"),
    ("RETURNS\nStaging & Hold (15 days)\n~4 x 15 ft", 14, 30, 6, 10, "#e7d6c3"),
    ("STORAGE — 2-LEVEL MEZZANINE\nBin shelving, single-SKU-per-location, 4 tiers\n~51 x 40 ft (footprint; mezzanine adds Level 1 above)",
        23, 0, 51, W, "#bcdccb"),
    ("OUTBOUND\nPROCESSING\nPick / Pack / Ship\n~10 x 30 ft", 74, 0, 12, 30, "#f0ddb8"),
    ("OFFICE / ADMIN\n~7 x 15 ft", 74, 30, 7, 10, "#d8c7e8"),
    ("OUTBOUND\nDOCK & STAGING\n(4 docks)\n~28 x 40 ft", 86, 0, L - 86, W, "#e0c9a6"),
]

for label, x, y, w, h, color in zones:
    ax.add_patch(patches.Rectangle((x, y), w, h, facecolor=color, edgecolor="black", linewidth=1.2))
    ax.text(x + w/2, y + h/2, label, ha="center", va="center", fontsize=8.3)

# Dock door marks (inbound - left end, length side)
for i in range(2):
    dx = 2 + i * 5
    ax.add_patch(patches.Rectangle((dx, -2.5), 3, 2, facecolor="dimgray"))
    ax.text(dx + 1.5, -4.3, f"ID{i+1}", ha="center", fontsize=7)

# Dock door marks (outbound - right end, length side)
for i in range(4):
    dx = 88 + i * 6
    ax.add_patch(patches.Rectangle((dx, -2.5), 3, 2, facecolor="dimgray"))
    ax.text(dx + 1.5, -4.3, f"OD{i+1}", ha="center", fontsize=7)

# Material flow arrows - drawn clear of the building shell, just above it
flow_y = W + 2.6
arrow_pts = [(3.5, 14), (14, 23), (23, 74), (74, 86), (86, L - 2)]
for (x0, x1) in arrow_pts:
    arrow = FancyArrowPatch((x0, flow_y), (x1, flow_y), arrowstyle="-|>", mutation_scale=18,
                             color="#b02418", linewidth=2)
    ax.add_patch(arrow)

ax.text(L/2, -7, "Aisle & circulation allowance (~20%) distributed across zones for cross-travel, fire egress, and column clearances (not separately zoned above)",
        ha="center", fontsize=7.5, color="dimgray")

fig.tight_layout()
fig.savefig("../visuals/06_block_layout.png", dpi=160, bbox_inches="tight")
fig.savefig("../visuals/06_block_layout.svg", bbox_inches="tight")
print("Saved block layout diagram.")
