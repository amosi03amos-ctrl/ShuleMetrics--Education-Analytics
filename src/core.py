"""Levels, download and parsing. Candidate numbers are never kept."""
import re, time
from datetime import date
from pathlib import Path
import pandas as pd
import requests
from bs4 import BeautifulSoup

DIV = ["I", "II", "III", "IV", "0"]
L = list("ABCDE")
# results = overall categories, passing = which of them pass; same for subject grades
LEVELS = {
    "CSEE": dict(years=[2025, 2024, 2023, 2022], results=DIV, passing=DIV[:4], grades=list("ABCDF"), gpass=list("ABCD")),
    "ACSEE": dict(years=[2026, 2025, 2024, 2023], results=DIV, passing=DIV[:4], grades=L + ["S", "F"], gpass=L + ["S"]),
    "PSLE": dict(years=[2025, 2024, 2023, 2022], results=L, passing=L[:3], grades=L, gpass=L[:3]),
    "SFNA": dict(years=[2026, 2025, 2024, 2023], results=L, passing=L[:4], grades=L, gpass=L[:4]),
}
HOSTS = ["https://onlinesys.necta.go.tz", "https://matokeo.necta.go.tz"]
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
primary = lambda level: level in ("PSLE", "SFNA")

def fetch(level, centre, year):
    c = centre.strip().lower()
    if not re.fullmatch(r"ps\d{7}" if primary(level) else r"[sp]\d{4}", c):
        raise ValueError("Use a number like PS1106018" if primary(level) else "Use a number like S0101")
    path = RAW / f"{level}_{year}_{c}.html"
    if path.exists():
        return path.read_bytes()
    page = f"shl_{c}" if level == "PSLE" else c
    hosts = HOSTS[::-1] if level == "SFNA" else HOSTS
    for host in hosts:
        time.sleep(1)
        r = requests.get(f"{host}/results/{year}/{level.lower()}/results/{page}.htm", timeout=30)
        if r.status_code != 404:
            break
    if r.status_code == 404:
        raise ValueError(f"No {level} {year} page found for {c.upper()}")
    r.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    return r.content

def parse(level, html):
    soup = BeautifulSoup(html, "lxml")
    tables = [[[x.get_text(" ", strip=True) for x in tr.find_all(["td", "th"])]
               for tr in t.find_all("tr")] for t in soup.find_all("table")]
    find = lambda word: next((t for t in tables if t and t[0] and t[0][0].upper() == word), None)
    p = primary(level)
    cand, summ = find("CAND. NO" if p else "CNO"), find("JINSI" if p else "SEX")
    if cand is None or summ is None:
        raise ValueError("Page layout not recognised")
    candidates, subjects = [], []
    rows = (r for r in cand[1:] if len(r) >= (4 if p else 5))
    for i, r in enumerate(rows):
        if p:
            sex, points, text = r[2], None, r[3]
            avg = re.search(r"AVERAGE GRADE\s*-\s*([A-Z]+)", text, re.I)
            result = avg.group(1).upper() if avg else "NO GRADE"
            if result == "REFERRED":
                result = "E"
            found = re.findall(r"([A-Za-z][A-Za-z .&/']*?)\s*-\s*([A-EX])\b", text)
            found = [f for f in found if "average" not in f[0].lower()]
        else:
            sex, points, result = r[1], r[2], r[3]
            found = re.findall(r"([A-Z][A-Za-z0-9/&. ]*?)\s*-\s*'([^']*)'", r[4])
        sex = sex.strip().upper()[:1]
        candidates.append({"id": i, "sex": sex, "points": points, "result": result})
        subjects += [{"id": i, "sex": sex, "subject": n.strip().upper(), "grade": g} for n, g in found]
    c = pd.DataFrame(candidates, columns=["id", "sex", "points", "result"])
    c["points"] = pd.to_numeric(c["points"], errors="coerce")
    s = pd.DataFrame(subjects, columns=["id", "sex", "subject", "grade"])

    sexes = {"F": "F", "M": "M", "WASICHANA": "F", "WAS": "F", "WAVULANA": "M", "WAV": "M"}
    official = {sexes[r[0].upper()]: [int(x) for x in r[1:6]]
                for r in summ[1:] if r and r[0].upper() in sexes}
    width, col = (9, 6) if p else (10, 7)  # subject summary: row length, PASS column
    subs = {r[1]: (int(r[3]), int(r[col])) for t in tables for r in t
            if len(r) == width and r[0].isdigit() and not r[1].isdigit()}
    text = list(soup.stripped_strings)
    school = next((x for x in text if re.match(r"[SP]\d{4}\s", x) or re.search(r"- PS\d{7}", x)), "School")
    if p:
        score = next((x for x in text if x.startswith("WASTANI WA SHULE")), "Not shown")
    else:
        score = next((text[i + 1] for i, x in enumerate(text[:-1]) if x == "EXAMINATION CENTRE GPA"), "Not shown")
    return dict(level=level, school=school, score=score, candidates=c, subjects=s,
                official=official, official_sub=list(subs.values()))

def years_available(level, centre):
    """Every year from this one back to 2022 that NECTA has for this school."""
    found, error = [], None
    for year in range(date.today().year, 2021, -1):
        try:
            fetch(level, centre, year)
            found.append(year)
        except Exception as e:
            error = e
    if not found:
        raise ValueError(str(error))
    return found
