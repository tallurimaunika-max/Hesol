# -*- coding: utf-8 -*-
"""
Builds the final consulting report as a PDF using reportlab Platypus.
"""
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                 Image, PageBreak, HRFlowable, KeepTogether, ListFlowable, ListItem)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.pdfgen import canvas as pdfcanvas

V = "../visuals"

styles = getSampleStyleSheet()
GREEN = colors.HexColor("#1f6f5c")
ORANGE = colors.HexColor("#c96f2c")
DARK = colors.HexColor("#222222")
GRAY = colors.HexColor("#666666")

styles.add(ParagraphStyle("CoverTitle", fontName="Helvetica-Bold", fontSize=25, leading=30, textColor=DARK, alignment=TA_LEFT, spaceAfter=6))
styles.add(ParagraphStyle("CoverSub", fontName="Helvetica", fontSize=13, leading=18, textColor=GRAY, alignment=TA_LEFT, spaceAfter=4))
styles.add(ParagraphStyle("CoverMeta", fontName="Helvetica", fontSize=10, leading=15, textColor=GRAY, alignment=TA_LEFT))
styles.add(ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=GREEN, spaceBefore=14, spaceAfter=8))
styles.add(ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=DARK, spaceBefore=10, spaceAfter=5))
styles.add(ParagraphStyle("Body", fontName="Helvetica", fontSize=9.7, leading=14.5, alignment=TA_JUSTIFY, spaceAfter=7))
styles.add(ParagraphStyle("BodySmall", fontName="Helvetica", fontSize=8.7, leading=12.5, alignment=TA_JUSTIFY, textColor=GRAY, spaceAfter=6))
styles.add(ParagraphStyle("BulletItem", fontName="Helvetica", fontSize=9.7, leading=14, alignment=TA_LEFT, spaceAfter=3, leftIndent=10))
styles.add(ParagraphStyle("Caption", fontName="Helvetica-Oblique", fontSize=8.3, leading=11, textColor=GRAY, alignment=TA_CENTER, spaceAfter=10))
styles.add(ParagraphStyle("TOCEntry", fontName="Helvetica", fontSize=10.5, leading=20, textColor=DARK))

story = []

def h1(text): story.append(Paragraph(text, styles["H1"]))
def h2(text): story.append(Paragraph(text, styles["H2"]))
def p(text): story.append(Paragraph(text, styles["Body"]))
def small(text): story.append(Paragraph(text, styles["BodySmall"]))
def bullets(items):
    story.append(ListFlowable([ListItem(Paragraph(it, styles["BulletItem"])) for it in items],
                               bulletType="bullet", start="•", leftIndent=14))
    story.append(Spacer(1, 6))
def rule(): story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#cccccc"), spaceBefore=4, spaceAfter=10))
def img(path, width=6.4*inch, caption=None):
    story.append(Image(path, width=width, height=width * 0.5625 if "block_layout" not in path else width*0.30))
    if caption:
        story.append(Paragraph(caption, styles["Caption"]))
    story.append(Spacer(1, 4))

