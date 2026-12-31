import re
import pandas as pd
import plotly.express as px
import streamlit as st
from src.core import LEVELS, fetch, parse, primary, years_available
from src import brand, charts, finder, report, stats, theme
from src.lang import LANG, tr, trdf, trfig

st.set_page_config(page_title="ShuleMetrics", page_icon="🎓", layout="wide", initial_sidebar_state="auto")
st.markdown(theme.css(), unsafe_allow_html=True)
ICONS = {"Highlights": "⭐", "General": "📊", "Subjects": "📚", "Gender": "👥", "Compare": "⚖️", "History": "📈",
         "Candidates": "🎓", "Reports": "📄"}
language = st.radio("Language / Lugha", ["English", "Kiswahili"], horizontal=True)
LANG.set("sw" if language == "Kiswahili" else "en")
analysed = "query" in st.session_state
if analysed:
    section = st.sidebar.radio(tr("Section"), list(ICONS), key="section", format_func=lambda x: f"{ICONS[x]}  {tr(x)}")
    if st.session_state.setdefault("choice", section) != section:
        st.session_state.choice = section
        st.session_state.taps = st.session_state.get("taps", 0) + 1
    with st.sidebar:
        theme.close_sidebar(st.session_state.get("taps", 0))
st.markdown("""<style>.hero, .logobox {background:#fff !important; color:#2B2B2E !important; color-scheme:only light;
border-radius:14px; box-shadow:0 2px 10px rgba(0,0,0,.15);} .hero div {color:#2B2B2E;}
.logobox {display:inline-block; padding:8px;}
.block-container {background:transparent !important;}
div[data-testid="stMetric"] {background:rgba(201,160,78,.16) !important;}
button[data-baseweb="tab"][aria-selected="true"] {color:#C9A04E !important;}
div[data-baseweb="tab-highlight"] {background:#C9A04E !important;}</style>""", unsafe_allow_html=True)
@st.cache_data(ttl=3600, show_spinner="Checking NECTA for available years...")
def available(level, centre):
    return years_available(level, centre)

@st.cache_data(ttl=3600, max_entries=50, show_spinner="Getting results...")
def load(level, centre, year):
    return parse(level, fetch(level, centre, year))

def show(fig, where=st):
    fig = trfig(fig)
    fig.update_layout(dragmode=False)
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    where.plotly_chart(fig, use_container_width=True,
                       config={"displayModeBar": False, "doubleClick": False, "scrollZoom": False})

@st.cache_data(ttl=86400, show_spinner="Loading the school list...")
def listing(url):
    return finder.read(url)

@st.cache_data(ttl=86400, show_spinner="Looking for the school list...")
def first_list(level):
    for y in LEVELS[level]["years"]:
        try:
            return finder.start(level, y)
        except ValueError:
            pass
    raise ValueError("NECTA's school list could not be reached")

def score_value(text):
    hit = re.search(r"(\d+(?:\.\d+)?)", str(text).split(":")[-1])
    return float(hit.group(1)) if hit else None

def pick_school(level, key):
    """Choose a school by name or number. Returns a centre number or empty text."""
    mode = st.radio(tr("Search by"), ["School name", "Centre number"], horizontal=True, format_func=tr, key=f"m{key}")
    if mode == "Centre number":
        return st.text_input(tr("Centre number"), key=f"c{key}", placeholder="PS1106018" if primary(level) else "S0101").strip().upper()
    try:
        schools, areas = listing(first_list(level))
        for step, label in enumerate(["Region", "District"]):
            if schools or not areas:
                break
            pick = st.selectbox(tr(label), list(areas), index=None, placeholder=tr(f"Choose a {label.lower()}"), key=f"r{key}{step}")
            if not pick:
                return ""
            schools, areas = listing(areas[pick])
        if schools:
            name = st.selectbox(tr("School name (type to search)"), sorted(schools), index=None,
                                placeholder=tr("Start typing the school name"), key=f"s{key}")
            return schools.get(name, "")
    except Exception as error:
        st.warning(tr(f"School names are unavailable right now ({error}). Use the centre number."))
    return ""

