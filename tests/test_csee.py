"""Made-up pages, not real results."""
from src.core import parse
from src import stats

def t(rows):
    return "<table>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</table>"

def secondary():
    return ("<p>S9999 MOCK</p>" + t([["SEX","I","II","III","IV","0"],["F",1,0,0,0,0],["M",0,0,0,0,1]])
        + t([["CNO","SEX","AGGT","DIV","S"],["a","F","7","I","HISTORY - 'A'"],["b","M","35","0","HISTORY - 'F'"]])
        + t([["112","HISTORY",2,2,0,0,2,1,"3.0","C"]]))

def primary():
    return ("<p>MOCK SCHOOL - PS9999999</p>" + t([["JINSI","A","B","C","D","E"],["WASICHANA",0,1,0,0,0],["WAVULANA",0,0,0,0,1]])
        + t([["CAND. NO","PREM NO","SEX","SUBJECTS"],
             ["a","1","F","JIO &amp; SANAA - B  HIST.TZ - B  AVERAGE GRADE - B"],
             ["b","2","M","JIO &amp; SANAA - E, HIST.TZ - E, Average Grade - E"]])
        + t([["1","JIOGRAFIA",2,2,0,2,1,"20","C"],["2","HISTORIA",2,2,0,2,1,"20","C"]]))

def test_all_levels():
    for level, page in [("CSEE", secondary()), ("ACSEE", secondary()), ("PSLE", primary()), ("SFNA", primary())]:
        d = parse(level, page)
        assert stats.validate(d) == ([], []), level
        assert stats.overview(d)["Pass rate %"] == 50.0
        assert len(stats.gender_subjects(d)) >= 1
