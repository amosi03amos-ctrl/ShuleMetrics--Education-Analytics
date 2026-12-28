import pandas as pd
import plotly.express as px
import streamlit as st
from src.core import LEVELS, fetch, parse, primary, years_available
from src import brand, charts, report, stats

st.set_page_config(page_title="ShuleMetrics", page_icon="🎓", layout="wide")
st.markdown(brand.css(), unsafe_allow_html=True)
st.markdown(f"""<div class="hero"><img src="{brand.uri(brand.logo('shulemetrics_logo.png'))}">
<h3>Turning NECTA results into clear school insights</h3>
<div>Choose an examination level, enter a school centre number and get charts, subject and gender
analysis, and downloadable reports. Free, with no account.</div></div>""", unsafe_allow_html=True)

@st.cache_data(ttl=3600, show_spinner="Checking NECTA for available years...")
def available(level, centre):
    return years_available(level, centre)

@st.cache_data(ttl=3600, show_spinner="Getting results...")
def load(level, centre, year):
    return parse(level, fetch(level, centre, year))

def show(fig, where=st):
    where.plotly_chart(fig, use_container_width=True)

a, b = st.columns(2)
level = a.selectbox("Examination level", list(LEVELS))
centre = b.text_input("Centre number", placeholder="PS1106018" if primary(level) else "S0101")
if st.button("Analyse"):
    st.session_state.query = (level, centre.strip().upper())

def footer():
    st.divider()
    left, right = st.columns([1, 5])
    left.image(brand.logo("zanda_logo.png"), width=110)
        right.caption("ShuleMetrics is a product of ZANDA GROUP.  \n"
                  "Data source: NECTA.  \n"
                  "Not affiliated with NECTA.")
    right.markdown(f"**Contact us:** {brand.CONTACT}")

if "query" not in st.session_state:
    footer()
    st.stop()
level, centre = st.session_state.query
try:
    years = available(level, centre)
    year = st.selectbox("Results year", years)
    d = load(level, centre, year)
    subs = stats.subject_table(d)
    if subs.empty:
        raise ValueError("No subject grades found")
except Exception as error:
    st.error(f"Could not load results: {error}")
    st.stop()

st.header(d["school"])
problems, notes = stats.validate(d)
for text in problems:
    st.warning("Does not match NECTA: " + text)
if not problems and d["official"]:
    st.success("Overall results match NECTA's summary.")
for text in notes:
    st.caption(text)

over, res, gender = stats.overview(d), stats.results(d), stats.gender_subjects(d)
counts, pct = stats.by_sex(d)
grades = LEVELS[level]["grades"]
for col, key in zip(st.columns(5), ["Listed", "Graded", "Girls", "Boys", "Pass rate %"]):
    col.metric(key, over[key])

tabs = st.tabs(["Highlights", "General", "Subjects", "Gender", "History", "Candidates", "Reports"])
with tabs[0]:
    for text in stats.findings(d):
        st.markdown("- " + text)
    l, r = st.columns(2)
    show(charts.donut(res.Result, res.Candidates, "Overall results"), l)
    show(charts.donut(grades, subs[grades].sum().values, "All subject grades"), r)
with tabs[1]:
    show(charts.style(px.bar(res, x="Result", y="Candidates", color="Result", text="Candidates",
                             color_discrete_map=brand.COLOURS, title="Candidates by overall result")))
    show(charts.style(px.funnel(res, x="Candidates", y="Result", title="Results from best to worst")))
    st.dataframe(res, hide_index=True)
    st.caption(f"Pass means: {', '.join(LEVELS[level]['passing'])}. NECTA: {d['score']}")
with tabs[2]:
    show(charts.ranking(subs, "pass_pct", "Subject ranking by pass rate (%)"))
    show(charts.ranking(subs, "A_B_pct", "Share of A and B grades (%)", brand.GOLD))
    show(charts.stacked(subs, level))
    show(charts.heatmap(subs, level))
    for grade in ["A", "B", grades[-1]]:
        show(charts.ranking(subs, grade, f"Number of {grade} grades by subject", brand.COLOURS[grade]))
    chosen = st.selectbox("Look at one subject", subs.subject)
    row = subs[subs.subject == chosen].iloc[0]
    show(charts.donut(grades, [row[x] for x in grades], f"{chosen}: grades"))
    st.dataframe(subs, hide_index=True)
with tabs[3]:
    l, r = st.columns(2)
    show(charts.donut(["Girls", "Boys"], [over["Girls"], over["Boys"]], "Candidates by sex"), l)
    show(charts.by_sex_bars(pct, level), r)
    keys = LEVELS[level]["results"]
    for col, (sex, label) in zip(st.columns(2), [("F", "Girls"), ("M", "Boys")]):
        row = counts[counts.sex == sex]
        if not row.empty:
            show(charts.donut(keys, row[keys].iloc[0].values, f"{label}: overall results"), col)
    if gender.empty:
        st.info("Subject comparison needs both girls and boys.")
    else:
        show(charts.versus(gender, "pass_pct", "Pass rate by subject: girls and boys"))
        show(charts.versus(gender, "AB_pct", "A and B share: girls and boys"))
        show(charts.gap(gender))
        st.dataframe(gender, hide_index=True)
        st.caption("A small p_adjusted suggests a difference unlikely to be chance. It does not explain the cause.")
with tabs[4]:
    if len(years) < 2:
        st.info("NECTA has only one year for this school here.")
    elif st.button("Compare years"):
        history, per_subject, mix = [], [], []
        for y in sorted(years):
            try:
                h = load(level, centre, y)
                if stats.validate(h)[0]:
                    raise ValueError("totals do not match NECTA")
                history.append({"Year": str(y), **stats.overview(h)})
                per_subject.append(stats.subject_table(h).assign(Year=str(y)))
                mix.append(stats.results(h).assign(Year=str(y)))
            except Exception as error:
                st.caption(f"{y} left out: {error}")
        if history:
            history = pd.DataFrame(history)
            history["Change (points)"] = history["Pass rate %"].diff().round(1)
            st.dataframe(history, hide_index=True)
            show(charts.style(px.line(history, x="Year", y="Pass rate %", markers=True, title="Pass rate by year")))
            show(charts.style(px.bar(pd.concat(mix), x="Year", y="Percent", color="Result",
                                     color_discrete_map=brand.COLOURS, title="Result mix by year (%)")))
            show(charts.style(px.line(pd.concat(per_subject), x="Year", y="pass_pct", color="subject",
                                      markers=True, title="Subject pass rate by year (%)")))
with tabs[5]:
    points = d["candidates"].dropna(subset=["points"])
    if points.empty:
        st.info("This level has no points; see the General tab.")
    else:
        show(charts.style(px.histogram(points, x="points", title="Aggregate points (lower is better)")))
with tabs[6]:
    sheets = {"Summary": pd.DataFrame([over]), "Findings": pd.DataFrame({"Finding": stats.findings(d)}),
              "Results": res, "Subjects": subs, "Gender results": pct,
              "Candidates": d["candidates"][["sex", "result", "points"]].sample(frac=1)}
    if not gender.empty:
        sheets["Gender subjects"] = gender
    name = f"ShuleMetrics_{level}_{centre}_{year}"
    st.download_button("Download Excel report", report.excel(sheets), name + ".xlsx")
    st.download_button("Download PDF report", report.pdf("ShuleMetrics report", d, d["school"], year),
                       name + ".pdf", "application/pdf")
footer()