def rate(c, sex, level):
    sat = c[c.result.isin(LEVELS[level]["results"]) & (c.sex == sex)]
    return round(100 * sat.result.isin(LEVELS[level]["passing"]).mean(), 1) if len(sat) else None

def footer():
    st.divider()
    left, right = st.columns([1, 5])
    left.markdown(f'<div class="logobox"><img width="100" src="{brand.uri(brand.logo("zanda_logo.png"))}"></div>',
                  unsafe_allow_html=True)
    right.caption(tr("ShuleMetrics is a product of ZANDA GROUP.  \nData source: NECTA.  \nNot affiliated with NECTA."))
    right.markdown(tr(f"**Contact us:** {getattr(brand, 'CONTACT', '')}"))

if not analysed:
    st.markdown(f"""<div class="hero"><img src="{brand.uri(brand.logo('shulemetrics_logo.png'))}">
    <h3>{tr('Turning NECTA results into clear school insights')}</h3>
    <div>{tr("Choose an examination level, then find your school by its name or centre number. Get charts, subject and gender analysis, and reports in English or Kiswahili. Free, with no account.")}</div></div>""", unsafe_allow_html=True)

    level = st.selectbox(tr("Examination level"), list(LEVELS))
    mode = st.radio(tr("Search by"), ["School name", "Centre number"], horizontal=True, format_func=tr)
    centre = ""
    if mode == "Centre number":
        centre = st.text_input(tr("Centre number"), placeholder="PS1106018" if primary(level) else "S0101")
    else:
        try:
            schools, areas = listing(first_list(level))
            for step, label in enumerate(["Region", "District"]):
                if schools or not areas:
                    break
                pick = st.selectbox(tr(label), list(areas), index=None, placeholder=tr(f"Choose a {label.lower()}"),
                                    key=f"{level}{step}")
                if not pick:
                    areas = {}
                    break
                schools, areas = listing(areas[pick])
            if schools:
                name = st.selectbox(tr("School name (type to search)"), sorted(schools), index=None,
                                    placeholder=tr("Start typing the school name"), key=f"{level}school")
                centre = schools.get(name, "")
        except Exception as error:
            st.warning(tr(f"School names are unavailable right now ({error}). Use the centre number."))
    if st.button(tr("Analyse")):
        if centre.strip():
            st.session_state.query = (level, centre.strip().upper())
            st.rerun()
        else:
            st.info(tr("Choose a school or enter its centre number first."))
    footer()
    st.stop()

if st.button("⬅ " + tr("New search")):
    for key in ("query", "choice", "files"):
        st.session_state.pop(key, None)
    st.rerun()
level, centre = st.session_state.query
try:
    years = available(level, centre)
    year = st.selectbox(tr("Results year"), years)
    d = load(level, centre, year)
    subs = stats.subject_table(d)
    if subs.empty:
        raise ValueError("No subject grades found")
except Exception as error:
    st.error(tr(f"Could not load results: {error}"))
    st.stop()

st.header(d["school"])
problems, notes = stats.validate(d)
for text in problems:
    st.warning(tr("Does not match NECTA: ") + " " + text)
if section == "Highlights" and not problems and d["official"]:
    st.success(tr("Overall results match NECTA's summary."))
for text in (notes if section == "Highlights" else []):
    st.caption(tr(text))

