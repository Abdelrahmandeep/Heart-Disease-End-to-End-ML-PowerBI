"""
DEPI Graduation Project — Premium Infographic PowerPoint Slide Generator
Generates a single 16:9 presentation slide summarizing the entire project.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import math

# ──────────────────────────────────────────────
# COLOR PALETTE
# ──────────────────────────────────────────────
PRIMARY      = RGBColor(0x1A, 0x23, 0x7E)  # Deep Blue
PRIMARY_LT   = RGBColor(0x28, 0x35, 0x93)
SECONDARY    = RGBColor(0x7C, 0x3A, 0xED)  # Purple
ACCENT       = RGBColor(0x06, 0xB6, 0xD4)  # Cyan
HIGHLIGHT    = RGBColor(0xF9, 0x73, 0x16)  # Orange
SUCCESS      = RGBColor(0x22, 0xC5, 0x5E)  # Green
PINK         = RGBColor(0xEC, 0x48, 0x99)  # Pink
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
BG_LIGHT     = RGBColor(0xF8, 0xF9, 0xFC)
TEXT_DARK     = RGBColor(0x1E, 0x29, 0x3B)
TEXT_MED      = RGBColor(0x47, 0x55, 0x69)
TEXT_LIGHT    = RGBColor(0x64, 0x74, 0x8B)
TEXT_MUTED    = RGBColor(0x94, 0xA3, 0xB8)
CARD_BORDER   = RGBColor(0xE2, 0xE8, 0xF0)

# Card accent colors (top border)
CARD_COLORS = [PRIMARY, SECONDARY, ACCENT, HIGHLIGHT, SUCCESS, PINK]

# ──────────────────────────────────────────────
# SLIDE SETUP
# ──────────────────────────────────────────────
prs = Presentation()
prs.slide_width  = Inches(13.333)  # 16:9
prs.slide_height = Inches(7.5)
slide_layout = prs.slide_layouts[6]  # Blank
slide = prs.slides.add_slide(slide_layout)

# Background
bg = slide.background
fill = bg.fill
fill.solid()
fill.fore_color.rgb = BG_LIGHT

# ──────────────────────────────────────────────
# HELPER FUNCTIONS
# ──────────────────────────────────────────────
def add_rect(left, top, width, height, fill_color=None, border_color=None, border_width=Pt(0.5), corner_radius=None):
    """Add a rounded rectangle shape."""
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.shadow.inherit = False
    if fill_color:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = border_width
    else:
        shape.line.fill.background()
    # Adjust corner radius
    if corner_radius is not None:
        shape.adjustments[0] = corner_radius
    else:
        shape.adjustments[0] = 0.04
    return shape

def add_textbox(left, top, width, height, text, font_size=12, bold=False, color=TEXT_DARK, alignment=PP_ALIGN.LEFT, font_name='Calibri'):
    """Add a text box with formatted text."""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def add_accent_bar(left, top, width, color, height=Pt(3)):
    """Add a thin colored accent bar above a card."""
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()
    return bar

# ──────────────────────────────────────────────
# MARGIN / SPACING CONSTANTS
# ──────────────────────────────────────────────
MARGIN_X = Inches(0.45)
MARGIN_Y = Inches(0.22)
SLIDE_W  = prs.slide_width
SLIDE_H  = prs.slide_height
INNER_W  = SLIDE_W - 2 * MARGIN_X

# ══════════════════════════════════════════════
#  SECTION 1: HEADER
# ══════════════════════════════════════════════
# DEPI Logo Block
logo_bg = add_rect(MARGIN_X, MARGIN_Y, Inches(0.55), Inches(0.55), fill_color=PRIMARY)
logo_bg.adjustments[0] = 0.06
add_textbox(MARGIN_X, MARGIN_Y + Pt(4), Inches(0.55), Inches(0.55),
            "DEPI", font_size=11, bold=True, color=WHITE, alignment=PP_ALIGN.CENTER, font_name='Calibri')

# Brand text
add_textbox(MARGIN_X + Inches(0.65), MARGIN_Y + Pt(1), Inches(2.5), Inches(0.3),
            "DEPI", font_size=16, bold=True, color=PRIMARY, font_name='Calibri')
add_textbox(MARGIN_X + Inches(0.65), MARGIN_Y + Pt(20), Inches(2.5), Inches(0.2),
            "Digital Egypt Pioneers Initiative", font_size=7.5, bold=False, color=TEXT_LIGHT, font_name='Calibri')

# Track badge
badge_x = SLIDE_W - MARGIN_X - Inches(2.2)
badge = add_rect(badge_x, MARGIN_Y + Pt(4), Inches(2.2), Inches(0.35), fill_color=SECONDARY)
badge.adjustments[0] = 0.5
add_textbox(badge_x, MARGIN_Y + Pt(5), Inches(2.2), Inches(0.35),
            "Track: Data Analyst Specialist", font_size=9, bold=True, color=WHITE, alignment=PP_ALIGN.CENTER, font_name='Calibri')

# Team 210 badge
team_x = badge_x - Inches(1.0)
team_badge = add_rect(team_x, MARGIN_Y + Pt(4), Inches(0.9), Inches(0.35), fill_color=WHITE, border_color=PRIMARY, border_width=Pt(1))
team_badge.adjustments[0] = 0.5
add_textbox(team_x, MARGIN_Y + Pt(5), Inches(0.9), Inches(0.35),
            "Team 210", font_size=9, bold=True, color=PRIMARY, alignment=PP_ALIGN.CENTER, font_name='Consolas')

# Group code badge
group_x = team_x - Inches(1.45)
group_badge = add_rect(group_x, MARGIN_Y + Pt(4), Inches(1.35), Inches(0.35), fill_color=WHITE, border_color=PRIMARY, border_width=Pt(1))
group_badge.adjustments[0] = 0.5
add_textbox(group_x, MARGIN_Y + Pt(5), Inches(1.35), Inches(0.35),
            "ALX4_DAT1_S4", font_size=9, bold=True, color=PRIMARY, alignment=PP_ALIGN.CENTER, font_name='Consolas')

# Separator line
sep = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, MARGIN_X, MARGIN_Y + Inches(0.65), INNER_W, Pt(1.2))
sep.fill.solid()
sep.fill.fore_color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
sep.line.fill.background()

# ══════════════════════════════════════════════
#  SECTION 2: TITLE
# ══════════════════════════════════════════════
title_y = MARGIN_Y + Inches(0.75)
add_textbox(MARGIN_X, title_y, INNER_W, Inches(0.4),
            "🫀  Heart Disease Diagnosis, Prediction & Analysis",
            font_size=21, bold=True, color=PRIMARY, alignment=PP_ALIGN.CENTER, font_name='Calibri')
add_textbox(MARGIN_X, title_y + Inches(0.35), INNER_W, Inches(0.25),
            "End-to-End Medical AI Decision Support System  ·  CDC BRFSS Dataset — 319,795 Patients  ·  DEPI Graduation Project 2026",
            font_size=8, bold=False, color=TEXT_LIGHT, alignment=PP_ALIGN.CENTER, font_name='Calibri')

# ══════════════════════════════════════════════
#  SECTION 3: ROADMAP CARDS (6 cards)
# ══════════════════════════════════════════════
roadmap_data = [
    ("📊", "Data Collection", ["CDC BRFSS 2020 Dataset", "319,795 Patient Records", "48 Medical Columns", "Class Imbalance 1:10.7"]),
    ("⚙️", "Feature Engineering", ["25+ Engineered Features", "BMI & Risk Scoring", "Composite Risk Score", "Geographic Enrichment"]),
    ("🛢️", "Data Warehouse", ["Star Schema Design", "Medallion Architecture", "6 Dimension Tables", "Python ETL Pipeline"]),
    ("🧠", "ML Pipeline", ["6 Models Benchmarked", "Optuna Bayesian Tuning", "LightGBM V2 Champion", "SMOTE Class Balancing"]),
    ("🔍", "Explainable AI", ["SHAP Waterfall & Beeswarm", "Partial Dependence Plots", "Youden's J Threshold", "Medical Transparency"]),
    ("🎯", "Segmentation", ["K-Means 5 Clusters", "Risk Stratification", "Policy Decision Support", "Power BI Integration"]),
]

card_y = title_y + Inches(0.68)
card_gap = Inches(0.12)
num_cards = len(roadmap_data)
total_gap = card_gap * (num_cards - 1)
card_w = (INNER_W - total_gap) / num_cards
card_h = Inches(1.35)

for i, (icon, title, items) in enumerate(roadmap_data):
    cx = MARGIN_X + i * (card_w + card_gap)
    
    # Card background
    card = add_rect(cx, card_y, card_w, card_h, fill_color=WHITE, border_color=CARD_BORDER, border_width=Pt(0.5))
    
    # Accent bar
    add_accent_bar(cx + Pt(2), card_y + Pt(1), card_w - Pt(4), CARD_COLORS[i])
    
    # Icon
    add_textbox(cx + Pt(8), card_y + Pt(8), Inches(0.35), Inches(0.3),
                icon, font_size=16, bold=False, color=TEXT_DARK, font_name='Segoe UI Emoji')
    
    # Title
    add_textbox(cx + Pt(8), card_y + Pt(30), card_w - Pt(16), Inches(0.22),
                title, font_size=9.5, bold=True, color=TEXT_DARK, font_name='Calibri')
    
    # Bullet items
    for j, item in enumerate(items):
        add_textbox(cx + Pt(8), card_y + Pt(48) + Pt(j * 13), card_w - Pt(16), Inches(0.16),
                    f"› {item}", font_size=7, bold=False, color=TEXT_MED, font_name='Calibri')
    
    # Arrow connector (between cards)
    if i < num_cards - 1:
        arrow_x = cx + card_w + (card_gap - Pt(10)) / 2
        add_textbox(arrow_x, card_y + card_h / 2 - Pt(6), Pt(12), Pt(14),
                    "→", font_size=9, bold=False, color=TEXT_MUTED, alignment=PP_ALIGN.CENTER, font_name='Calibri')

# ══════════════════════════════════════════════
#  SECTION 4: ARCHITECTURE + TECH STACK
# ══════════════════════════════════════════════
mid_y = card_y + card_h + Inches(0.14)
mid_h = Inches(1.15)
arch_w = INNER_W * 0.55
tech_w = INNER_W * 0.45 - card_gap

# ── Architecture Card ──
arch_card = add_rect(MARGIN_X, mid_y, arch_w, mid_h, fill_color=WHITE, border_color=CARD_BORDER)

# Section label
add_textbox(MARGIN_X + Pt(10), mid_y + Pt(6), Inches(2), Inches(0.2),
            "● SYSTEM ARCHITECTURE", font_size=8, bold=True, color=PRIMARY, font_name='Calibri')

# Architecture flow nodes
arch_nodes = [
    ("👤", "Patient Data"),
    ("📊", "Excel"),
    ("🛢️", "SQL Server"),
    ("⚙️", "Python ETL"),
    ("🧠", "LightGBM V2"),
    ("🔍", "SHAP"),
    ("🖥️", "Streamlit"),
    ("📈", "Power BI"),
]

node_start_x = MARGIN_X + Pt(10)
node_y = mid_y + Pt(30)
node_w = Inches(0.75)
node_h = Inches(0.45)
node_gap = (arch_w - Pt(20) - node_w * len(arch_nodes)) / (len(arch_nodes) - 1)

for k, (nicon, ntext) in enumerate(arch_nodes):
    nx = node_start_x + k * (node_w + node_gap)
    
    # Node box
    node_bg = add_rect(nx, node_y, node_w, node_h, fill_color=RGBColor(0xF1, 0xF5, 0xF9), border_color=RGBColor(0xE2, 0xE8, 0xF0))
    node_bg.adjustments[0] = 0.08
    
    # Node icon
    add_textbox(nx, node_y + Pt(2), node_w, Pt(14),
                nicon, font_size=10, bold=False, color=TEXT_DARK, alignment=PP_ALIGN.CENTER, font_name='Segoe UI Emoji')
    # Node text
    add_textbox(nx, node_y + Pt(16), node_w, Pt(16),
                ntext, font_size=5.5, bold=True, color=PRIMARY_LT, alignment=PP_ALIGN.CENTER, font_name='Calibri')
    
    # Arrow between nodes
    if k < len(arch_nodes) - 1:
        arr_x = nx + node_w + (node_gap - Pt(8)) / 2
        add_textbox(arr_x, node_y + Pt(10), Pt(10), Pt(12),
                    "→", font_size=7, bold=False, color=ACCENT, alignment=PP_ALIGN.CENTER, font_name='Calibri')

# Star Schema mini-label
add_textbox(MARGIN_X + Pt(10), node_y + node_h + Pt(4), arch_w - Pt(20), Inches(0.18),
            "Star Schema: fact_Diagnosis + dim_Patients · dim_HealthStatus · dim_Conditions · dim_Lifestyle · dim_Geography · dim_Date",
            font_size=6, bold=False, color=TEXT_MUTED, alignment=PP_ALIGN.CENTER, font_name='Calibri')

# ── Tech Stack Card ──
tech_x = MARGIN_X + arch_w + card_gap
tech_card = add_rect(tech_x, mid_y, tech_w, mid_h, fill_color=WHITE, border_color=CARD_BORDER)

add_textbox(tech_x + Pt(10), mid_y + Pt(6), Inches(2), Inches(0.2),
            "● TECHNOLOGY STACK", font_size=8, bold=True, color=PRIMARY, font_name='Calibri')

# Tech badges
tech_items = [
    ("Python", PRIMARY), ("SQL Server", PRIMARY), ("LightGBM", SECONDARY),
    ("XGBoost", SECONDARY), ("scikit-learn", SECONDARY), ("Optuna", HIGHLIGHT),
    ("SHAP", SUCCESS), ("Streamlit", ACCENT), ("Power BI", ACCENT),
    ("Pandas", PRIMARY), ("NumPy", PRIMARY), ("SMOTE", HIGHLIGHT),
    ("Excel", SUCCESS), ("K-Means", SECONDARY), ("Matplotlib", ACCENT),
]

badge_start_x = tech_x + Pt(10)
badge_start_y = mid_y + Pt(28)
bx = badge_start_x
by = badge_start_y
badge_h = Pt(18)
badge_row_h = Pt(24)
max_badge_x = tech_x + tech_w - Pt(14)

for tname, tcolor in tech_items:
    bw = Pt(len(tname) * 5.5 + 14)
    
    if bx + bw > max_badge_x:
        bx = badge_start_x
        by += badge_row_h
    
    # Badge background (lighter version of color)
    b_bg = add_rect(bx, by, bw, badge_h, fill_color=WHITE, border_color=tcolor, border_width=Pt(0.8))
    b_bg.adjustments[0] = 0.5
    
    add_textbox(bx, by + Pt(1), bw, badge_h,
                tname, font_size=6.5, bold=True, color=tcolor, alignment=PP_ALIGN.CENTER, font_name='Consolas')
    
    bx += bw + Pt(5)

# ══════════════════════════════════════════════
#  SECTION 5: KEY METRICS (6 metric cards)
# ══════════════════════════════════════════════
metrics_data = [
    ("0.8404", "ROC-AUC Score", PRIMARY),
    ("80.57%", "Clinical Recall", SUCCESS),
    ("319,795", "Patient Records", SECONDARY),
    ("5", "Patient Segments", ACCENT),
    ("25+", "Engineered Features", HIGHLIGHT),
    ("6", "ML Models Compared", PINK),
]

metric_y = mid_y + mid_h + Inches(0.14)
metric_h = Inches(0.7)
num_metrics = len(metrics_data)
metric_gap = Inches(0.12)
total_mgap = metric_gap * (num_metrics - 1)
metric_w = (INNER_W - total_mgap) / num_metrics

for m, (mval, mlabel, mcolor) in enumerate(metrics_data):
    mx = MARGIN_X + m * (metric_w + metric_gap)
    
    # Metric card
    mcard = add_rect(mx, metric_y, metric_w, metric_h, fill_color=WHITE, border_color=CARD_BORDER)
    
    # Accent bar
    add_accent_bar(mx + Pt(2), metric_y + Pt(1), metric_w - Pt(4), mcolor)
    
    # Value
    add_textbox(mx, metric_y + Pt(10), metric_w, Inches(0.35),
                mval, font_size=19, bold=True, color=mcolor, alignment=PP_ALIGN.CENTER, font_name='Calibri')
    
    # Label
    add_textbox(mx, metric_y + Pt(38), metric_w, Inches(0.18),
                mlabel.upper(), font_size=6, bold=True, color=TEXT_LIGHT, alignment=PP_ALIGN.CENTER, font_name='Calibri')

# ══════════════════════════════════════════════
#  SECTION 6: PROJECT DELIVERABLES BAR
# ══════════════════════════════════════════════
out_y = metric_y + metric_h + Inches(0.14)
out_h = Inches(0.5)

# Dark gradient bar
out_bar = add_rect(MARGIN_X, out_y, INNER_W, out_h, fill_color=PRIMARY)
out_bar.adjustments[0] = 0.06

# "Project Deliverables" label
add_textbox(MARGIN_X + Pt(14), out_y + Pt(4), Inches(1.5), out_h,
            "PROJECT\nDELIVERABLES", font_size=6.5, bold=True, color=RGBColor(0xA5, 0xB4, 0xFC), alignment=PP_ALIGN.LEFT, font_name='Calibri')

# Deliverable items
deliverables = [
    "✓ Working ML System",
    "✓ Streamlit Web App",
    "✓ Power BI Dashboard",
    "✓ SQL Star Schema",
    "✓ Python ETL Pipeline",
    "✓ Excel Analysis",
    "✓ Full Documentation",
    "✓ Trained Models",
]

del_start_x = MARGIN_X + Inches(1.6)
del_item_w = (INNER_W - Inches(1.7)) / 4
for d, dtxt in enumerate(deliverables):
    row = d // 4
    col = d % 4
    dx = del_start_x + col * del_item_w
    dy = out_y + Pt(5) + row * Pt(16)
    add_textbox(dx, dy, del_item_w, Pt(14),
                dtxt, font_size=7.5, bold=False, color=WHITE, alignment=PP_ALIGN.LEFT, font_name='Calibri')

# ══════════════════════════════════════════════
#  SECTION 7: FOOTER
# ══════════════════════════════════════════════
footer_y = SLIDE_H - Inches(0.3)
add_textbox(MARGIN_X, footer_y, INNER_W / 2, Inches(0.2),
            "DEPI R1 Graduation Project 2026 | Team 210 | ALX4_DAT1_S4",
            font_size=6, bold=False, color=TEXT_MUTED, alignment=PP_ALIGN.LEFT, font_name='Calibri')
add_textbox(MARGIN_X + INNER_W / 2, footer_y, INNER_W / 2, Inches(0.2),
            "Heart Disease Prediction & Analysis  |  Data Analyst Specialist Track",
            font_size=6, bold=False, color=TEXT_MUTED, alignment=PP_ALIGN.RIGHT, font_name='Calibri')

# ══════════════════════════════════════════════
#  SAVE
# ══════════════════════════════════════════════
output_path = r"c:\Users\hp\OneDrive\Desktop\Final Project\assets\DEPI_Infographic_v2.pptx"
prs.save(output_path)
print(f"[OK] PowerPoint slide saved to: {output_path}")
print(f"Slide dimensions: 16:9 (13.333 x 7.5 inches)")
print(f"Total shapes: {len(slide.shapes)}")
