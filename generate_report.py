"""
generate_report.py  —  Creates the BazarBondhu project report as a .docx file
Run: python generate_report.py
"""
import os, sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE   = os.path.dirname(os.path.abspath(__file__))
IMG    = os.path.join(BASE, "images")
UPLOAD = os.path.join(BASE)   # converted PNGs are in the project root
OUT    = os.path.join(BASE, "BazarBondhu_Project_Report.docx")

SCREEN_HERO   = os.path.join(BASE, "screen_hero.png")
SCREEN_AI     = os.path.join(BASE, "screen_adv_ai.png")
SCREEN_ERROR  = os.path.join(BASE, "screen_error.png")

# ── colour palette ────────────────────────────────────────────────────────────
GREEN_DARK  = RGBColor(0x14, 0x53, 0x2D)   # #14532D
GREEN_MID   = RGBColor(0x16, 0xA3, 0x4A)   # #16A34A
GREEN_LIGHT = RGBColor(0xDC, 0xFC, 0xE7)   # #DCFCE7
BLACK       = RGBColor(0x0F, 0x17, 0x2A)   # near-black
GREY        = RGBColor(0x6B, 0x85, 0x60)   # muted green-grey


# ── helpers ───────────────────────────────────────────────────────────────────
def set_cell_bg(cell, hex_color: str):
    """Fill a table cell with a solid background colour."""
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    tcPr.append(shd)


def add_heading(doc, text, level=1, color=None):
    """Add a styled heading."""
    p = doc.add_heading(text, level=level)
    run = p.runs[0]
    run.font.color.rgb = color or GREEN_DARK
    if level == 1:
        run.font.size = Pt(18)
        run.bold = True
    elif level == 2:
        run.font.size = Pt(14)
        run.bold = True
        run.font.color.rgb = GREEN_MID
    else:
        run.font.size = Pt(12)
        run.bold = True
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after  = Pt(6)
    return p


