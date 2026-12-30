"""Logos, colours and background. Replace files in assets/ to change the look."""
import base64
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from PIL import Image

MAROON, GOLD, DARK = "#701F35", "#B99A50", "#343438"
CONTACT = "Email: zandagroupltd@gmail.com  |  Phone: +255 625 780 644"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
# green = best, red = worst
COLOURS = {"A": "#1B7F3B", "B": "#7CB342", "C": "#F2C94C", "D": "#F2994A", "E": "#D9452F",
           "S": "#E0663F", "F": "#A50F15", "I": "#1B7F3B", "II": "#7CB342", "III": "#F2C94C",
           "IV": "#F2994A", "0": "#A50F15", "ABS": "#9E9E9E", "Girls": MAROON, "Boys": GOLD}
colour = lambda key: COLOURS.get(key, "#9E9E9E")

def logo(name):
    """The logo with empty margins trimmed, as PNG bytes."""
    im = Image.open(ASSETS / name).convert("RGBA")
    box = im.getchannel("A").point(lambda a: 255 if a > 30 else 0).getbbox()
    buf = BytesIO()
    im.crop(box).save(buf, "PNG")
    return buf.getvalue()

def uri(data, kind="png"):
    return f"data:image/{kind};base64," + base64.b64encode(data).decode()

def background():
    photo = ASSETS / "background.jpg"
    if photo.exists():  # your own photo, faded so text stays readable
        return f'linear-gradient(rgba(255,255,255,.90),rgba(255,255,255,.90)), url("{uri(photo.read_bytes(), "jpeg")}")'
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180' fill='none' stroke='#C9A04E' "
           "stroke-width='1.5' opacity='.22'><path d='M20 35l25-11 25 11-25 11zM32 42v12q13 8 26 0V42'/>"
           "<path d='M110 30q14-8 25 0q11-8 25 0v30q-14-8-25 0q-11-8-25 0zM135 30v30'/>"
           "<path d='M30 150l6-18 34-34 12 12-34 34zM64 104l12 12'/>"
           "<path d='M110 155v-20h10v20M128 155v-34h10v34M146 155v-48h10v48M104 155h58'/></svg>")
    return f'url("data:image/svg+xml,{quote(svg)}")'

def css():
    return f"""<style>
.stApp {{background-image:{background()}; background-attachment:fixed;}}
.block-container {{background:rgba(255,255,255,.94); border-radius:16px; padding:2rem; margin-top:2.5rem;}}
.hero {{border-top:6px solid {MAROON}; border-bottom:3px solid {GOLD}; text-align:center; padding:14px 6px; margin-bottom:14px;}}
.hero img {{max-width:min(420px,85%);}} .hero h3 {{color:{MAROON}; margin:4px 0;}}
div[data-testid="stMetric"] {{background:#F7F1E3; border-left:5px solid {GOLD}; border-radius:10px; padding:10px;}}
.stButton button, .stDownloadButton button {{background:{MAROON}; color:white; border:0;}}
</style>"""
