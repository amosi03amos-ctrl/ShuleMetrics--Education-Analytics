"""Find schools by name using NECTA's own results lists."""
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
from src.core import HOSTS

def read(url):
    """(schools {name: number}, areas {name: link}) listed on one NECTA page."""
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    schools, areas = {}, {}
    for a in BeautifulSoup(r.content, "lxml").find_all("a", href=True):
        href, text = a["href"].replace("\\", "/"), " ".join(a.get_text(" ").split())
        hit = re.search(r"(?:shl_)?(ps\d{7}|(?<![a-z])[sp]\d{4})\.html?$", href, re.I)
        if hit:
            code = hit.group(1).upper()
            schools[text if code in text.upper() else f"{text} - {code}"] = code
        elif len(text) > 1 and re.search(r"\.html?$", href, re.I) and not re.search(r"index", href, re.I):
            areas[text] = urljoin(url, href)
    return schools, areas

def start(level, year):
    """The first list page for a level and year."""
    name = level.lower()
    hosts = HOSTS[::-1] if level in ("PSLE", "SFNA") else HOSTS
    for host in hosts:
        for page in (f"{name}.htm", "index.htm"):
            url = f"{host}/results/{year}/{name}/{page}"
            try:
                if any(read(url)):
                    return url
            except requests.RequestException:
                pass
    raise ValueError(f"No school list found for {level} {year}")
