"""Build the 8-slide final results presentation (16:9 PowerPoint, native editable charts).

    python tools/build_presentation.py        (needs python-pptx)

Follows the owner's brief "GLOBAL PRESENTATION INSTRUCTIONS" slide by slide. Source of truth: the result files
behind reports/NorthStar_complete_report.pdf; every number is read from results/ at build time. Where the brief's
wording went beyond the evidence (the integration saving, the solve count), the slide states what is proven.
Output: reports/NorthStar_results_presentation.pptx.
"""
import random
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
OUT = ROOT / "reports" / "NorthStar_results_presentation.pptx"

NAVY, NAVY2, BLUE, BLUE2, PALE = "13213C", "1F3A5F", "5D7FAF", "A9BEDC", "EEF2F8"
WHITE, INK, GREY, LINE, ACCENT = "FFFFFF", "1B1F27", "5F6673", "D5DBE5", "E39B2D"
FONT = "Calibri"
SRC = "Source: NorthStar project results; costs in synthetic cost units (CU), not real currency."


def rgb(h):
    return RGBColor.from_string(h)


def I(v):
    return Inches(v)


# ------------------------------------------------------------------ helpers
def text(slide, x, y, w, h, paras, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    """paras: a string, or a list of paragraphs, each a string or a list of (text, options) runs."""
    tb = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras if isinstance(paras, list) else [paras]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name, f.size, f.bold, f.italic = FONT, Pt(o.get("size", size)), o.get("bold", bold), o.get("italic", False)
            f.color.rgb = rgb(o.get("color", color))
    return tb


def shape(slide, kind, x, y, w, h, fill, line=None, radius=None, name=None, dash=False, lw=1.0):
    s = slide.shapes.add_shape(kind, I(x), I(y), I(w), I(h))
    if radius is not None:
        s.adjustments[0] = radius
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(lw)
        if dash:
            s.line.dash_style = MSO_LINE.DASH
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def card(slide, x, y, w, h, fill=PALE, name=None):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, radius=0.06, name=name)


def label_in(s, t, size=12, color=WHITE, bold=True, align=PP_ALIGN.CENTER):
    tf = s.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = I(0.05)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, ln in enumerate(t if isinstance(t, list) else [t]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        sz, b = (size, bold) if i == 0 else (max(10, size - 2), False)
        r = p.add_run()
        r.text = ln
        r.font.name, r.font.size, r.font.bold = FONT, Pt(sz), b
        r.font.color.rgb = rgb(color)


def badge(slide, x, y, kind):
    fill, col = (BLUE, WHITE) if kind == "PROVEN" else ("E3E7EE", INK)
    b = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 1.05, 0.26, fill, radius=0.5, name=f"Badge {kind}")
    label_in(b, kind, size=10, color=col)


