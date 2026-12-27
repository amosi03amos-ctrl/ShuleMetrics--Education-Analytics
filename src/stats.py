"""Validation and statistics for every level."""
import pandas as pd
from scipy.stats import fisher_exact
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep
from src.core import LEVELS

def graded(d):
    return d["subjects"][d["subjects"].grade.isin(LEVELS[d["level"]]["grades"])]

def validate(d):
    """(problems, notes) compared with NECTA's own summary."""
    cfg, c, problems, notes = LEVELS[d["level"]], d["candidates"], [], []
    for sex, official in d["official"].items():
        ours = [int(((c.sex == sex) & (c.result == x)).sum()) for x in cfg["results"]]
        if ours != official:
            problems.append(f"{sex} results: ours {ours}, NECTA {official}")
    if not d["official"]:
        notes.append("Overall summary not found, so it was not checked.")
    ours = sorted((len(g), int(g.grade.isin(cfg["gpass"]).sum())) for _, g in graded(d).groupby("subject"))
    if not d["official_sub"]:
        notes.append("Subject summary not found, so subjects were not checked.")
    elif ours != sorted(d["official_sub"]):
        problems.append(f"Subject (sat, pass): ours {ours}, NECTA {sorted(d['official_sub'])}")
    return problems, notes

def overview(d):
    cfg, c = LEVELS[d["level"]], d["candidates"]
    sat = c[c.result.isin(cfg["results"])]
    rate = 100 * sat.result.isin(cfg["passing"]).mean() if len(sat) else 0
    return {"Listed": len(c), "Graded": len(sat), "Absent or other": len(c) - len(sat),
            "Girls": int((c.sex == "F").sum()), "Boys": int((c.sex == "M").sum()),
            "Pass rate %": round(float(rate), 1)}

def results(d):
    keys, c = LEVELS[d["level"]]["results"], d["candidates"]
    n = c.result.value_counts().reindex(keys, fill_value=0)
    return pd.DataFrame({"Result": keys, "Candidates": n.values,
                         "Percent": (100 * n / max(n.sum(), 1)).round(1).values})

def by_sex(d):
    keys, c = LEVELS[d["level"]]["results"], d["candidates"]
    v = c[c.result.isin(keys)]
    t = pd.crosstab(v.sex, v.result).reindex(columns=keys, fill_value=0)
    t.columns.name = None
    return t.reset_index(), (100 * t.div(t.sum(axis=1), axis=0)).round(1).reset_index()

def subject_table(d):
    cfg, v = LEVELS[d["level"]], graded(d)
    t = pd.crosstab(v.subject, v.grade).reindex(columns=cfg["grades"], fill_value=0)
    n = t.sum(axis=1)
    out = t.assign(n=n, pass_pct=100 * t[cfg["gpass"]].sum(axis=1) / n,
                   A_B_pct=100 * (t["A"] + t["B"]) / n)
    out.columns.name = None
    return out.sort_values(["pass_pct", "A_B_pct"], ascending=False).round(1).reset_index()

def gender_subjects(d):
    cfg, out = LEVELS[d["level"]], []
    for name, g in graded(d).groupby("subject"):
        f, m = g[g.sex == "F"], g[g.sex == "M"]
        if f.empty or m.empty:
            continue
        a, b = int(f.grade.isin(cfg["gpass"]).sum()), int(m.grade.isin(cfg["gpass"]).sum())
        low, high = confint_proportions_2indep(a, len(f), b, len(m), method="newcomb")
        out.append({"subject": name, "girls_n": len(f), "boys_n": len(m),
                    "girls_pass_pct": 100 * a / len(f), "boys_pass_pct": 100 * b / len(m),
                    "diff_points": 100 * (a / len(f) - b / len(m)),
                    "girls_AB_pct": 100 * f.grade.isin(["A", "B"]).mean(),
                    "boys_AB_pct": 100 * m.grade.isin(["A", "B"]).mean(), "ci_low": 100 * low,
                    "ci_high": 100 * high, "p": fisher_exact([[a, len(f) - a], [b, len(m) - b]])[1]})
    t = pd.DataFrame(out)
    if not t.empty:
        t["p_adjusted"] = multipletests(t["p"], method="holm")[1]
    return t.round(3)

def findings(d):
    """Plain-language highlights."""
    cfg, t, res = LEVELS[d["level"]], subject_table(d), results(d)
    n = t[cfg["grades"]].sum()
    top = res.loc[res.Candidates.idxmax()]
    out = [f"Most common overall result: {top.Result} ({top.Candidates} candidates, {top.Percent}%).",
           f"Most common subject grade: {n.idxmax()} ({int(n.max())} grades, {100 * n.max() / n.sum():.1f}% of all)."]
    for grade in ["A", "B", cfg["grades"][-1]]:
        if t[grade].max() > 0:
            r = t.loc[t[grade].idxmax()]
            out.append(f"Most {grade} grades: {r.subject} ({int(r[grade])} of {int(r.n)}, {100 * r[grade] / r.n:.1f}%).")
    for label, r in [("Best subject", t.iloc[0]), ("Weakest subject", t.iloc[-1])]:
        out.append(f"{label}: {r.subject} (pass {r.pass_pct}%, A and B {r.A_B_pct}%).")
    g = gender_subjects(d)
    if g.empty:
        return out + ["Gender comparison is not possible: subjects were not taken by both girls and boys."]
    for who, col in [("girls", "girls"), ("boys", "boys")]:
        big = g[g[col + "_n"] >= 5]
        if not big.empty:
            r = big.sort_values([col + "_pass_pct", col + "_AB_pct"]).iloc[-1]
            out.append(f"Best subject for {who}: {r.subject} (pass {r[col + '_pass_pct']:.1f}%, "
                       f"A and B {r[col + '_AB_pct']:.1f}%).")
    gap = g.girls_AB_pct - g.boys_AB_pct
    for who, names in [("Girls", g[gap > 0].subject), ("Boys", g[gap < 0].subject)]:
        out.append(f"{who} have a higher share of A and B in: {', '.join(names) or 'no subject'}.")
    return out
