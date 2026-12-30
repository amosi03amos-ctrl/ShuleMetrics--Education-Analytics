"""Excel and PDF downloads."""
from datetime import date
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
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, Image, PageBreak, Spacer, KeepTogether
from src import brand, stats
from src.core import LEVELS
from src.lang import LANG, tr, trdf

hx = lambda c: colors.HexColor(c)

def excel(sheets):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in sheets.items():
            trdf(df).to_excel(w, sheet_name=tr(name)[:31], index=False)
    return buf.getvalue()

def image(name, width):
    data = brand.logo(name)
    w, h = ImageReader(BytesIO(data)).getSize()
    return Image(BytesIO(data), width=width, height=width * h / w)

def table(df):
    return Table([[tr(x) for x in row] for row in [list(df.columns)] + df.astype(str).values.tolist()], repeatRows=1, style=[
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey), ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("BACKGROUND", (0, 0), (-1, 0), hx(brand.MAROON)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, hx("#F7F1E3")])])

def legend(d, items, x, y):
    key = Legend()
    key.x, key.y, key.fontSize, key.columnMaximum, key.alignment = x, y, 7.5, 8, "right"
    key.colorNamePairs = [(hx(c), t) for c, t in [(c, tr(t)) for c, t in items]]
    d.add(key)

def pie(title, labels, values):
    d, chart = Drawing(265, 150), Pie()
    d.add(String(0, 138, tr(title), fontSize=9, fillColor=hx(brand.MAROON)))
    keep = [(k, int(v)) for k, v in zip(labels, values) if v > 0]
    if keep:
        chart.x, chart.y, chart.width, chart.height = 5, 10, 115, 115
        chart.data, chart.labels = [v for _, v in keep], None
        for i, (k, _) in enumerate(keep):
            chart.slices[i].fillColor = hx(brand.colour(k))
        d.add(chart)
        total = sum(chart.data)
        legend(d, [(brand.colour(k), f"{k}: {v} ({100 * v / total:.1f}%)") for k, v in keep], 135, 100)
    return d

def bars(names, series, stacked=False):
    d, chart = Drawing(535, 200), VerticalBarChart()
    chart.x, chart.y, chart.width, chart.height = 55, 70, 410, 120
    chart.data = [list(v) for _, v, _ in series]
    chart.categoryAxis.categoryNames = [str(n)[:18] for n in names]
    chart.categoryAxis.labels.angle, chart.categoryAxis.labels.boxAnchor = 40, "ne"
    chart.categoryAxis.labels.fontSize = 6.5
    chart.categoryAxis.style = "stacked" if stacked else "parallel"
    chart.valueAxis.valueMin = 0
    for i, (_, _, shade) in enumerate(series):
        chart.bars[i].fillColor, chart.bars[i].strokeColor = hx(shade), None
    d.add(chart)
    if len(series) > 1:
        legend(d, [(c, label) for label, _, c in series], 485, 180)
    return d

