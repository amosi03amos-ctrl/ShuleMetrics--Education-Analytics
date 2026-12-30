"""Interactive charts."""
import plotly.express as px
from src.brand import COLOURS, MAROON
from src.core import LEVELS

def style(fig):
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", title_font_color="#B8862B")
    return fig

def donut(labels, values, title):
    fig = px.pie(names=labels, values=values, hole=.45, color=labels, color_discrete_map=COLOURS, title=title)
    fig.update_traces(textinfo="label+percent", sort=False)
    return style(fig)

def long_grades(subs, level):
    m = subs.melt(id_vars=["subject", "n"], value_vars=LEVELS[level]["grades"], var_name="Grade", value_name="Count")
    m["Percent"] = (100 * m.Count / m.n).round(1)
    return m

def stacked(subs, level):
    return style(px.bar(long_grades(subs, level), x="Percent", y="subject", color="Grade", orientation="h",
                        color_discrete_map=COLOURS, title="Grade mix in every subject (%)",
                        height=max(400, 32 * len(subs))))

def heatmap(subs, level):
    grid = long_grades(subs, level).pivot(index="subject", columns="Grade", values="Percent")[LEVELS[level]["grades"]]
    return style(px.imshow(grid, text_auto=True, aspect="auto", color_continuous_scale=["#FFFFFF", "#C9A04E", MAROON],
                           title="Heatmap: % of candidates by subject and grade", height=max(400, 32 * len(subs))))

def ranking(subs, column, title, shade=MAROON):
    fig = px.bar(subs.sort_values(column), x=column, y="subject", orientation="h", text=column, title=title,
                 height=max(380, 28 * len(subs)))
    return style(fig.update_traces(marker_color=shade))

def by_sex_bars(pct, level):
    m = pct.melt(id_vars="sex", var_name="Result", value_name="Percent")
    m["Group"] = m.sex.map({"F": "Girls", "M": "Boys"})
    return style(px.bar(m, x="Result", y="Percent", color="Group", barmode="group",
                        color_discrete_map=COLOURS, title="Overall results by sex (%)"))

def versus(gender, suffix, title):
    d = gender.rename(columns={"girls_" + suffix: "Girls", "boys_" + suffix: "Boys"})
    return style(px.bar(d, x="subject", y=["Girls", "Boys"], barmode="group", color_discrete_map=COLOURS,
                        title=title, labels={"value": "Percent", "variable": "Group"}))

def gap(gender):
    d = gender.assign(Gap=(gender.girls_AB_pct - gender.boys_AB_pct).round(1)).sort_values("Gap")
    d["Ahead"] = d.Gap.map(lambda x: "Girls" if x >= 0 else "Boys")
    return style(px.bar(d, x="Gap", y="subject", color="Ahead", orientation="h", color_discrete_map=COLOURS,
                        title="Who leads? A and B gap, girls minus boys (points)", height=max(380, 28 * len(d))))