def add_para(doc, text, bold_parts=None, italic=False, color=None, size=11, space_after=8):
    """Add a paragraph with optional inline bold spans."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after  = Pt(space_after)
    p.paragraph_format.space_before = Pt(2)
    if bold_parts is None:
        run = p.add_run(text)
        run.font.size = Pt(size)
        if italic:   run.italic = True
        if color:    run.font.color.rgb = color
    else:
        # bold_parts: list of (text, is_bold)
        for part, is_bold in bold_parts:
            r = p.add_run(part)
            r.font.size = Pt(size)
            r.bold = is_bold
            if color: r.font.color.rgb = color
    return p


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.left_indent  = Cm(0.5 + level * 0.5)
    run = p.add_run(text)
    run.font.size = Pt(11)
    return p


def insert_image(doc, path, caption="", width=5.5):
    """Insert an image if it exists, with an optional caption."""
    if path and os.path.exists(path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(path, width=Inches(width))
        if caption:
            cp = doc.add_paragraph(caption)
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.runs[0].italic = True
            cp.runs[0].font.size = Pt(9)
            cp.runs[0].font.color.rgb = GREY
            cp.paragraph_format.space_after = Pt(12)
    else:
        # placeholder box
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_bg(cell, "F0FDF4")
        cell.width = Inches(width)
        cp = cell.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cp.add_run(f"[Screenshot: {caption}]")
        r.font.size   = Pt(10)
        r.italic      = True
        r.font.color.rgb = GREY
        cp.paragraph_format.space_before = Pt(20)
        cp.paragraph_format.space_after  = Pt(20)
        if caption:
            lp = doc.add_paragraph(caption)
            lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            lp.runs[0].italic = True
            lp.runs[0].font.size = Pt(9)
            lp.runs[0].font.color.rgb = GREY
            lp.paragraph_format.space_after = Pt(12)


def add_colored_box(doc, text, bg="DCFCE7", border_color=None):
    """A highlighted callout box (single-cell table)."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, bg)
    cell.paragraphs[0].clear()
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after  = Pt(6)
    p.paragraph_format.left_indent  = Cm(0.4)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def section_divider(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run("─" * 80)
    run.font.size  = Pt(8)
    run.font.color.rgb = RGBColor(0xA7, 0xF3, 0xD0)


# ═══════════════════════════════════════════════════════════════════════════════
# BUILD DOCUMENT
# ═══════════════════════════════════════════════════════════════════════════════
doc = Document()

# Page margins
for sec in doc.sections:
    sec.top_margin    = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin   = Cm(3.0)
    sec.right_margin  = Cm(2.5)

# Default paragraph font
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = Pt(11)


# ─── TITLE PAGE ───────────────────────────────────────────────────────────────
tp = doc.add_paragraph()
tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
tp.paragraph_format.space_before = Pt(60)
r = tp.add_run("🛒")
r.font.size = Pt(36)

t1 = doc.add_paragraph()
t1.alignment = WD_ALIGN_PARAGRAPH.CENTER
r1 = t1.add_run("BazarBondhu")
r1.font.size  = Pt(36)
r1.bold       = True
r1.font.color.rgb = GREEN_DARK

t2 = doc.add_paragraph()
t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r2 = t2.add_run("AI-Powered Grocery Price Intelligence & Budget Planner\nfor Bangladesh")
r2.font.size  = Pt(16)
r2.font.color.rgb = GREEN_MID

doc.add_paragraph().paragraph_format.space_after = Pt(30)

t3 = doc.add_paragraph()
t3.alignment = WD_ALIGN_PARAGRAPH.CENTER
r3 = t3.add_run("Project Report")
r3.font.size  = Pt(14)
r3.bold       = True
r3.font.color.rgb = BLACK

doc.add_paragraph()
t4 = doc.add_paragraph()
t4.alignment = WD_ALIGN_PARAGRAPH.CENTER
r4 = t4.add_run("November 2026  |  Python · Streamlit · Machine Learning")
r4.font.size  = Pt(11)
r4.italic     = True
r4.font.color.rgb = GREY

doc.add_page_break()


# ─── TABLE OF CONTENTS (manual) ───────────────────────────────────────────────
add_heading(doc, "Table of Contents", level=1, color=GREEN_DARK)
toc_items = [
    ("1.", "Introduction"),
    ("2.", "Problem Statement"),
    ("3.", "Objectives"),
    ("4.", "Data Source"),
    ("5.", "Methodology"),
    ("6.", "Evaluation"),
    ("7.", "Results and Discussion"),
    ("8.", "Conclusion"),
]
for num, title in toc_items:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(f"  {num}  {title}")
    r.font.size = Pt(12)
doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
# 1. INTRODUCTION
# ═══════════════════════════════════════════════════════════════════════════════
add_heading(doc, "1. Introduction", level=1)

add_para(doc,
    "Food security and affordability are two of the most pressing concerns for millions of "
    "Bangladeshi families every day. Whether it is a mother planning her household's weekly "
    "grocery run in Dhaka or a farmer's family in Sylhet trying to stretch a modest income "
    "across a full week's meals, the challenge is the same: how do you buy the most nutritious "
    "food for the least money — and how do you know whether the price you are paying is fair?")

add_para(doc,
    "BazarBondhu (Bengali: বাজার বন্ধু, meaning 'Market Friend') is an open-source, offline-capable "
    "desktop application that puts the power of artificial intelligence directly in the hands of "
    "everyday Bangladeshi consumers. Built entirely in Python and Streamlit, it requires no "
    "internet connection after installation — making it suitable for use in rural areas with "
    "limited connectivity.")

add_para(doc,
    "The application combines real market price data from across all eight divisions and 64 "
    "districts of Bangladesh with seven distinct machine-learning models. Together these tools "
    "let users browse current prices, build optimized grocery budgets, spot unfair pricing, "
    "forecast future price trends, and discover nutritionally equivalent cheaper alternatives — "
    "all through a clean, bilingual (English and Bangla) interface that any family can navigate.")

add_colored_box(doc,
    "✅  BazarBondhu is designed to be fully offline — ideal for project showcasing, rural "
    "deployment, or any environment where internet access is unreliable.",
    bg="DCFCE7")

add_para(doc,
    "The project was developed as a complete, production-ready demonstration system that covers "
    "the full data-science pipeline: from raw CSV ingestion and preprocessing, through linear "
    "programming optimization and reinforcement learning, to an interactive web-based UI with "
    "bilingual support. It is equally suited as an academic project submission and as a "
    "real-world prototype for deployment.")

# Hero screenshot
insert_image(doc,
    SCREEN_HERO,
    "Figure 1 – BazarBondhu hero landing screen with district selection",
    width=5.5)

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
# 2. PROBLEM STATEMENT
# ═══════════════════════════════════════════════════════════════════════════════
add_heading(doc, "2. Problem Statement", level=1)

add_para(doc,
    "Food price volatility is a systemic problem in Bangladesh. According to the Department "
    "of Agricultural Marketing (DAM), prices for essential commodities can vary by as much as "
    "30–40% across districts within the same week. Consumers in remote districts often have no "
    "way to know whether they are being overcharged, and low-income families lack the tools to "
    "plan nutritious meals within a fixed budget.")

add_para(doc, "The specific problems this project addresses are:")

problems = [
    ("Price opacity:", " Consumers cannot easily compare prices across districts or verify whether a quoted price is fair."),
    ("Poor budget planning:", " Families spend more than necessary because they do not know which combination of foods gives the best nutritional return for their money."),
    ("Nutritional blind spots:", " Low-income shoppers often sacrifice nutritional quality when stretching a tight budget, without knowing cheaper alternatives exist."),
    ("Data inaccessibility:", " Official price data is published in dense government reports that ordinary consumers cannot use."),
    ("No AI tools for local context:", " Most AI nutrition and budgeting tools are designed for Western markets and do not reflect Bangladeshi foods, units (seer, pao, maund), or local market dynamics."),
    ("Language barrier:", " Most digital tools are English-only, excluding the majority of Bengali-speaking users."),
]
for bold, rest in problems:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(5)
    r1 = p.add_run(bold)
    r1.bold = True
    r1.font.size = Pt(11)
    r2 = p.add_run(rest)
    r2.font.size = Pt(11)

add_para(doc,
    "Taken together, these gaps mean that the families who most need help making smart food "
    "choices are the least equipped to do so. BazarBondhu directly addresses each of these "
    "gaps with targeted, data-driven features.")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
# 3. OBJECTIVES
# ═══════════════════════════════════════════════════════════════════════════════
add_heading(doc, "3. Objectives", level=1)

add_para(doc,
    "The primary objective of BazarBondhu is to democratize access to food price intelligence "
    "and AI-driven nutrition planning for Bangladeshi households. The specific objectives are:")

objectives = [
    "Build a searchable, district-level market price browser covering 32 food items across all 64 districts of Bangladesh.",
    "Implement a Linear Programming (LP) budget optimizer that calculates the cheapest nutritionally complete grocery basket for any family size and budget.",
    "Deploy a Reinforcement Learning (RL) agent that generates varied, realistic weekly meal plans — balancing cost, nutrition, and food diversity.",
    "Train and expose seven machine-learning models (anomaly detection, price forecasting, neural network, market clustering, meal recommendation, receipt scanning, and price alerting) for user-facing analysis.",
    "Provide a fair-price checker that tells users in real time whether a quoted price is within the normal range for their district.",
    "Support both English and Bangla (Bengali) throughout the interface, making the tool accessible to all literacy levels.",
    "Package the application for fully offline use — launchable with a single double-click on any Windows PC.",
    "Allow users to upload their own price data (CSV) to keep the system current without developer involvement.",
]
for i, obj in enumerate(objectives, 1):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(f"{obj}")
    r.font.size = Pt(11)

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
# 4. DATA SOURCE
# ═══════════════════════════════════════════════════════════════════════════════
add_heading(doc, "4. Data Source", level=1)

add_para(doc,
    "The price data used in BazarBondhu is sourced from the Department of Agricultural "
    "Marketing (DAM), Government of Bangladesh — the same official body that publishes "
    "the weekly commodity price bulletins used by policymakers, NGOs, and researchers "
    "across the country.")

add_heading(doc, "4.1  Dataset Characteristics", level=2)

# Data table
tbl = doc.add_table(rows=6, cols=2)
tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
tbl.style = "Table Grid"
headers = ["Attribute", "Details"]
rows_data = [
    ["Source", "Department of Agricultural Marketing (DAM), Bangladesh"],
    ["Geographic Coverage", "8 divisions, 64 districts across Bangladesh"],
    ["Food Items", "32 essential commodities (staples, proteins, vegetables, oils, spices)"],
    ["Price Field", "Price in BDT (Bangladeshi Taka) per standard purchase unit (kg, litre, piece)"],
    ["Date Field", "Monthly price recording date (price_date)"],
    ["Markets Field", "Number of markets surveyed per district for each item"],
]
for i, (attr, val) in enumerate(rows_data):
    row = tbl.rows[i]
    row.cells[0].text = attr
    row.cells[1].text = val
    set_cell_bg(row.cells[0], "DCFCE7" if i % 2 == 0 else "F0FDF4")
    for cell in row.cells:
        for para in cell.paragraphs:
            for run in para.runs:
                run.font.size = Pt(10)
doc.add_paragraph().paragraph_format.space_after = Pt(8)

add_heading(doc, "4.2  Food Categories", level=2)
add_para(doc, "The 32 food items span six nutritional groups:")
categories = [
    ("Staples (4 items):", " Rice, wheat flour, potatoes — the caloric backbone of Bangladeshi diets."),
    ("Proteins (6 items):", " Lentils, eggs, chicken, fish, beef, dried fish — covering both animal and plant protein sources."),
    ("Vegetables (14 items):", " Spinach, bottle gourd, eggplant, tomato, papaya, pumpkin, and more — micronutrient-rich seasonal vegetables."),
    ("Oils (2 items):", " Soybean oil and palm oil — essential for caloric density and fat-soluble vitamins."),
    ("Spices (4 items):", " Onion, garlic, green chilli, turmeric — flavour and minor micronutrient contributors."),
    ("Others (2 items):", " Sugar, banana — supplementary energy sources."),
]
for bold, rest in categories:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    r1 = p.add_run(bold); r1.bold = True; r1.font.size = Pt(11)
    r2 = p.add_run(rest); r2.font.size = Pt(11)

add_heading(doc, "4.3  Nutrition Values", level=2)
add_para(doc,
    "Nutritional values (energy in kcal, protein, carbohydrates, fat, and dietary fibre "
    "per 100 g of edible food) are drawn from standard food composition tables and cross-checked "
    "against the Bangladesh Food Composition Table (BFCT). They account for edible yield "
    "(e.g., bone removal in chicken, shell in eggs) to give accurate per-purchase-unit values. "
    "These are stored in nutrition.py and serve as the constraint coefficients in the "
    "Linear Programming optimizer.")

add_colored_box(doc,
    "📸  Figure 2 – BazarBondhu displays real food photos (rice, eggs, chicken, fish, etc.) "
    "as card thumbnails inside the Market tab grid. Photos are stored in the images/ folder "
    "of the project and rendered via base64 embedding in the Streamlit HTML.",
    bg="F0FDF4")

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════════
# 5. METHODOLOGY
# ═══════════════════════════════════════════════════════════════════════════════
add_heading(doc, "5. Methodology", level=1)

add_para(doc,
    "BazarBondhu uses a layered architecture that separates data ingestion, AI modelling, "
    "and the user interface into discrete, independently testable modules. The diagram below "
    "summarises the data and control flow.")

# Architecture diagram (text-based since we can't embed SVG in docx)
add_colored_box(doc,
    "System Architecture (simplified):\n\n"
    "  prices.csv  ──►  data.py (load & cache)  ──►  planner.py (LP optimizer)\n"
    "                                           ──►  ml.py (AI models: GBR, KMeans, TF-IDF)\n"
    "                                           ──►  ml_advanced.py (IsoForest, Ridge, MLP, RL)\n"
    "                                           ──►  recommender.py (cosine similarity, RL agent)\n"
    "                                                    │\n"
    "                                                    ▼\n"
    "                                              app.py + ui.py  (Streamlit UI)\n"
    "                                              lang.py (EN / BN translations)",
    bg="F0FDF4")

add_heading(doc, "5.1  Data Preprocessing", level=2)
add_para(doc,
    "Raw price data is loaded from prices.csv via pandas in data.py. Preprocessing steps include:")
for step in [
    "Date parsing — price_date is parsed as a datetime object for temporal operations.",
    "Missing price imputation — for districts with no recorded price, a Gradient Boosting Regressor (GBR) trained on division, product category, and national median fills the gap.",
    "Unit normalisation — local Bangladeshi units (seer ≈ 0.933 kg, pao ≈ 0.233 kg, maund ≈ 37.32 kg) are mapped to SI units for consistent nutritional calculation.",
    "Edible yield adjustment — raw purchase quantities are multiplied by a per-food yield factor (e.g., 0.65 for chicken after deboning) to get the edible gram weight used in nutrition calculations.",
]:
    add_bullet(doc, step)

add_heading(doc, "5.2  Budget Optimizer — Linear Programming (LP)", level=2)
add_para(doc,
    "The core of the budget planning feature is a Linear Programming (LP) model solved by "
    "scipy.optimize.linprog with the HiGHS interior-point solver. The formulation is:")

add_colored_box(doc,
    "Minimize:     Σ (price_i × qty_i)                     [total grocery cost]\n\n"
    "Subject to:\n"
    "  • Σ (kcal_i × qty_i)    ≥  daily_kcal_need × days    [energy requirement]\n"
    "  • Σ (protein_i × qty_i) ≥  daily_protein_need × days [protein requirement]\n"
    "  • qty_i ≥ min_i  and  qty_i ≤ max_i                  [per-food bounds]\n"
    "  • qty_i ≥ 0                                           [non-negativity]",
    bg="F0FDF4")

add_para(doc,
    "Energy and protein requirements are calculated from WHO/FAO reference values: "
    "2,100 kcal/day for adults and 1,400 kcal/day for children, with 50 g and 30 g "
    "of protein respectively. Shadow prices from the LP solution are also surfaced in "
    "the AI Lab tab to show the marginal cost of each unit of nutrition.")

add_heading(doc, "5.3  Reinforcement Learning Diet Planner", level=2)
