"""Excel and PDF downloads."""
from io import BytesIO
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, Image, PageBreak, Spacer
from src.brand import MAROON, GOLD, colour, logo
from src.core import LEVELS
from src import brand
from src import stats

hx = colors.HexColor

def excel(sheets):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in sheets.items():
            df.to_excel(w, sheet_name=name, index=False)
    return buf.getvalue()

def image(name, width):
    data = logo(name)
    w, h = ImageReader(BytesIO(data)).getSize()
    return Image(BytesIO(data), width=width, height=width * h / w)

def table(df, heat=()):
    cmds = [("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey), ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("BACKGROUND", (0, 0), (-1, 0), hx(MAROON)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    for j, col in enumerate(df.columns):
        if col in heat:
            cmds.append(("BACKGROUND", (j, 0), (j, 0), hx(colour(col))))
    return Table([list(df.columns)] + df.astype(str).values.tolist(), repeatRows=1, style=cmds)

def legend(d, items, x, y):
    key = Legend()
    key.x, key.y, key.fontSize, key.columnMaximum, key.alignment = x, y, 8, 8, "right"
    key.colorNamePairs = [(hx(c), text) for c, text in items]
    d.add(key)

def pie(title, labels, values):
    d, chart = Drawing(380, 190), Pie()
    d.add(String(0, 175, title, fontSize=10, fillColor=hx(MAROON)))
    keep = [(k, v) for k, v in zip(labels, values) if v > 0]
    if not keep:
        return d
    chart.x, chart.y, chart.width, chart.height = 20, 10, 150, 150
    chart.data, chart.labels = [v for _, v in keep], None
    for i, (k, _) in enumerate(keep):
        chart.slices[i].fillColor = hx(colour(k))
    d.add(chart)
    total = sum(chart.data)
    legend(d, [(colour(k), f"{k}: {v} ({100 * v / total:.1f}%)") for k, v in keep], 200, 140)
    return d

def bars(title, names, series, stacked=False, top=100):
    """series = list of (label, values)."""
    d, chart = Drawing(535, 260), VerticalBarChart()
    d.add(String(0, 248, title, fontSize=10, fillColor=hx(MAROON)))
    chart.x, chart.y, chart.width, chart.height = 60, 95, 405, 140
    chart.data = [list(v) for _, v in series]
    chart.categoryAxis.categoryNames = [n[:22] for n in names]
    chart.categoryAxis.labels.angle, chart.categoryAxis.labels.boxAnchor = 40, "ne"
    chart.categoryAxis.labels.fontSize = 7
    chart.categoryAxis.style = "stacked" if stacked else "parallel"
    chart.valueAxis.valueMin = 0
    if top:
        chart.valueAxis.valueMax = top
    shades = [MAROON if label in ("Value", "Girls") else colour(label) for label, _ in series]
    for i, shade in enumerate(shades):
        chart.bars[i].fillColor, chart.bars[i].strokeColor = hx(shade), None
    d.add(chart)
    if len(series) > 1:
        legend(d, [(s, label) for s, (label, _) in zip(shades, series)], 485, 220)
    return d

def pdf(title, d, school, year):
    styles = getSampleStyleSheet()
    styles["Heading2"].textColor = hx(MAROON)
    P = lambda text, style="BodyText": Paragraph(escape(text), styles[style])
    level, grades = d["level"], LEVELS[d["level"]]["grades"]
    over, res, subs, g = stats.overview(d), stats.results(d), stats.subject_table(d), stats.gender_subjects(d)
    counts, pct = stats.by_sex(d)
    names = subs.subject.tolist()
    percent = [(x, (100 * subs[x] / subs.n).round(1)) for x in grades]
    total = subs[grades].sum()
    story = [image("shulemetrics_logo.png", 320), Spacer(1, 20), P(school, "Title"), P(f"{title} - {level} {year}", "Title"),
             Spacer(1, 50), image("zanda_logo.png", 150), Spacer(1, 20),
             Paragraph(getattr(brand, "CONTACT", ""),
                       ParagraphStyle("contact", alignment=1, fontSize=15, leading=20)), PageBreak(),
             P("Key findings", "Heading2"),
             P(f"{over['Listed']} listed, {over['Graded']} graded, {over['Girls']} girls, {over['Boys']} boys. "
               f"Pass rate {over['Pass rate %']}%. NECTA: {d['score']}.")] + [P("• " + x) for x in stats.findings(d)]
    story += [PageBreak(), P("Overall performance", "Heading2"),
              pie("Overall results", res.Result, res.Candidates),
              pie("All subject grades", grades, [int(total[x]) for x in grades]),
              bars("Candidates by overall result", res.Result.tolist(), [("Value", res.Candidates)], top=None),
              table(res), PageBreak(), P("Subject analysis", "Heading2"),
              bars("Pass rate by subject (%)", names, [("Value", subs.pass_pct)]),
              bars("Grade mix by subject (%)", names, percent, stacked=True, top=None)]
    for x in ["A", "B", grades[-1]]:
        story.append(bars(f"Number of {x} grades by subject", names, [(x, subs[x])], top=None))
    story += [PageBreak(), P("Subject table", "Heading2"), table(subs, heat=grades),
              PageBreak(), P("Gender analysis", "Heading2")]
    sexes = [("F", "Girls"), ("M", "Boys")]
    story.append(pie("Candidates by sex", ["Girls", "Boys"], [over["Girls"], over["Boys"]]))
    keys = LEVELS[level]["results"]
    for sex, label in sexes:
        story.append(pie(f"{label}: overall results", keys, [int(v) for v in counts[counts.sex == sex][keys].iloc[0]])
                     if sex in set(counts.sex) else P(f"No {label.lower()} candidates."))
    if g.empty:
        story.append(P("No subject was taken by both girls and boys, so there is no subject comparison."))
    else:
        story += [bars("Pass rate: girls and boys (%)", g.subject.tolist(), [("Girls", g.girls_pass_pct), ("Boys", g.boys_pass_pct)]),
                  bars("A and B share: girls and boys (%)", g.subject.tolist(), [("Girls", g.girls_AB_pct), ("Boys", g.boys_AB_pct)]),
                  table(g[["subject", "girls_n", "boys_n", "girls_pass_pct", "boys_pass_pct", "diff_points", "p_adjusted"]].round(2)
                        .set_axis(["subject", "girls", "boys", "girls %", "boys %", "gap", "p adj."], axis=1)),
                  P("A small p_adjusted suggests a difference unlikely to be chance. It does not explain the cause.")]
    weak = subs.iloc[-1]
    story += [P("Recommendation", "Heading2"),
              P(f"Start academic support with {weak.subject} (pass {weak.pass_pct}%, {weak.n} candidates)."),
              P("Source: NECTA results. ShuleMetrics is a ZANDA GROUP product and is not affiliated with NECTA.")]

    def page(canvas, doc):
        canvas.setStrokeColor(hx(GOLD))
        canvas.line(30, 42, 565, 42)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(30, 30, "ShuleMetrics | A ZANDA GROUP product")
        canvas.drawRightString(565, 30, f"Page {doc.page}")
        canvas.drawString(30, 18, getattr(brand, "CONTACT", ""))

    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=30, rightMargin=30, topMargin=28,
                      bottomMargin=52).build(story, onFirstPage=page, onLaterPages=page)
    return buf.getvalue()