over, res, gender = stats.overview(d), stats.results(d), stats.gender_subjects(d)
counts, pct = stats.by_sex(d)
grades = LEVELS[level]["grades"]
st.subheader(f"{ICONS[section]} {tr(section)}")
if section == "Compare":
    st.caption(tr("Compare up to 4 schools of the same level. School 1 is the school you analysed."))
    count = st.radio(tr("Number of schools"), [2, 3, 4], horizontal=True)
    picks = [(centre, year)]
    for i in range(1, count):
        st.markdown(f"**{tr('School')} {i + 1}**")
        other = pick_school(level, i)
        if other:
            try:
                other_year = st.selectbox(tr("Results year"), available(level, other), key=f"y{i}")
                picks.append((other, other_year))
            except Exception as error:
                st.warning(tr(f"Could not load results: {error}"))
    loaded = []
    for c_, y_ in picks:
        try:
            loaded.append((len(loaded) + 1, y_, load(level, c_, y_)))
        except Exception as error:
            st.warning(tr(f"Could not load results: {error}"))
    if len(loaded) < 2:
        st.info(tr("Choose at least one more school to compare."))
    else:
        rows, mix, subj, sexes = [], [], [], []
        for n_, y_, d_ in loaded:
            label = f"{n_}. {re.sub(r'^[A-Z]{1,2}\\d+\\s*-?\\s*', '', d_['school']).strip()[:24]} ({y_})"
            o_, t_ = stats.overview(d_), stats.subject_table(d_)
            ab = 100 * t_[["A", "B"]].sum().sum() / t_.n.sum() if len(t_) else 0
            rows.append({"School": label, "Year": y_, "Listed": o_["Listed"], "Graded": o_["Graded"],
                         "Girls": o_["Girls"], "Boys": o_["Boys"], "Pass rate %": o_["Pass rate %"],
                         "A and B grades %": round(ab, 1), "NECTA score": d_["score"]})
            mix.append(stats.results(d_).assign(School=label))
            subj.append(t_[["subject", "pass_pct"]].assign(School=label))
            for sx, nm in (("F", "Girls"), ("M", "Boys")):
                r_ = rate(d_["candidates"], sx, level)
                if r_ is not None:
                    sexes.append({"School": label, "Group": nm, "Pass rate %": r_})
        table = pd.DataFrame(rows).sort_values("Pass rate %", ascending=False)
        table.insert(0, "Rank", range(1, len(table) + 1))
        st.subheader(tr("Ranking by pass rate"))
        st.dataframe(trdf(table), hide_index=True)
        if table.Graded.min() < 30:
            st.caption(tr("A school with fewer than 30 graded candidates can rank high or low by chance."))
        st.caption(tr("NECTA score: for CSEE and ACSEE a lower GPA is better; for PSLE and SFNA a higher average is better."))
        show(px.bar(table, x="School", y="Pass rate %", color="School", text="Pass rate %", title="Pass rate by school (%)"))
        show(px.bar(pd.concat(mix), x="School", y="Percent", color="Result", color_discrete_map=brand.COLOURS,
                    title="Overall results by school (%)"))
        if sexes:
            show(px.bar(pd.DataFrame(sexes), x="School", y="Pass rate %", color="Group", barmode="group",
                        color_discrete_map=brand.COLOURS, title="Pass rate of girls and boys by school (%)"))
        allsub = pd.concat(subj)
        shared = allsub.groupby("subject").School.nunique()
        allsub = allsub[allsub.subject.isin(shared[shared >= 2].index)]
        if allsub.empty:
            st.info(tr("These schools have no subject in common."))
        else:
            show(px.bar(allsub, x="subject", y="pass_pct", color="School", barmode="group",
                        title="Subject pass rate by school (%)", labels={"pass_pct": "Pass rate %"}))
            grid = allsub.pivot(index="subject", columns="School", values="pass_pct")
            show(px.imshow(grid, text_auto=".0f", aspect="auto", color_continuous_scale=["#A50F15", "#F2C94C", "#1B7F3B"],
                           title="Heatmap: subject pass rate (%), green is higher"))
            best = allsub.loc[allsub.groupby("subject").pass_pct.idxmax()]
            st.markdown("**" + tr("Best school in each shared subject") + "**")
            st.dataframe(trdf(best[["subject", "School", "pass_pct"]]), hide_index=True)

if section == "Highlights":
    for col, key in zip(st.columns(5), ["Listed", "Graded", "Girls", "Boys", "Pass rate %"]):
        col.metric(tr(key), over[key])
    for text in stats.findings(d):
        st.markdown("- " + tr(text))
    l, r = st.columns(2)
    show(charts.donut(res.Result, res.Candidates, "Overall results"), l)
    show(charts.donut(grades, subs[grades].sum().values, "All subject grades"), r)