def pdf(title, d, school, year, lang="en"):
    LANG.set(lang)
    st = getSampleStyleSheet()
    st["Heading1"].textColor = st["Heading2"].textColor = hx(brand.MAROON)
    st["Heading1"].keepWithNext = 1  # no heading left alone at the foot of a page
    st["BodyText"].fontSize, st["BodyText"].leading = 10, 14
    P = lambda text, s="BodyText": Paragraph(escape(tr(str(text))), st[s])
    level = d["level"]
    grades, passing = LEVELS[level]["grades"], LEVELS[level]["passing"]
    over, res, subs, g = stats.overview(d), stats.results(d), stats.subject_table(d), stats.gender_subjects(d)
    counts = stats.by_sex(d)[0]
    names, best, weak = subs.subject.tolist(), subs.iloc[0], subs.iloc[-1]
    top = res.loc[res.Candidates.idxmax()]
    figure, tables = iter(range(1, 50)), iter(range(1, 50))

    def block(kind, heading, intro, item, meaning="", section=""):
        number = next(figure if kind == "Figure" else tables)
        parts = ([P(section, "Heading1")] if section else []) + [P(f"{kind} {number}: {heading}", "Heading3"), P(intro), Spacer(1, 4), item]
        if meaning:
            parts += [Spacer(1, 4), P(meaning)]
        return KeepTogether(parts + [Spacer(1, 10)])

    contact = Paragraph(escape(getattr(brand, "CONTACT", "")), ParagraphStyle("c", alignment=1, fontSize=14, leading=18))
    story = [Spacer(1, 30), image("shulemetrics_logo.png", 320), Spacer(1, 40), P(school, "Title"),
             P("School Examination Performance Report", "Title"), P(f"{level} {year}", "Title"),
             Spacer(1, 80), image("zanda_logo.png", 140), Spacer(1, 20), contact, PageBreak()]

    story += [P("1. Introduction", "Heading1"),
              P(f"This report presents the {level} {year} examination results of {school}. It covers overall "
                "performance, performance in each subject and a comparison of girls and boys. The figures are "
                "calculated from results published by the National Examinations Council of Tanzania (NECTA)."),
              P("2. Summary", "Heading1"),
              P(f"{over['Listed']} candidates were listed and {over['Graded']} received a result. The pass rate was "
                f"{over['Pass rate %']}%, where a pass means {', '.join(passing)}. The most common result was "
                f"{top.Result} ({top.Candidates} candidates). The strongest subject was {best.subject} and the "
                f"subject needing most attention was {weak.subject}. NECTA performance measure: {d['score']}.")]
    total = subs[grades].sum()
    story += [P("3. Overall performance", "Heading1"),
              block("Figure", "Overall results and subject grades",
                    "The first chart shows candidates by overall result. The second shows all subject grades together. "
                    "Green is the best and red the weakest.",
                    Table([[pie("Overall results", res.Result, res.Candidates),
                            pie("All subject grades", grades, total.values)]]),
                    f"Result {top.Result} was the most common, and grade {total.idxmax()} was the most frequent subject grade."),
              block("Table", "Candidates by overall result", "This table gives the number and share of candidates "
                    "in each result group.", table(res))]
    story += [block("Figure", "Pass rate by subject", "This chart ranks subjects from the highest to the lowest pass rate.",
                    bars(names, [("Pass %", subs.pass_pct, brand.MAROON)]),
                    f"{best.subject} ranked first ({best.pass_pct}%) and {weak.subject} last ({weak.pass_pct}%).", section="4. Subject performance"),
              block("Figure", "Grade distribution by subject", "Each bar shows the share of candidates at each grade.",
                    bars(names, [(x, (100 * subs[x] / subs.n), brand.colour(x)) for x in grades], stacked=True),
                    "A larger green portion means stronger performance; a larger red portion shows where support is needed.")]
    picks = ["A", "B", grades[-1]]
    meaning = " ".join(f"Most {x} grades: {subs.loc[subs[x].idxmax()].subject} ({int(subs[x].max())})."
                       for x in picks if subs[x].max() > 0)
    story += [block("Figure", "Top and lowest grades", f"This chart compares the number of A, B and {grades[-1]} "
                    "grades in each subject.", bars(names, [(x, subs[x], brand.colour(x)) for x in picks]), meaning),
              block("Table", "Subject results in detail", "Grade counts, number of candidates (n), pass percentage "
                    "and share of A and B grades.", table(subs))]

    story += [P("5. Gender analysis", "Heading1")]
    keys = LEVELS[level]["results"]
    pies = [pie(label, keys, counts[counts.sex == s][keys].iloc[0]) if s in set(counts.sex)
            else P(f"No {label.lower()} candidates.") for s, label in (("F", "Girls"), ("M", "Boys"))]
    story.append(block("Figure", "Overall results of girls and boys",
                       f"The school had {over['Girls']} girls and {over['Boys']} boys. The charts show the results "
                       "within each group.", Table([pies])))
    if g.empty:
        story.append(P("Subjects could not be compared, because none was taken by both girls and boys."))
    else:
        both = lambda col: bars(g.subject, [("Girls", g["girls_" + col], brand.MAROON), ("Boys", g["boys_" + col], brand.GOLD)])
        lead = lambda s: ", ".join(s) or "no subject"
        story += [block("Figure", "Pass rate by subject and sex", "This chart compares the pass rates of girls and boys.", both("pass_pct")),
                  block("Figure", "A and B grades by sex", "This chart compares the share of high grades.", both("AB_pct"),
                        f"Girls were ahead in: {lead(g[g.girls_AB_pct > g.boys_AB_pct].subject)}. "
                        f"Boys were ahead in: {lead(g[g.boys_AB_pct > g.girls_AB_pct].subject)}."),
                  block("Table", "Subject comparison", "Pass percentages, their gap in points and an adjusted p value. "
                        "A value below 0.05 suggests the gap is unlikely to be chance; it does not explain the cause.",
                        table(g[["subject", "girls_n", "boys_n", "girls_pass_pct", "boys_pass_pct", "diff_points", "p_adjusted"]]
                              .round(2).set_axis(["Subject", "Girls", "Boys", "Girls %", "Boys %", "Gap", "p value"], axis=1)))]
    low = subs.sort_values(["pass_pct", "A_B_pct"]).head(3).subject
    story += [KeepTogether([P("6. Conclusions and recommendations", "Heading1"),
              P(f"The school recorded a pass rate of {over['Pass rate %']}%. {best.subject} was the strongest subject."),
              P(f"• Give first attention to: {', '.join(low)}."),
              P(f"• Share teaching practice from {best.subject} with other subject teams."),
              P("• Review these results with subject teachers and set measurable targets for the next examination."),
              Spacer(1, 24), P("Prepared by ZANDA GROUP through ShuleMetrics."),
              P(f"Source: NECTA. Generated {date.today():%d %B %Y}. ShuleMetrics is not affiliated with NECTA.")])]

    def page(c, doc):
        c.setStrokeColor(hx(brand.GOLD))
        c.line(30, 42, 565, 42)
        c.setFont("Helvetica", 8)
        c.drawString(30, 30, tr("ShuleMetrics | A ZANDA GROUP product"))
        c.drawRightString(565, 30, tr(f"Page {doc.page}"))
        c.drawString(30, 18, getattr(brand, "CONTACT", ""))

    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=30, rightMargin=30, topMargin=30, bottomMargin=52,
                      title=f"{school} {level} {year}").build(story, onFirstPage=page, onLaterPages=page)
    return buf.getvalue()