def make_table(data, col_widths=None, header=True, fontsize=8.6):
    cell_style = ParagraphStyle("Cell", fontName="Helvetica", fontSize=fontsize, leading=fontsize+2.6, textColor=DARK)
    header_style = ParagraphStyle("CellHead", fontName="Helvetica-Bold", fontSize=fontsize, leading=fontsize+2.6, textColor=colors.white)
    wrapped = []
    for r_idx, row in enumerate(data):
        new_row = []
        for cell in row:
            st = header_style if (header and r_idx == 0) else cell_style
            new_row.append(Paragraph(str(cell), st))
        wrapped.append(new_row)
    t = Table(wrapped, colWidths=col_widths, hAlign="LEFT")
    style = [
        ("GRID", (0,0), (-1,-1), 0.5, colors.HexColor("#dddddd")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("LEFTPADDING", (0,0), (-1,-1), 6),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]
    if header:
        style += [("BACKGROUND", (0,0), (-1,0), GREEN)]
    t.setStyle(TableStyle(style))
    return t

# =========================================================================
# COVER
# =========================================================================
story.append(Spacer(1, 1.6*inch))
story.append(Paragraph("Warehouse Layout &amp; Operations Design", styles["CoverTitle"]))
story.append(Paragraph("for a Footwear Retail Business", styles["CoverTitle"]))
story.append(Spacer(1, 10))
story.append(Paragraph("A New Main Warehouse Design for Hesol Footwear Inc.", styles["CoverSub"]))
story.append(Paragraph("Sized for 2 years of projected sales growth", styles["CoverSub"]))
story.append(Spacer(1, 40))
story.append(HRFlowable(width="35%", thickness=1.4, color=GREEN, hAlign="LEFT"))
story.append(Spacer(1, 10))
story.append(Paragraph("Prepared by: Maunika Talluri, Warehouse &amp; Operations Design Consultant", styles["CoverMeta"]))
story.append(Paragraph("Case Ref# H18-SC1806WO &nbsp;|&nbsp; Client: Hesol Footwear Inc. &nbsp;|&nbsp; Hesol Consulting", styles["CoverMeta"]))
story.append(Paragraph("July 2026", styles["CoverMeta"]))
story.append(Spacer(1, 30))
small("This report is an independent analytical exercise built around Hesol Consulting's published warehouse "
      "design case study (Case Ref# H18-SC1806WO) and the accompanying 6-month sales dataset. All designs, "
      "assumptions, and figures in this document are my own work, prepared for a portfolio review context.")
story.append(PageBreak())

# =========================================================================
# EXECUTIVE SUMMARY
# =========================================================================
h1("Executive Summary")
p("Hesol's board made three decisions at once: build a new warehouse, move the entire main-warehouse "
  "operation into it, and size it for two years of growth &mdash; all inside a nine-month window, with a design "
  "plan due in thirty days. The only inputs I was given were six months of day-wise sales data (April to "
  "September 2018, 104,582 order lines across 3,954 SKUs) and a page of hard operating constraints: box "
  "dimensions, stacking limits, a 4:1 building shape, lead times, delivery cutoffs, and so on. Everything "
  "else &mdash; service levels aside &mdash; had to be derived or assumed, and every assumption is called out "
  "explicitly in the section it affects.")
p("The short version of where this lands: a roughly 6,300 sqft building (159 ft x 40 ft, matching the "
  "mandated 4:1 ratio) built around a two-level mezzanine storage system, six dock doors, a five-vehicle "
  "delivery fleet split across three vehicle classes, and a sixteen-person crew. Getting there costs "
  "roughly INR 2.72 crore in start-up capital and about INR 64 lakh a year to run. The single decision that "
  "does the most work in this design is the mezzanine: it cuts the building's footprint to a quarter of "
  "what single-level shelving would need, for a fraction of the incremental cost that footprint would "
  "otherwise add in land and shell construction.")
p("The rest of this report walks through the ten deliverables in the order the brief asks for them, with "
  "the numbers, the reasoning behind each assumption, and the trade-offs I considered along the way.")
rule()

# =========================================================================
# 1. MAX STOCK & INVENTORY COST
# =========================================================================
h1("1. Maximum Stock &amp; Inventory Cost, at 95% and 99.5% Service Fill")
h2("Model")
p("Hesol receives inbound stock once a week, which makes this a <b>periodic-review, order-up-to-level</b> "
  "inventory system rather than a continuous reorder-point system &mdash; stock has to cover both the "
  "review period and the lead time before the next delivery lands. I used:")
bullets([
    "<b>Review period (R) = 7 days</b> &mdash; the weekly inbound cadence stated in the Key Information.",
    "<b>Lead time (L) = 18 days</b> &mdash; the brief gives a 15&ndash;18 day range; I took the upper bound "
    "deliberately, because this number feeds a construction decision (how much space to build), and running "
    "short on shelving six months after opening is a far more expensive mistake than a little spare capacity.",
    "<b>Demand variability</b>: I used the case's own assumption &mdash; 20% coefficient of variation for "
    "fast-movers (top 20% of SKUs by quantity), 10% for the rest &mdash; rather than each SKU's empirical "
    "6-month standard deviation. With only 173 days of history and many SKUs selling in small, irregular "
    "batches, an empirical per-SKU estimate would be too noisy to design a building around.",
])
p("Max Stock (order-up-to level) = Avg Daily Demand &times; (R+L) + z &times; CV &times; Avg Daily Demand &times; &radic;(R+L), "
  "with z = 1.645 at 95% fill and z = 2.576 at 99.5%. &ldquo;Inventory cost&rdquo; below is the working capital tied up in "
  "stock at that max-stock level (max stock &times; MRP), since that's the figure a fill-rate decision actually "
  "changes; I've also shown an annualized holding-cost view assuming a 20% p.a. carrying-cost rate &mdash; a "
  "standard rule of thumb for footwear/apparel, which carries more obsolescence risk than staple goods.")
img(f"{V}/03_service_level_comparison.png", caption="Max stock and inventory value at 95% vs. 99.5% service fill, current sales base.")
h2("Result")
story.append(make_table([
    ["Service<br/>fill", "Max stock<br/>(pairs)", "Safety stock<br/>(pairs)", "Inventory value<br/>(INR)", "Annual holding<br/>cost (INR)"],
    ["95%", "16,054", "825", "1,04,56,327", "20,91,265"],
    ["99.5%", "16,521", "1,291", "1,07,61,719", "21,52,344"],
], col_widths=[0.75*inch, 1.1*inch, 1.1*inch, 1.55*inch, 1.5*inch], fontsize=8.3))
story.append(Spacer(1,6))
p("Moving from 95% to 99.5% fill only adds about 3% to both stock and capital tied up. That's a smaller jump "
  "than the service-level improvement might suggest, and it's not a coincidence: the extra requirement only "
  "loads onto the safety-stock component, which is a minority of the order-up-to level &mdash; most of the "
  "stock is base pipeline inventory covering the 25-day review-plus-lead-time cycle, and that part doesn't "
  "move with the target fill rate at all. Practically, this means Hesol can buy a meaningfully tighter "
  "service level for very little extra inventory investment.")
story.append(make_table([
    ["Segment", "SKUs", "Max stock (pairs, @95%)", "Inventory value (INR, @95%)"],
    ["Fast-movers (top 20%)", "791", "10,485", "69,11,263"],
    ["Rest", "3,163", "5,569", "35,45,064"],
], col_widths=[1.7*inch, 0.8*inch, 1.9*inch, 2*inch]))
rule()

# =========================================================================
# 2. 2-YEAR GROWTH PROJECTION
# =========================================================================
h1("2. Two-Year Growth Projection")
p("Same model, held at 95% fill, but each SKU's average daily demand is grown compounded for two years: "
  "25%/year for fast-movers (&times;1.5625 cumulative), 5%/year for the rest (&times;1.1025 cumulative). Lead "
  "time and demand-variability assumptions don't change &mdash; there's no reason to think either shifts just "
  "because volume grows.")
img(f"{V}/04_growth_projection.png", caption="Current (Y0) vs. 2-year-out (Y2) max stock and inventory value, at 95% fill.")
story.append(make_table([
    ["", "Max stock (pairs)", "Inventory value (INR)"],
    ["Today (Y0)", "16,054", "1,04,56,327"],
    ["2 years out (Y2)", "22,522", "1,47,07,282"],
    ["Change", "+40.3%", "+40.7%"],
], col_widths=[1.6*inch, 2*inch, 2.2*inch]))
story.append(Spacer(1,6))
p("A 40% increase in required stock and capital, even though blended volume growth is smaller than that "
  "on its own &mdash; the fast-movers compounding at 25%/year for two years (56% cumulative) pull the total up "
  "disproportionately, since that segment already carries about two-thirds of total inventory value. This "
  "is the number that sizes the storage system in the next section, and it's also the reference point "
  "for anyone at Hesol asking &ldquo;how much working capital does this growth plan actually require.&rdquo;")
rule()

# =========================================================================
# 3. STORAGE AREA & MHE
# =========================================================================
h1("3. Storage Area &amp; Material Handling Equipment")
h2("The fixed constraints")
p("A box is 30 &times; 15 &times; 20 cm, stored flat (length &times; width down), stacked no more than 5 high &mdash; "
  "1.0 m per stack. The warehouse gets a 4:1 length-to-width ratio and 16 ft (4.88 m) of clear height. And "
  "critically: <b>one SKU per location</b> &mdash; a location can't mix SKUs, though a SKU can span several "
  "locations. That last rule is really what shapes this whole section: a &ldquo;location&rdquo; is one footprint "
  "spot at one shelf tier, holding up to 5 stacked boxes of a single SKU. A SKU needing more than 5 pairs "
  "doesn't get a taller stack (capped at 5) &mdash; it gets another location, which is exactly how the spare "
  "3.88 m of ceiling above that first 1.0 m stack earns its keep: more shelf tiers means more locations, "
  "each potentially holding a different SKU, stacked vertically above one another.")
p(f"At the Year-2, 95%-fill max stock level, Hesol's 3,954 SKUs need <b>7,114 storage locations</b> in total.")
h2("Three ways to use the height")
bullets([
    "<b>Option A &mdash; ground-level static shelving, 1 tier.</b> Cheapest per location, but uses only about "
    "1.0&ndash;1.2 m of a 4.88 m ceiling. Everything above that is wasted volume.",
    "<b>Option B &mdash; two-level mezzanine, static bin shelving, 4 tiers total (2 per floor).</b> A steel-deck "
    "mezzanine floor partway up the building, with hand-pick shelving on both the ground floor and the "
    "mezzanine. Fully manual, walk-and-pick, connected by stairs &mdash; a good fit for Hesol's operation, "
    "which is genuinely each-pick (orders of 1&ndash;3 pairs) rather than bulk/pallet movement.",
    "<b>Option C &mdash; high-bay narrow-aisle racking with order-picker trucks, 4 tiers in one tall bay.</b> "
    "Narrower aisles push density even higher than Option B, but it needs specialised (and expensive) "
    "order-picker trucks, and for this pick profile &mdash; small, frequent, single-SKU picks &mdash; a "
    "truck-based each-pick is slower per pick than walking a mezzanine floor. More capital for a "
    "productivity downgrade.",
])
img(f"{V}/05_storage_options.png", caption="Footprint required vs. capital cost, for each storage/MHE option.")
story.append(make_table([
    ["Option", "Tiers", "Footprint (sqft)", "CAPEX (INR)"],
    ["A. Ground-level static shelving", "1", "8,204", "41,82,700"],
    ["B. 2-level mezzanine (selected)", "4", "2,051", "61,31,245"],
    ["C. High-bay + order pickers", "4", "1,723", "1,60,15,300"],
], col_widths=[2.3*inch, 0.7*inch, 1.5*inch, 1.6*inch]))
story.append(Spacer(1,6))
p("<b>Selected: Option B.</b> It needs a quarter of Option A's footprint for about 47% more capex &mdash; and "
  "building footprint (land plus shell construction) is the harder, more expensive constraint to change "
  "later, versus a one-time racking-and-mezzanine spend. Option C shaves another 330 sqft off the footprint "
  "but at 2.6x Option B's capex, plus a pick-productivity penalty that doesn't fit how Hesol actually picks "
  "orders. Option B is the sensible middle: it uses the ceiling height Hesol is paying for in the shell "
  "construction anyway, without over-investing in equipment the order profile doesn't need.")
rule()

# =========================================================================
# 4. THROUGHPUT & PROCESSING AREA
# =========================================================================
story.append(PageBreak())
h1("4. Maximum Lines/Day and Processing Area")
p("There's a structural asymmetry in this operation that's easy to miss on a first read of the brief: "
  "inbound arrives <b>once a week</b>, but outbound ships <b>every day</b>. That means an entire week's "
  "replenishment has to be unloaded, quality-checked (20% sample), and put away inside a single 6-hour "
  "inbound window on whichever day the truck shows up &mdash; while outbound runs daily, inside a 4-hour "
  "window, at that day's actual order volume. For capacity planning I took the conservative view that the "
  "inbound day could land on a peak sales day &mdash; worth designing for, since a building that can't "
  "handle its worst realistic day isn't really sized correctly.")
story.append(make_table([
    ["", "Avg units/day", "Peak units/day", "Weekly inbound (1 shipment)", "Max lines/day (In+Out)"],
    ["Today (Y0)", "609", "1,546", "4,264", "5,810"],
    ["2 years out (Y2)", "853", "2,164", "5,968", "8,132"],
], col_widths=[1.3*inch, 1*inch, 1*inch, 1.6*inch, 1.4*inch]))
story.append(Spacer(1,6))
p("Cycle times come straight from the Key Information section. Inbound: unload (3s) + quality check "
  "(15s, but only 20% of boxes get checked, so 3s on average) + put-away (3s) = <b>9 seconds/box, average</b>. "
  "Outbound: pick (10s) + pack (20s) + ship (10s) = <b>40 seconds/line</b> &mdash; treating a line as a box is a "
  "safe simplification here, since over 99% of order lines in the data are for a single pair.")
p(f"Running the Year-2 numbers through those cycle times and the 6-hour/4-hour windows: 3 inbound "
  "workstations and 7 outbound workstations. At roughly 45 sqft per inbound station (unload/QC/put-away "
  "bench plus immediate aisle) and 55 sqft per outbound station (pick-to-cart, pack bench, ship staging), "
  "plus a 25% buffer for received-but-not-yet-put-away and packed-but-not-yet-shipped staging, that comes "
  "to <b>650 sqft of processing area</b> (135 sqft inbound, 385 sqft outbound, before the buffer).")
rule()

# =========================================================================
# 5. RETURNS SPACE
# =========================================================================
h1("5. Returns Space")
p("2% of sales come back and sit in the warehouse up to 15 days before bulk liquidation. At steady state "
  "that means roughly 15 days' worth of returns is on hand at any given time &mdash; at Year-2 volumes, about "
  "17 pairs/day coming back, or 256 pairs on hand. Given how small that volume is relative to the main "
  "inventory (256 pairs vs. 22,522), returns don't need per-SKU addressed locations the way primary stock "
  "does &mdash; they're staged by liquidation batch/date instead, so simple ground-level stacking (no "
  "mezzanine) is enough: <b>60 sqft.</b>")
rule()

# =========================================================================
# 6. STAFFING & OFFICE
# =========================================================================
h1("6. Headcount &amp; Office Size")
p("Inbound and outbound headcount fall straight out of the workstation counts from Section 4 &mdash; each "
  "workstation is roughly one worker for the relevant window. Returns volume (17 pairs/day) is too small "
  "to justify a dedicated role, so it's folded into a small inventory-control team that also handles "
  "replenishment and cycle counting, sized at roughly 1 associate per 2,500 storage locations (a standard "
  "rule of thumb for pick-location upkeep). Management follows a typical 15:1 span of control, plus one "
  "warehouse manager and one admin/EHS coordinator.")
story.append(make_table([
    ["Role", "Headcount", "Basis"],
    ["Inbound crew", "3", "Shipment-day workload / 6h window"],
    ["Outbound crew", "7", "Daily, sized to peak-day volume / 4h window"],
    ["Inventory / replenishment / cycle-count (incl. returns)", "3", "~1 per 2,500 locations"],
    ["Shift supervisor", "1", "15:1 span of control over 13 associates"],
    ["Warehouse manager", "1", "&mdash;"],
    ["Admin / EHS coordinator", "1", "&mdash;"],
    ["Total", "16", "&mdash;"],
], col_widths=[3*inch, 1*inch, 2.5*inch]))
story.append(Spacer(1,6))
p("Office/admin sizing follows headcount directly: 100 sqft per management/admin desk (including a share "
  "of common space), 15 sqft per total headcount for lockers/break-room allocation, plus a 150 sqft meeting "
  "room. That comes to <b>690 sqft.</b>")
rule()

# =========================================================================
# 7. TOTAL WAREHOUSE SIZE
# =========================================================================
story.append(PageBreak())
h1("7. Total Warehouse Size")
p("Adding up every zone sized so far, plus a 20% circulation allowance for the main aisles connecting "
  "zones, cross-aisles, fire egress routes, and structural column clearances that don't belong to any one "
  "functional area:")
story.append(make_table([
    ["Zone", "Area (sqft)"],
    ["Storage (2-level mezzanine)", "2,051"],
    ["Processing &mdash; inbound + outbound", "650"],
    ["Returns", "60"],
    ["Office / admin", "690"],
    ["Docks &amp; staging", "1,800"],
    ["Circulation allowance (20%)", "1,050"],
    ["Total", "6,301"],
], col_widths=[3.5*inch, 1.5*inch]))
story.append(Spacer(1,6))
p("At the mandated 4:1 length-to-width ratio, that's a building roughly <b>159 ft &times; 40 ft</b>. That's a "
  "modest footprint, and it should be &mdash; at a projected ~850 pairs/day average by Year 2 (peaking past "
  "2,100 on a big day), this is a single-city, direct-to-customer footwear operation, not a national "
  "distribution hub. The mezzanine decision in Section 3 is the reason this number isn't four times larger: "
  "going with ground-level-only shelving would have added roughly 6,150 sqft to this footprint, which at "
  "typical shell-construction rates would have dwarfed the capex saved by skipping the mezzanine.")
rule()

# =========================================================================
# 8. DOCKS & FLEET
# =========================================================================
h1("8. Docks &amp; Delivery Fleet")
p("Four delivery cutoffs a day (10am, 12pm, 2pm, 4pm), evenly loaded, with customers split 40% within "
  "15 km, 40% within 16&ndash;30 km, and the remaining 20% out to 50 km. Different distance bands really do "
  "call for different vehicles here: a short hyperlocal drop doesn't need the range or cargo capacity a "
  "50 km run does, and using an oversized vehicle for short hops just adds cost without adding capability.")
story.append(make_table([
    ["Zone", "Boxes/cutoff (peak day, Y2)", "Volume (cbm)", "Weight (kg)", "Vehicle", "Vehicles needed"],
    ["≤15 km", "216", "1.95", "32.5", "Electric 3-wheeler cargo loader", "2"],
    ["16–30 km", "216", "1.95", "32.5", "Mini-LCV (Tata Ace class)", "1"],
    ["31–50 km", "108", "0.97", "16.2", "LCV pickup (Bolero Pickup class)", "1"],
], col_widths=[0.7*inch, 1.3*inch, 0.8*inch, 0.7*inch, 1.8*inch, 1*inch], fontsize=8))
story.append(Spacer(1,6))
p("Every zone is volume-bound rather than weight-bound &mdash; footwear boxes are light, so cubic capacity "
  "runs out before payload does, which is exactly why the vehicle choice above leans on 3-wheelers and "
  "mini-LCVs rather than heavier trucks. Four vehicles are needed at the busiest single cutoff; I'd "
  "recommend owning or leasing <b>5</b> (one spare, for reliability), since the same fleet can realistically "
  "cover all four cutoffs given the 2-hour gaps between them and round-trip times well under that on these "
  "distance bands.")
p("On the inbound side, a week's replenishment (~5,968 boxes at Year 2) comes to about 53.7 cbm &mdash; just "
  "under one 20ft truck's usable capacity, so I'd plan for 1 truck/week, arriving within the 6-hour inbound "
  "window.")
story.append(KeepTogether([make_table([
    ["", "Count", "Basis"],
    ["Outbound docks", "4", "Concurrent vehicles needed at the busiest cutoff"],
    ["Inbound docks", "2", "1 truck/week + 1 for schedule flexibility within the 6h window"],
    ["Total docks", "6", "&mdash;"],
    ["Delivery fleet", "5 vehicles", "2 e-cart, 1 mini-LCV, 1 pickup, +1 spare"],
], col_widths=[1.8*inch, 1.3*inch, 3.4*inch])]))
rule()

# =========================================================================
# 9. BLOCK LAYOUT
# =========================================================================
story.append(PageBreak())
h1("9. Block Layout &amp; Material Flow")
p("The layout below follows the material flow left to right &mdash; inbound docks and processing, into "
  "storage, out through outbound processing and docks &mdash; with returns and office space tucked against "
  "the inbound and outbound processing zones respectively, out of the main flow path. Docks sit on the "
  "length (long) side only, as the brief requires.")
img(f"{V}/06_block_layout.png", width=6.9*inch, caption="Block layout, 159 ft x 40 ft building footprint, material flow left (inbound) to right (outbound).")
p("The centre of the building is the storage zone &mdash; the 2-level mezzanine described in Section 3. It's "
  "drawn here as a single footprint because the mezzanine's second level sits directly above the ground "
  "floor within that same zone; it doesn't consume additional length or width, only height, which is "
  "exactly the point of choosing it.")
rule()

# =========================================================================
# 10. CAPEX & OPEX
# =========================================================================
h1("10. CAPEX &amp; OPEX for Facility Start-Up")
p("Figures below are documented, illustrative market-rate assumptions rather than vendor quotes &mdash; "
  "construction and equipment pricing weren't part of the dataset provided, and the brief explicitly "
  "allows reasonable, clearly-explained assumptions where real data isn't available. This is <i>facility</i> "
  "OPEX only (staff, utilities, maintenance, insurance) &mdash; it does not re-count the inventory carrying "
  "cost already quantified in Sections 1&ndash;2.")
story.append(KeepTogether([
    Paragraph("CAPEX (one-time, facility start-up)", styles["H2"]),
    make_table([
        ["Item", "INR"],
        ["Civil shell + MEP + fire (incl. mezzanine deck loading)", "1,38,62,825"],
        ["Racking / bin shelving + mezzanine deck + hand trolleys", "61,31,245"],
        ["Office fit-out", "8,28,000"],
        ["Dock equipment (levelers/doors/seals)", "15,00,000"],
        ["Misc. MHE (pallet truck, wrap machine, scale)", "3,00,000"],
        ["WMS software + barcode/scanning hardware", "15,00,000"],
        ["Delivery fleet (5 vehicles incl. 1 spare)", "31,00,000"],
        ["Total CAPEX", "2,72,22,069"],
    ], col_widths=[4*inch, 2*inch]),
]))
story.append(Spacer(1,8))
story.append(KeepTogether([
    Paragraph("OPEX (annual, facility operations)", styles["H2"]),
    make_table([
        ["Item", "INR / year"],
        ["Staff cost (all roles, loaded)", "51,36,000"],
        ["Utilities (power, MHE charging)", "3,78,077"],
        ["Maintenance (racking / MHE / fleet, ~4% of relevant capex)", "4,41,250"],
        ["Insurance (~1.5% of total capex)", "4,08,331"],
        ["Total annual OPEX", "63,63,658"],
    ], col_widths=[4*inch, 2*inch]),
]))
story.append(Spacer(1, 8))
p("Roughly <b>INR 2.72 crore</b> to build and equip the facility, and about <b>INR 64 lakh a year</b> to run it. "
  "For a ~6,300 sqft mezzanine-equipped warehouse handling a projected ~850 pairs/day average two years "
  "out, that's a proportionate scale of investment &mdash; and the mezzanine call from Section 3 is still "
  "paying off here: skipping it would have meant a much larger civil-construction bill (the single "
  "largest CAPEX line) to build the ~6,150 extra sqft that Option A would have required.")
rule()

# =========================================================================
# APPENDIX: ASSUMPTIONS
# =========================================================================
story.append(PageBreak())
h1("Appendix: Assumptions Log")
p("Everything in this design that wasn't handed to me directly in the brief is listed here, with the "
  "reasoning. Nothing above is a black box.")
assumptions = [
    ("Lead time used", "18 days (upper end of the given 15&ndash;18 day range) &mdash; conservative on purpose, since this feeds a space/construction decision."),
    ("Demand variability", "20% CV for fast-movers, 10% for the rest &mdash; taken directly from the brief rather than computed empirically, given limited and lumpy 6-month history per SKU."),
    ("Holding cost rate", "20% p.a. of inventory value &mdash; standard rule of thumb for footwear/apparel retail given above-average fashion/obsolescence risk."),
    ("Storage location capacity", "5 boxes/pairs per location (the given stacking limit); additional stock for a SKU requires additional locations, not taller stacks."),
    ("Storage aisle/utilization factor", "42% net-to-gross for pedestrian bin-shelving (Options A/B); 50% for narrow-aisle high-bay (Option C) &mdash; standard planning ranges for each shelving type."),
    ("Mezzanine tier height", "~2.2 m clear per floor (2 floors), fitting within the 4.88 m (16 ft) usable height including deck structure."),
    ("Weekly inbound volume", "Approximated as average weekly consumption (steady-state replenishment)."),
    ("Peak-to-average ratio", "2.54x, observed in the 6-month sales history, held constant when projecting to Year 2."),
    ("Outbound line = box", "Over 99% of order lines in the raw data are for a single pair, so a line and a box are treated as equivalent for cycle-time and vehicle-loading purposes."),
    ("Inventory-control staffing ratio", "~1 associate per 2,500 storage locations."),
    ("Management span of control", "~15 associates per shift supervisor, plus 1 warehouse manager and 1 admin/EHS coordinator."),
    ("Construction &amp; equipment costs", "Illustrative INR rates (shell/MEP per sqft, racking per location, vehicle unit costs, etc.) &mdash; documented assumptions, not vendor quotes."),
]
for k, v in assumptions:
    story.append(Paragraph(f"<b>{k}.</b> {v}", styles["Body"]))

# =========================================================================
# BUILD with header/footer
# =========================================================================
def on_page(canvas_obj, doc):
    canvas_obj.saveState()
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.setFillColor(GRAY)
    if doc.page > 1:
        canvas_obj.drawString(0.75*inch, 0.5*inch, "Hesol Footwear — Warehouse Design Report")
        canvas_obj.drawRightString(LETTER[0]-0.75*inch, 0.5*inch, f"Page {doc.page}")
        canvas_obj.setStrokeColor(colors.HexColor("#dddddd"))
        canvas_obj.line(0.75*inch, 0.68*inch, LETTER[0]-0.75*inch, 0.68*inch)
    canvas_obj.restoreState()

doc = SimpleDocTemplate("../report/Hesol_Warehouse_Design_Report.pdf", pagesize=LETTER,
                         topMargin=0.85*inch, bottomMargin=0.85*inch, leftMargin=0.75*inch, rightMargin=0.75*inch,
                         title="Hesol Footwear - Warehouse Design Report", author="Maunika Talluri")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("PDF report built.")