if section == "General":
    show(charts.style(px.bar(res, x="Result", y="Candidates", color="Result", text="Candidates",
                             color_discrete_map=brand.COLOURS, title="Candidates by overall result")))
    show(charts.style(px.funnel(res, x="Candidates", y="Result", title="Results from best to worst")))
    st.dataframe(trdf(res), hide_index=True)
    st.caption(tr(f"Pass means: {', '.join(LEVELS[level]['passing'])}. NECTA: {d['score']}"))
if section == "Subjects":
    show(charts.ranking(subs, "pass_pct", "Subject ranking by pass rate (%)"))
    show(charts.ranking(subs, "A_B_pct", "Share of A and B grades (%)", brand.GOLD))
    show(charts.stacked(subs, level))
    show(charts.heatmap(subs, level))
    for grade in ["A", "B", grades[-1]]:
        show(charts.ranking(subs, grade, f"Number of {grade} grades by subject", brand.COLOURS[grade]))
    chosen = st.selectbox(tr("Look at one subject"), subs.subject)
    row = subs[subs.subject == chosen].iloc[0]
    show(charts.donut(grades, [row[x] for x in grades], f"{chosen}: grades"))
    st.dataframe(trdf(subs), hide_index=True)
if section == "Gender":
    l, r = st.columns(2)
    show(charts.donut(["Girls", "Boys"], [over["Girls"], over["Boys"]], "Candidates by sex"), l)
    show(charts.by_sex_bars(pct, level), r)
    keys = LEVELS[level]["results"]
    for col, (sex, label) in zip(st.columns(2), [("F", "Girls"), ("M", "Boys")]):
        row = counts[counts.sex == sex]
        if not row.empty:
            show(charts.donut(keys, row[keys].iloc[0].values, f"{label}: overall results"), col)
    if gender.empty:
        st.info(tr("Subject comparison needs both girls and boys."))
    else:
        show(charts.versus(gender, "pass_pct", "Pass rate by subject: girls and boys"))
        show(charts.versus(gender, "AB_pct", "A and B share: girls and boys"))
        show(charts.gap(gender))
        st.dataframe(trdf(gender), hide_index=True)
        st.caption(tr("A small p_adjusted suggests a difference unlikely to be chance. It does not explain the cause."))
if section == "History":
    if len(years) < 2:
        st.info(tr("NECTA has only one year for this school here."))
    elif st.button(tr("Compare years")):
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
                st.caption(tr(f"{y} left out: {error}"))
        if history:
            history = pd.DataFrame(history)
            history["Change (points)"] = history["Pass rate %"].diff().round(1)
            st.dataframe(trdf(history), hide_index=True)
            show(charts.style(px.line(history, x="Year", y="Pass rate %", markers=True, title="Pass rate by year")))
            show(charts.style(px.bar(pd.concat(mix), x="Year", y="Percent", color="Result",
                                     color_discrete_map=brand.COLOURS, title="Result mix by year (%)")))
            show(charts.style(px.line(pd.concat(per_subject), x="Year", y="pass_pct", color="subject",
                                      markers=True, title="Subject pass rate by year (%)")))
if section == "Candidates":
    points = d["candidates"].dropna(subset=["points"])
    if points.empty:
        st.info(tr("This level has no points; see the General tab."))
    else:
        show(charts.style(px.histogram(points, x="points", title="Aggregate points (lower is better)")))
if section == "Reports":
    sheets = {"Summary": pd.DataFrame([over]), "Findings": pd.DataFrame({"Finding": stats.findings(d)}),
              "Results": res, "Subjects": subs, "Gender results": pct,
              "Candidates": d["candidates"][["sex", "result", "points"]].sample(frac=1)}
    if not gender.empty:
        sheets["Gender subjects"] = gender
    name = f"ShuleMetrics_{level}_{centre}_{year}"
    name += "_" + LANG.get()
    if st.button(tr("Prepare reports")):
        st.session_state.files = (name, report.excel(sheets),
                                  report.pdf("ShuleMetrics report", d, d["school"], year, LANG.get()))
    files = st.session_state.get("files")
    if files and files[0] == name:
        st.download_button(tr("Download Excel report"), files[1], name + ".xlsx")
        st.download_button(tr("Download PDF report"), files[2], name + ".pdf", "application/pdf")
footer()