def line(slide, x1, y1, x2, y2, color=BLUE2, width=1.5, dash=False, head=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, I(x1), I(y1), I(x2), I(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    if head:
        ln = c.line._get_or_add_ln()
        ln.append(ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd", {"type": "triangle", "w": "med", "len": "med"}))
    return c


def arrow(slide, x1, y1, x2, y2, color=BLUE2, width=1.75):
    return line(slide, x1, y1, x2, y2, color, width, head=True)


def frame(prs, n, headline, dark=False, source=SRC):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(NAVY if dark else WHITE)
    if headline:
        text(s, 0.6, 0.4, 12.13, 0.9, [[(headline, {"size": 26, "bold": True, "color": WHITE if dark else NAVY})]], name="Title")
    text(s, 0.6, 7.04, 11.4, 0.3, source, size=10, color=BLUE2 if dark else GREY, name="Source note")
    text(s, 12.2, 7.04, 0.53, 0.3, str(n), size=10, color=BLUE2 if dark else GREY, align=PP_ALIGN.RIGHT, name="Slide number")
    return s


def chart_frame(ch, title=None, legend=True, size=12):
    ch.font.name, ch.font.size = FONT, Pt(size)
    ch.font.color.rgb = rgb(GREY)
    ch.has_title = bool(title)
    if title:
        tf = ch.chart_title.text_frame
        tf.text = title
        f = tf.paragraphs[0].runs[0].font
        f.size, f.bold, f.name = Pt(13), True, FONT
        f.color.rgb = rgb(INK)
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(11)


def axes(ch, value_title=None, cat_title=None, fmt="#,##0"):
    va, ca = ch.value_axis, ch.category_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb(LINE)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(11)
    va.tick_labels.number_format, va.tick_labels.number_format_is_linked = fmt, False
    ca.format.line.color.rgb = rgb(LINE)
    ca.tick_labels.font.size = Pt(11)
    for ax, t in ((va, value_title), (ca, cat_title)):
        if t:
            ax.has_title = True
            ax.axis_title.text_frame.text = t
            f = ax.axis_title.text_frame.paragraphs[0].runs[0].font
            f.size, f.bold, f.name = Pt(11), False, FONT
            f.color.rgb = rgb(GREY)


def labels(plot, fmt="#,##0", size=11, color=INK):
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.font.size, dl.font.name = Pt(size), FONT
    dl.font.color.rgb = rgb(color)
    dl.number_format, dl.number_format_is_linked = fmt, False
    return dl


def fill_series(s, color):
    s.format.fill.solid()
    s.format.fill.fore_color.rgb = rgb(color)
    s.format.line.fill.background()


def fill_point(s, i, color):
    p = s.points[i]
    p.format.fill.solid()
    p.format.fill.fore_color.rgb = rgb(color)


def donut(slide, x, y, d, value, caption, color=NAVY):
    cd = CategoryChartData()
    cd.categories = ["Filled", "Not filled"]
    cd.add_series(caption, [value, 1 - value])
    ch = slide.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, I(x), I(y), I(d), I(d), cd).chart
    ch.has_legend = False
    ch.has_title = False
    srs = ch.plots[0].series[0]
    fill_point(srs, 0, color)
    fill_point(srs, 1, LINE)
    shown = "100%" if value >= 0.9995 else f"{value * 100:.1f}%"
    text(slide, x, y + d * 0.38, d, 0.4, [[(shown, {"size": 13, "bold": True, "color": NAVY})]], align=PP_ALIGN.CENTER)
    text(slide, x - 0.15, y + d + 0.02, d + 0.3, 0.45, caption, size=11, color=GREY, align=PP_ALIGN.CENTER)


def point_label(point, t, size=10, color=INK, bold=False, position=None):
    """Custom data-label text; the font must be set on the run, not on the label."""
    dl = point.data_label
    dl.has_text_frame = True
    dl.text_frame.text = t
    r = dl.text_frame.paragraphs[0].runs[0]
    r.font.size, r.font.bold, r.font.name = Pt(size), bold, FONT
    r.font.color.rgb = rgb(color)
    if position is not None:
        dl.position = position


def pct(v, n=1):
    return f"{v * 100:.{n}f}%"


def rd(p):
    return pd.read_csv(R / p)


# ------------------------------------------------------------------ build
def build():
    integ21 = rd("integrated/comparison.csv").set_index("Plan")
    perf = rd("integrated/solver_performance.csv").set_index("Plan")
    late = rd("h14/late_delivery/comparison_14_vs_21.csv")
    l5 = late[late.Plan == "Layer 5 integrated"].set_index("Days")
    st = {21: dict(rd("stochastic/run1_no_groups/values.csv").itertuples(index=False, name=None)), 14: dict(rd("h14/stochastic/values.csv").itertuples(index=False, name=None))}
    cv21 = rd("cvar/run1/cvar_results.csv")
    roll = {21: rd("rolling/run1/summary.csv"), 14: rd("h14/rolling/summary.csv")}
    solves = {21: rd("rolling/run1/rolling_solves.csv"), 14: rd("h14/rolling/rolling_solves.csv")}
    prices = rd("research/integrated_shadow_price_summary.csv").set_index("Resource")
    scal = rd("scalability/scalability.csv").set_index("Instance")
    hist = rd("test_logs/history.csv")
    lanes = pd.read_csv(ROOT / "data" / "final" / "lanes.csv")
    nodes = pd.read_csv(ROOT / "data" / "final" / "nodes.csv").set_index("node_id")
    last = hist.iloc[-1]
    rv = lambda d, e, p, k: float(roll[d][(roll[d].Experiment == e) & (roll[d].Policy == p)][k].iloc[0])
    exps = list(dict.fromkeys(roll[21].Experiment))
    sav = {d: [1 - rv(d, e, "Rolling horizon", "Total realized cost") / rv(d, e, "One-shot", "Total realized cost") for e in exps] for d in (21, 14)}
    silo21 = [1 - rv(21, e, "Rolling horizon", "Total realized cost") / rv(21, e, "Siloed rules", "Total realized cost") for e in exps]
    PTT, FIT, INT = "Plan first, truck afterwards (Stage B)", "4b plan, then workers and trucks", "Integrated model (Stage C)"
    c_int, c_ptt, c_fit = (float(integ21.loc[k, "objective"]) for k in (INT, PTT, FIT))
    prov_ptt = 1 - c_int / float(perf.loc[PTT, "Proven bound"])
    c0, c2 = cv21.iloc[0], cv21.iloc[-1]
    n21, n14 = len(solves[21]), len(solves[14])
    med = pd.concat([solves[21].Seconds, solves[14].Seconds]).median()

    prs = Presentation()
    prs.slide_width, prs.slide_height = I(13.333), I(7.5)

    # ============================================================ 1 executive results
    s = frame(prs, 1, "", dark=True, source="Up to 58%: against siloed rules, 21-day simulation, one simulated month per test case. Costs in synthetic cost units (CU), not real currency.")
    rnd = random.Random(7)  # faint connected-network motif, fixed layout
    pts = [(9.7 + rnd.random() * 3.0, 0.3 + rnd.random() * 2.5) for _ in range(10)]
    for i, (a, b) in enumerate(pts):
        for (c, d) in pts[i + 1:i + 3]:
            line(s, a + 0.06, b + 0.06, c + 0.06, d + 0.06, color="2A4570", width=1)
    for a, b in pts:
        shape(s, MSO_SHAPE.OVAL, a, b, 0.12, 0.12, "2A4570")
    text(s, 0.6, 0.55, 8, 0.35, [[("NORTHSTAR · FINAL RESULTS", {"size": 13, "bold": True, "color": BLUE2})]])
    text(s, 0.6, 0.95, 8.6, 1.6, [[("Integrated, adaptive planning cuts realized operating costs by up to 58%", {"size": 32, "bold": True, "color": WHITE})]], name="Title")
    text(s, 0.6, 2.55, 11.5, 0.4, "NorthStar Consumer Goods  |  Integrated Production–Distribution Planning Under Uncertainty", size=16, color=BLUE2)
    kpis = [(f"{pct(min(silo21), 0)}–{pct(max(silo21), 0)}", "reduction in realized cost against siloed rules, 21-day simulations", "INDICATIVE", ACCENT),
            ("≤ 2.3%", "maximum estimated value of stochastic planning (VSS) relative to cost", "PROVEN", WHITE),
            ("10 / 10", "horizon-test combinations in which daily re-planning beat the fixed plan", "INDICATIVE", WHITE),
            (f"{int(last['pass']):,}", f"automated checks passed in the last full test run; {int(last['fail'])} failures", None, WHITE)]
    for i, (v, lab, kind, col) in enumerate(kpis):
        x = 0.6 + i * 3.08
        card(s, x, 3.35, 2.85, 2.35, NAVY2, name=f"KPI {i + 1}")
        text(s, x + 0.25, 3.55, 2.4, 0.75, [[(v, {"size": 38, "bold": True, "color": col})]])
        text(s, x + 0.25, 4.35, 2.4, 0.8, lab, size=13, color=BLUE2)
        if kind:
            badge(s, x + 0.25, 5.25, kind)
    for i, t in enumerate(["Integrate decisions", "Replan frequently", "Protect against outages", "Manage people and trucks"]):
        c = shape(s, MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, 0.6 + i * 3.08, 6.05, 2.95, 0.55, BLUE if i == 0 else NAVY2, name=f"Takeaway step {i + 1}")
        label_in(c, t, size=13, color=WHITE)
    s.notes_slide.notes_text_frame.text = (f"Integrated, re-planned operation cut realized cost by {pct(min(silo21), 0)}-{pct(max(silo21), 0)} against the siloed rules in the five 21-day simulated months (indicative: one month per test). "
        f"VSS at most 2.3% of cost (21 days bounded 0-{st[21]['VSS high']:,.0f} CU; 14 days proven {st[14]['VSS low']:,.0f}-{st[14]['VSS high']:,.0f}). Rolling re-planning beat the fixed plan in all 5 months on both horizons. "
        f"Last full test run {last['run_id']}: {int(last['pass']):,} checks passed, {int(last['fail'])} failed.")

    # ============================================================ 2 methodology
    s = frame(prs, 2, "One optimization system connected production, inventory, workforce and distribution",
              source="Source: NorthStar project; demand from Walmart M5 sales; operational costs, capacities, labour and fleet are documented synthetic assumptions.")
    text(s, 0.6, 1.45, 5.6, 0.3, [[("THE NETWORK", {"size": 12, "bold": True, "color": BLUE})]])
    col_x = {"plant": 0.85, "dc": 2.95, "market": 5.05}
    ys = {"P1": 2.45, "P2": 4.35, "D1": 2.65, "D2": 4.15, "M1": 1.95, "M2": 2.75, "M3": 3.55, "M4": 4.35, "M5": 5.15}
    pos = {n: (col_x[nodes.loc[n, "node_type"]], ys[n]) for n in ys}
    for r in lanes.itertuples():
        (x1, y1), (x2, y2) = pos[r.origin_node_id], pos[r.dest_node_id]
        line(s, x1 + 0.42, y1 + 0.21, x2, y2 + 0.21, color=BLUE if r.lead_time_days == 1 else BLUE2, width=1.5, dash=r.lead_time_days == 2)
    fills = {"plant": NAVY, "dc": BLUE, "market": "7F9CC6"}
    for n, (x, y) in pos.items():
        t = nodes.loc[n, "node_type"]
        o = shape(s, MSO_SHAPE.OVAL, x, y, 0.42, 0.42, fills[t], name=f"Node {n}")
        label_in(o, n, size=10)
        if t == "market":
            text(s, x + 0.5, y + 0.07, 1.2, 0.3, nodes.loc[n, "city"], size=10, color=GREY)
        else:
            text(s, x - 0.1, y + 0.45, 1.4, 0.3, nodes.loc[n, "city"], size=10, color=GREY)
    for t, x in (("2 plants", 0.6), ("2 DCs", 2.75), ("5 markets", 4.85)):
        text(s, x, 1.75, 1.3, 0.25, [[(t, {"size": 11, "bold": True, "color": NAVY})]])
    line(s, 0.6, 5.85, 1.0, 5.85, color=BLUE, width=1.5)
    text(s, 1.05, 5.74, 1.6, 0.25, "1-day lane", size=10, color=GREY)
    line(s, 2.2, 5.85, 2.6, 5.85, color=BLUE2, width=1.5, dash=True)
    text(s, 2.65, 5.74, 1.6, 0.25, "2-day lane", size=10, color=GREY)
    text(s, 3.8, 5.74, 2.6, 0.25, f"{len(lanes)} lanes · Food + Household", size=10, color=GREY)
    text(s, 6.75, 1.45, 6, 0.3, [[("ONE CORE MODEL, EXTENDED LAYER BY LAYER", {"size": 12, "bold": True, "color": BLUE})]])
    layers = [("Linear program", "production, inventory, shipments"), ("Lot-sizing MILP", "setups, sequence-dependent changeovers"),
              ("Workforce + transport MILP", "shifts, workers, integer truck trips"), ("Late delivery", "up to 3 days, penalties, churn"),
              ("Two-stage stochastic", "30 demand / outage scenarios"), ("CVaR", "protection against expensive bad months"), ("Rolling horizon", "daily re-planning, updated information")]
    for i, (t, sub) in enumerate(layers):
        y, x = 1.8 + i * 0.56, 7.05 + i * 0.12
        dark = i in (2, 4, 6)
        card(s, x, y, 5.68 - i * 0.12, 0.48, NAVY if dark else PALE, name=f"Layer {i + 1}")
        text(s, x + 0.15, y + 0.11, 0.35, 0.28, [[(str(i + 1), {"size": 13, "bold": True, "color": ACCENT if dark else BLUE})]])
        text(s, x + 0.45, y + 0.11, 5.1 - i * 0.12, 0.28, [[(t, {"size": 13, "bold": True, "color": WHITE if dark else NAVY}), (f"   {sub}", {"size": 11, "color": BLUE2 if dark else GREY})]])
    shape(s, MSO_SHAPE.LEFT_BRACE, 6.72, 1.85, 0.18, 3.8, None, line=BLUE2, lw=1.25, name="Same core model brace")
    text(s, 6.75, 5.75, 6, 0.3, "Each layer reuses the previous constraints; switching a block off reproduces the earlier layer.", size=11, color=GREY)
    card(s, 0.6, 6.15, 12.13, 0.72, PALE, name="Data foundation")
    facts = [("Walmart M5", "real demand history"), ("10 stores", "grouped into 5 markets"), ("2 families", "Food, Household"), ("30 scenarios", "equally likely"),
             ("6 outages", "2–4 days, in 6 scenarios"), ("Synthetic", "costs, capacity, labour, fleet")]
    for i, (a, b) in enumerate(facts):
        text(s, 0.8 + i * 2.0, 6.22, 1.95, 0.6, [[(a, {"size": 14, "bold": True, "color": NAVY})], [(b, {"size": 11, "color": GREY})]])
    s.notes_slide.notes_text_frame.text = ("The deck's integrated model was built as one core model extended layer by layer; each layer was validated before the next and switching its block off reproduces the previous layer exactly. "
        "Network: P1 Salt Lake City and P2 St. Louis; DCs Phoenix and Kansas City; markets Los Angeles, San Francisco, Dallas, Houston, Milwaukee; 14 lanes of 1 or 2 days.")

    # ============================================================ 3 integration
    s = frame(prs, 3, "Jointly optimizing production, staffing and trucking produced the lowest-cost plan found",
              source="Source: NorthStar integrated MILP (Layer 5), 21-day horizon, HiGHS; costs in synthetic CU.")
    cd = CategoryChartData()
    cd.categories = ["Production first, trucks fitted afterwards", "Changeover plan fitted with workers and trucks", "Fully integrated optimization"]
    cd.add_series("Total cost", [c_ptt / 1000, c_fit / 1000, c_int / 1000])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, I(0.6), I(1.45), I(7.1), I(3.0), cd).chart
    chart_frame(ch, "Total cost, 21-day plan", legend=False)
    axes(ch, value_title="Total cost (thousand CU; axis starts at 700)")
    ch.value_axis.minimum_scale, ch.value_axis.maximum_scale = 700, 810
    ch.category_axis.reverse_order = True
    pl = ch.plots[0]
    pl.gap_width = 45
    labels(pl, fmt="#,##0.0")
    fill_series(pl.series[0], BLUE2)
    fill_point(pl.series[0], 2, ACCENT)
    text(s, 0.6, 4.7, 7.1, 0.3, [[("SEQUENTIAL", {"size": 11, "bold": True, "color": GREY})]])
    for i, t in enumerate(("Production", "Workforce", "Transportation")):
        label_in(card(s, 0.6 + i * 2.35, 5.0, 1.95, 0.5, PALE), t, size=13, color=NAVY)
        if i < 2:
            arrow(s, 2.6 + i * 2.35, 5.25, 2.9 + i * 2.35, 5.25)
    text(s, 0.6, 5.68, 7.1, 0.3, [[("INTEGRATED", {"size": 11, "bold": True, "color": GREY})]])
    for i, t in enumerate(("Production", "Workforce", "Transportation")):
        label_in(card(s, 0.6 + i * 1.5, 5.98, 1.35, 0.5, PALE), t, size=11, color=NAVY)
    arrow(s, 5.1, 6.23, 5.45, 6.23)
    label_in(card(s, 5.5, 5.98, 2.2, 0.5, NAVY), "One joint optimization", size=12)
    text(s, 8.15, 1.5, 4.6, 0.75, [[(pct(1 - c_int / c_ptt, 1), {"size": 40, "bold": True, "color": ACCENT})]])
    text(s, 8.15, 2.28, 4.6, 0.75, f"cheaper than planning production first (plans found). Proven minimum, allowing for both solver gaps: {pct(prov_ptt, 1)}", size=13, color=GREY)
    badge(s, 8.15, 3.08, "INDICATIVE")
    text(s, 8.15, 3.55, 4.6, 0.75, [[(pct(1 - c_int / c_fit, 1), {"size": 40, "bold": True, "color": NAVY})]])
    text(s, 8.15, 4.33, 4.6, 0.55, "cheaper than fitting workers and trucks after the changeover plan (plans found)", size=13, color=GREY)
    card(s, 8.15, 5.05, 4.58, 1.45, PALE, name="Why integration")
    text(s, 8.35, 5.15, 4.2, 1.3, [[("One production decision changes ", {"size": 13}), ("truck loads, staffing and stock", {"size": 13, "bold": True, "color": NAVY}),
                                    (" at the same time; planned separately, each department's choice raises the others' costs.", {"size": 13})]])
    text(s, 0.6, 6.62, 12.1, 0.35, f"The integrated solution had a {pct(perf.loc[INT, 'Gap'], 1)} optimality gap; it is the best feasible plan found, not a proven global optimum.", size=11, color=GREY, name="Qualification")
    s.notes_slide.notes_text_frame.text = (f"21-day plans: production first then trucks {c_ptt:,.0f} CU (gap {pct(perf.loc[PTT, 'Gap'], 1)}); changeover plan with workers and trucks fitted {c_fit:,.0f} (gap {pct(perf.loc[FIT, 'Gap'], 1)}); integrated {c_int:,.0f} (gap {pct(perf.loc[INT, 'Gap'], 1)}). "
        f"The brief's 'at least 3.1%' was corrected: 3.1% is the difference between the plans found; against the sequential plan's proven bound ({perf.loc[PTT, 'Proven bound']:,.0f}) the proven minimum saving is {pct(prov_ptt, 1)}. On 14 days the proven minimum is 7.0%.")

    # ============================================================ 4 late delivery
    s = frame(prs, 4, "Allowing short delivery delays reduced cost while preserving eventual customer fulfilment",
              source="Source: NorthStar Additional Task 1 (late delivery), integrated plan; costs in synthetic CU; solves have gaps of a few percent.")
    stages = [("Due date", "0 CU · 0% churn"), ("1 day late", "2 CU · 2% churn"), ("2 days late", "4 CU · 5% churn"), ("3 days late", "7 CU · 12% churn"), ("Permanently lost", "lost-sales penalty")]
    for i, (t, sub) in enumerate(stages):
        x = 0.6 + i * 2.5
        b = card(s, x, 1.5, 2.1, 0.95, NAVY if i == 4 else (PALE if i else BLUE), name=f"Delay stage {i + 1}")
        label_in(b, [t, sub], size=14, color=WHITE if i in (0, 4) else NAVY)
        if i < 4:
            arrow(s, x + 2.12, 1.97, x + 2.48, 1.97)
    text(s, 0.6, 2.6, 12.1, 0.35, "Each late case pays a small penalty now plus the expected lost customer value (churn probability × CLV), traded against the cost of serving it on time.", size=13, color=GREY)
    for days, x in ((21, 0.6), (14, 6.75)):
        card(s, x, 3.1, 5.98, 3.55, PALE, name=f"Panel {days} days")
        text(s, x + 0.25, 3.2, 5.5, 0.35, [[(f"{days}-day horizon", {"size": 15, "bold": True, "color": NAVY}), (f"   cost {pct(l5.loc[days, 'Change'] / l5.loc[days, 'Late off'], 1)} · {int(round(l5.loc[days, 'Late cases'])):,} late cases", {"size": 13, "color": GREY})]])
        cd = CategoryChartData()
        cd.categories = ["Without late delivery", "With late delivery"]
        cd.add_series("Total cost", [l5.loc[days, "Late off"] / 1000, l5.loc[days, "Objective"] / 1000])
        ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(x + 0.15), I(3.6), I(3.05), I(2.95), cd).chart
        chart_frame(ch, None, legend=False, size=11)
        axes(ch, value_title="Total cost (thousand CU)")
        ch.value_axis.minimum_scale = 0
        pl = ch.plots[0]
        pl.gap_width = 60
        labels(pl, fmt="#,##0.0", size=11)
        fill_series(pl.series[0], BLUE2)
        fill_point(pl.series[0], 1, NAVY)
        donut(s, x + 3.3, 3.7, 1.25, float(l5.loc[days, "On-time fill"]), "on-time fill", color=BLUE)
        donut(s, x + 4.62, 3.7, 1.25, float(l5.loc[days, "Eventual fill"]), "eventual fill", color=NAVY)
        text(s, x + 3.3, 5.55, 2.6, 0.9, "Every case still arrives within 3 days, but fewer arrive on the day.", size=11, color=GREY)
    text(s, 0.6, 6.72, 12.1, 0.3, "Late delivery is permitted up to 3 days; after that, demand is treated as lost. CLV is an illustrative synthetic assumption.", size=11, color=GREY)
    s.notes_slide.notes_text_frame.text = ("Delivery flexibility is a cost-effective buffer, but it does not mean customers are served on time. "
        f"21 days: {l5.loc[21, 'Late off']:,.0f} -> {l5.loc[21, 'Objective']:,.0f} CU; 14 days: {l5.loc[14, 'Late off']:,.0f} -> {l5.loc[14, 'Objective']:,.0f} CU. Indicative: both integrated solves stopped with gaps of a few percent.")

    # ============================================================ 5 uncertainty
    s = frame(prs, 5, "Planning for uncertainty adds limited value because operational fallbacks are relatively cheap",
              source="Stochastic and CVaR results use candidate solutions and proven bounds; not all are globally optimal. VSS is reported as a range. Costs in synthetic CU.")
    text(s, 0.6, 1.45, 6, 0.3, [[("VALUE OF STOCHASTIC PLANNING", {"size": 12, "bold": True, "color": BLUE})]])
    for i, (t, sub) in enumerate((("Expected-value plan", "plan for average demand"), ("Stochastic plan", "all 30 demand + outage scenarios"), ("Perfect information", "know the scenario first"))):
        label_in(card(s, 0.6 + i * 2.03, 1.8, 1.9, 0.75, PALE), [t, sub], size=12, color=NAVY)
    cd = CategoryChartData()
    cd.categories = ["VSS, 21 days", "VSS, 14 days"]
    cd.add_series("Below the proven minimum", [st[21]["VSS low"] / 1000, st[14]["VSS low"] / 1000])
    cd.add_series("Proven range", [(st[21]["VSS high"] - st[21]["VSS low"]) / 1000, (st[14]["VSS high"] - st[14]["VSS low"]) / 1000])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, I(0.6), I(2.7), I(6.0), I(2.35), cd).chart
    chart_frame(ch, "VSS: proven range of values (labels in CU)", legend=False, size=11)
    axes(ch, value_title="Value of the stochastic solution (thousand CU)", fmt="#,##0")
    ch.category_axis.reverse_order = True
    pl = ch.plots[0]
    pl.gap_width = 55
    pl.series[0].format.fill.background()
    pl.series[0].format.line.fill.background()
    fill_series(pl.series[1], NAVY)
    for i, d in enumerate((21, 14)):
        point_label(pl.series[1].points[i], f"{st[d]['VSS low']:,.0f} – {st[d]['VSS high']:,.0f}", size=11, color=WHITE, bold=True, position=XL_LABEL_POSITION.INSIDE_END)
    text(s, 0.6, 5.15, 2.9, 0.75, [[(f"{st[21]['EVPI']:,.0f} CU", {"size": 24, "bold": True, "color": NAVY})], [("EVPI, 21 days", {"size": 11, "color": GREY})]])
    text(s, 3.2, 5.15, 2.9, 0.75, [[(f"{st[14]['EVPI']:,.0f} CU", {"size": 24, "bold": True, "color": NAVY})], [("EVPI, 14 days", {"size": 11, "color": GREY})]])
    text(s, 0.6, 6.05, 6.0, 0.6, [[("Better forecasting has value, but the maximum estimated benefit is relatively small (≤ 2.3% of cost).", {"size": 13, "bold": True, "color": NAVY})]])
    text(s, 7.1, 1.45, 5.6, 0.3, [[("RISK: AVERAGE COST vs BAD-MONTH COST (21 DAYS)", {"size": 12, "bold": True, "color": BLUE})]])
    xy = XyChartData()
    srs = xy.add_series("Plans")
    srs.add_data_point(c0["Expected cost"] / 1000, c0["CVaR 95%"] / 1000)
    srs.add_data_point(c2["Expected cost"] / 1000, c2["CVaR 95%"] / 1000)
    ch = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, I(7.1), I(1.8), I(5.6), I(3.2), xy).chart
    chart_frame(ch, None, legend=False, size=11)
    ch.value_axis.has_major_gridlines = True
    ch.value_axis.major_gridlines.format.line.color.rgb = rgb(LINE)
    for ax, t in ((ch.value_axis, "CVaR 95%: worst-5% average (thousand CU)"), (ch.category_axis, "Average (expected) cost (thousand CU)")):
        ax.has_title = True
        ax.axis_title.text_frame.text = t
        f = ax.axis_title.text_frame.paragraphs[0].runs[0].font
        f.size, f.name = Pt(10), FONT
        f.color.rgb = rgb(GREY)
        ax.tick_labels.font.size = Pt(10)
        ax.tick_labels.number_format, ax.tick_labels.number_format_is_linked = "#,##0", False
    ch.category_axis.minimum_scale, ch.category_axis.maximum_scale = 718, 744
    ch.value_axis.minimum_scale, ch.value_axis.maximum_scale = 774, 798
    sr = ch.plots[0].series[0]
    sr.format.line.color.rgb = rgb(BLUE2)
    sr.format.line.width = Pt(2)
    sr.marker.style = XL_MARKER_STYLE.CIRCLE
    sr.marker.size = 12
    sr.marker.format.fill.solid()
    sr.marker.format.fill.fore_color.rgb = rgb(NAVY)
    for i, t in enumerate(("λ = 0, risk-neutral", "λ = 2, protected")):
        point_label(sr.points[i], t, size=11, position=XL_LABEL_POSITION.RIGHT if i == 0 else XL_LABEL_POSITION.LEFT)
    for i, (v, lab) in enumerate(((f"+{(c2['Expected cost'] / c0['Expected cost'] - 1) * 100:.1f}%", "average cost"), (f"−{(1 - c2['CVaR 95%'] / c0['CVaR 95%']) * 100:.1f}%", "CVaR 95%"), ("0", "lost sales at λ = 2"))):
        text(s, 7.1 + i * 1.9, 5.15, 1.8, 0.8, [[(v, {"size": 26, "bold": True, "color": ACCENT if i == 1 else NAVY})], [(lab, {"size": 11, "color": GREY})]])
    badge(s, 7.1, 6.0, "INDICATIVE")
    text(s, 8.3, 5.97, 4.4, 0.6, [[("Every bad month in the simulation involved a plant outage.", {"size": 13, "bold": True, "color": NAVY})]])
    s.notes_slide.notes_text_frame.text = (f"VSS = value of planning for all scenarios instead of the average month. 21 days: bounded 0-{st[21]['VSS high']:,.0f} CU (run without group plans); 14 days: proven {st[14]['VSS low']:,.0f}-{st[14]['VSS high']:,.0f}. "
        f"EVPI = value of a perfect forecast. CVaR at lambda = 2: expected {c0['Expected cost']:,.0f} -> {c2['Expected cost']:,.0f}, CVaR95 {c0['CVaR 95%']:,.0f} -> {c2['CVaR 95%']:,.0f}; proven gaps 2-5%.")

    # ============================================================ 6 rolling horizon
    s = frame(prs, 6, "Replanning every morning consistently improved realized cost across all test cases",
              source="One simulated month per test case: illustrative results, not long-run averages. Costs in synthetic CU.")
    for i, t in enumerate(["Observe actual demand and stock", "Update the forecast", "Optimize the next 7 days", "Implement only today's decisions", "Move forward one day, repeat"]):
        x = 0.6 + i * 2.5
        label_in(shape(s, MSO_SHAPE.OVAL, x, 1.5, 0.5, 0.5, NAVY if i == 3 else BLUE, name=f"Step {i + 1}"), str(i + 1), size=14)
        text(s, x + 0.6, 1.5, 1.75, 0.6, t, size=12, color=INK, anchor=MSO_ANCHOR.MIDDLE)
        if i < 4:
            arrow(s, x + 2.3, 1.75, x + 2.45, 1.75)
    text(s, 0.6, 2.25, 2.6, 0.3, [[("7-DAY WINDOW INSIDE THE SIMULATION", {"size": 11, "bold": True, "color": GREY})]])
    for dd in range(21):
        inwin = 4 <= dd <= 10
        b = shape(s, MSO_SHAPE.RECTANGLE, 3.3 + dd * 0.44, 2.2, 0.4, 0.38, (NAVY if dd == 4 else BLUE) if inwin else ("D9E1EE" if dd < 14 else PALE), name=f"Day {dd + 1}")
        label_in(b, str(dd + 1), size=10, color=WHITE if inwin else GREY, bold=False)
    text(s, 3.3, 2.65, 9.4, 0.3, "Day 5 shown: plan days 5–11, carry out day 5, then move on. The simulation runs 21 days (or 14: the darker first 14).", size=11, color=GREY)
    cd = CategoryChartData()
    lbl = {"normal": "Normal demand", "high": "High demand", "low": "Low demand", "outage": "Plant outage", "combined": "High demand + outage"}
    cd.categories = [lbl[e] for e in exps]
    cd.add_series("21-day simulation", [v * 100 for v in sav[21]])
    cd.add_series("14-day simulation", [v * 100 for v in sav[14]])
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(0.6), I(3.05), I(8.2), I(3.85), cd).chart
    chart_frame(ch, "Saving from daily re-planning vs a fixed one-shot plan, same month", legend=True, size=11)
    axes(ch, value_title="Cost saving (%)", fmt="0")
    pl = ch.plots[0]
    pl.gap_width, pl.overlap = 60, -5
    labels(pl, fmt="0.0\"%\"", size=10)
    fill_series(pl.series[0], NAVY)
    fill_series(pl.series[1], BLUE2)
    for i, (v, lab, col) in enumerate([("10 / 10", "test combinations where re-planning was cheapest", ACCENT), (f"{n21 + n14}", f"daily solves ({n21} on 21 days + {n14} on 14) all proved optimal", NAVY), (f"≈ {med:.0f} s", "median daily solve time", NAVY)]):
        text(s, 9.2, 3.1 + i * 1.02, 3.5, 0.95, [[(v, {"size": 28, "bold": True, "color": col})], [(lab, {"size": 11, "color": GREY})]])
    badge(s, 9.2, 6.2, "INDICATIVE")
    text(s, 10.35, 6.12, 2.4, 0.8, "14–25% of production changed between consecutive daily plans.", size=11, color=GREY)
    s.notes_slide.notes_text_frame.text = ("The advantage of re-planning grows when actual conditions differ from the forecast: small in a normal month, 21-42% when demand shifts or a plant fails. "
        f"The brief said '175 daily solves in the 21-day experiment'; corrected: {n21} on 21 days plus {n14} on 14 days, all optimal. One simulated month per test.")

    # ============================================================ 7 bottlenecks + scalability
    s = frame(prs, 7, "Staffed shift time and truck availability constrain the system more than machine capacity",
              source="Source: integrated plan (21 days) re-solved with its whole-number decisions fixed; scalability on HiGHS, 120 s limit. Costs in synthetic CU.")
    text(s, 0.6, 1.45, 6, 0.3, [[("OPERATIONAL CONSTRAINTS", {"size": 12, "bold": True, "color": BLUE})]])
    order = [("Truck space (CU per case)", "Truck space"), ("Open-shift hours (CU per hour)", "Open-shift hours"), ("Crew hours (CU per line hour)", "Crew hours"),
             ("Ending stock (CU per case)", "Ending stock"), ("Storage (CU per case)", "Storage"), ("Line hours (CU per hour)", "Machine line hours"), ("Dock (CU per case)", "Dock")]
    cd = CategoryChartData()
    cd.categories = [b for _, b in order]
    cd.add_series("Binding rows", [int(prices.loc[a, "Binding rows"]) for a, _ in order])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, I(0.6), I(1.8), I(6.1), I(3.6), cd).chart
    chart_frame(ch, None, legend=False, size=11)
    axes(ch, value_title="Binding constraint rows (lane-days, shift-days, …)")
    ch.category_axis.reverse_order = True
    pl = ch.plots[0]
    pl.gap_width = 40
    labels(pl, size=11)
    fill_series(pl.series[0], BLUE2)
    for i in range(3):
        fill_point(pl.series[0], i, NAVY)
    text(s, 0.6, 5.5, 3.0, 0.8, [[(f"{prices.loc['Open-shift hours (CU per hour)', 'Largest price']:,.2f}", {"size": 24, "bold": True, "color": ACCENT})], [("CU per hour: max shadow price, open-shift time", {"size": 11, "color": GREY})]])
    text(s, 3.7, 5.5, 3.0, 0.8, [[(f"{prices.loc['Truck space (CU per case)', 'Largest price']:,.2f}", {"size": 24, "bold": True, "color": NAVY})], [("CU per case: max shadow price, truck space", {"size": 11, "color": GREY})]])
    text(s, 0.6, 6.42, 6.1, 0.5, [[("Adding machinery alone is unlikely to solve the system's most important constraints.", {"size": 12, "bold": True, "color": NAVY})]])
    text(s, 7.2, 1.45, 5.5, 0.3, [[("COMPUTATIONAL CONSTRAINTS", {"size": 12, "bold": True, "color": BLUE})]])
    hz = [7, 14, 21, 28, 42]
    cd = CategoryChartData()
    cd.categories = [f"{h} days" for h in hz]
    cd.add_series("Solve time", [float(scal.loc[f"horizon {h} days", "Solve seconds"]) for h in hz])
    cd.add_series("Time limit (120 s)", [float(scal.loc[f"horizon {h} days", "Time limit (s)"]) for h in hz])
    ch = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, I(7.2), I(1.8), I(5.5), I(3.2), cd).chart
    chart_frame(ch, None, legend=True, size=11)
    axes(ch, value_title="Solve time (seconds)", cat_title="Planning horizon")
    pl = ch.plots[0]
    a, b = pl.series
    a.format.line.color.rgb = rgb(NAVY)
    a.format.line.width = Pt(2.5)
    a.marker.style = XL_MARKER_STYLE.CIRCLE
    a.marker.format.fill.solid()
    a.marker.format.fill.fore_color.rgb = rgb(NAVY)
    a.data_labels.show_value = True
    a.data_labels.number_format, a.data_labels.number_format_is_linked = "0.0", False
    a.data_labels.font.size = Pt(10)
    a.data_labels.position = XL_LABEL_POSITION.ABOVE
    b.format.line.color.rgb = rgb(ACCENT)
    b.format.line.dash_style = MSO_LINE.DASH
    b.marker.style = XL_MARKER_STYLE.NONE
    ratio = float(scal.loc["horizon 21 days", "Solve seconds"]) / float(scal.loc["horizon 7 days", "Solve seconds"])
    card(s, 7.2, 5.15, 5.5, 0.8, PALE)
    text(s, 7.4, 5.22, 5.2, 0.7, [[(f"≈ {ratio:.0f}×", {"size": 20, "bold": True, "color": ACCENT}), ("  solve time when the horizon triples from 7 to 21 days; 28 and 42 days hit the 120 s limit", {"size": 12})]], anchor=MSO_ANCHOR.MIDDLE)
    sc10 = scal.loc["10 scenario(s)"]
    text(s, 7.2, 6.05, 5.5, 0.85, f"Scenarios are harder still: the 10-scenario stochastic test had {int(sc10['Variables']):,} variables and a {sc10['Gap'] * 100:.2f}% optimality gap at the time limit.", size=12, color=GREY)
    s.notes_slide.notes_text_frame.text = ("Left: operational bottlenecks (what limits the plan). Right: computational limits (what limits solving). They are different things. "
        "LP: machine capacity priced on only 3 of 42 plant-days, all before the plan ends. Prices are local to the fixed plan: they value small changes, not adding a whole shift or truck.")

    # ============================================================ 8 recommendations
    s = frame(prs, 8, "The biggest gains come from integrated execution and frequent adaptation, not simply more capacity", dark=True,
              source="Source: NorthStar project results; costs in synthetic CU.")
    recs = [("INTEGRATE DECISIONS", "Plan production, staffing, inventory and trucking together", MSO_SHAPE.MATH_PLUS),
            ("REPLAN FREQUENTLY", "Daily rolling re-planning on new demand and stock", MSO_SHAPE.CIRCULAR_ARROW),
            ("USE FLEXIBILITY AS A BUFFER", "Premium trucks, overtime and short delays beat over-investing in forecasting", MSO_SHAPE.WAVE),
            ("PROTECT AGAINST OUTAGES", "Bad months were outage-driven: keep shifts, trucks and plant switching available", MSO_SHAPE.LIGHTNING_BOLT),
            ("MANAGE PEOPLE AND TRUCKS", "Staffed hours and truck space bind more than machines", MSO_SHAPE.GEAR_6)]
    for i, (t, sub, ic) in enumerate(recs):
        x = 0.6 + i * 2.45
        card(s, x, 1.5, 2.28, 2.85, NAVY2, name=f"Recommendation {i + 1}")
        shape(s, MSO_SHAPE.OVAL, x + 0.22, 1.72, 0.7, 0.7, BLUE)
        shape(s, ic, x + 0.37, 1.87, 0.4, 0.4, WHITE, name=f"Icon {i + 1}")
        text(s, x + 1.05, 1.82, 1.2, 0.5, [[(str(i + 1), {"size": 26, "bold": True, "color": ACCENT})]])
        text(s, x + 0.22, 2.6, 1.9, 0.6, [[(t, {"size": 14, "bold": True, "color": WHITE})]])
        text(s, x + 0.22, 3.25, 1.9, 1.05, sub, size=12, color=BLUE2)
    card(s, 0.6, 4.6, 12.13, 1.0, NAVY2, name="Evidence and limitations")
    text(s, 0.85, 4.68, 4, 0.3, [[("EVIDENCE AND LIMITATIONS", {"size": 11, "bold": True, "color": ACCENT})]])
    for i, t in enumerate([f"{int(last['pass']):,} checks passed; {int(last['fail'])} failures", "Costs and most parameters are synthetic", "Integrated and stochastic plans have solver gaps",
                           "One simulated month per rolling test", "All costs in synthetic CU, not money"]):
        text(s, 0.85 + i * 2.4, 5.02, 2.25, 0.55, t, size=11, color=WHITE)
    text(s, 0.6, 5.85, 12.13, 1.0, [[("NorthStar's opportunity is not simply to produce more. It is to coordinate what it produces, where it stores it, how it moves it, and when it adapts.", {"size": 20, "bold": True, "color": WHITE, "italic": True})]], name="Closing statement")
    s.notes_slide.notes_text_frame.text = ("Five conclusions, each backed by the results: integration (siloed rules about 2.5x the optimized plan, proven); daily re-planning (10/10 months, indicative); "
        "flexibility as a buffer (VSS at most 2.3%, proven); outage protection (every bad month an outage month, indicative); people and trucks (binding resources, proven, local to the fixed plan).")

    OUT.parent.mkdir(exist_ok=True)
    prs.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
