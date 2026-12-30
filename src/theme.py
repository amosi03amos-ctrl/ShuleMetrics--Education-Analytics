"""Look of the website: colours, fonts, sidebar. Edit LIGHT and DARK to change colours."""
import streamlit.components.v1 as components
from src import brand

#        main,      second,    maroon,    grey,      gold,      text
LIGHT = ("#FAF9F7", "#FFFFFF", "#701F35", "#343438", "#B99A50", "#29272A")
DARK = ("#19191B", "#242427", "#A64A64", "#E5E2E3", "#D0B36C", "#F4F1F2")

def _vars(c):
    return "".join(f"--{n}:{v};" for n, v in zip(["main", "second", "maroon", "grey", "gold", "text"], c))

def _photo(mode):
    """Optional assets/background_light.jpg or background_dark.jpg, softly covered."""
    file = brand.ASSETS / f"background_{mode}.jpg"
    if not file.exists():
        return ""
    veil = "rgba(250,249,247,.90)" if mode == "light" else "rgba(25,25,27,.88)"
    return (f'.stApp {{background-image:linear-gradient({veil},{veil}), url("{brand.uri(file.read_bytes(), "jpeg")}");'
            "background-size:cover; background-attachment:fixed;}")

def css():
    return f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;700;800&display=swap');
:root {{{_vars(LIGHT)}}}
{_photo("light")}
@media (prefers-color-scheme: dark) {{ :root {{{_vars(DARK)}}} {_photo("dark")} }}
.stApp {{background-color:var(--main); color:var(--text);}}
header[data-testid="stHeader"] {{background:transparent;}}
.stApp, .stApp p, .stApp label, .stApp input, .stApp button, h1, h2, h3 {{font-family:'Plus Jakarta Sans',sans-serif !important;}}
h1, h2, h3 {{color:var(--maroon) !important; font-weight:800 !important;}}
.hero {{background:#fff; color:#29272A; color-scheme:only light; text-align:center; border-radius:18px;
  border-top:6px solid #701F35; box-shadow:0 8px 28px rgba(0,0,0,.12); padding:18px 20px; margin-bottom:22px;}}
.hero img {{max-width:min(440px,90%);}} .hero h3 {{color:#701F35 !important; font-size:1.65rem;}}
.hero div {{color:#343438; font-size:1.05rem; line-height:1.7;}}
.logobox {{display:inline-block; background:#fff; border-radius:12px; padding:8px;}}
div[data-testid="stWidgetLabel"] p {{font-size:1.08rem !important; font-weight:700 !important; color:var(--text);}}
section[data-testid="stSidebar"] {{background:var(--second); border-right:3px solid var(--gold);}}
section[data-testid="stSidebar"] div[role="radiogroup"] label {{width:100%; padding:10px 12px; border-radius:10px; margin:2px 0;}}
section[data-testid="stSidebar"] div[role="radiogroup"] label p {{font-size:1.1rem; font-weight:700;}}
section[data-testid="stSidebar"] label:has(input:checked) {{background:rgba(185,154,80,.22); border-left:5px solid var(--maroon);}}
.stApp p, .stApp li, .stApp label p, section[data-testid="stSidebar"] p {{color:var(--text);}}
.stApp [data-baseweb="select"] > div, .stApp .stTextInput input {{background:var(--second) !important; color:var(--text) !important;}}
.stButton button, .stDownloadButton button {{background:var(--maroon); color:#fff; border:0; border-radius:10px; padding:.6rem 1.6rem;}}
.stButton button p, .stDownloadButton button p {{font-weight:800; color:#fff;}}
div[data-testid="stMetric"] {{background:var(--second); border-left:5px solid var(--gold); border-radius:12px; padding:12px; box-shadow:0 3px 12px rgba(0,0,0,.08);}}
[data-testid="collapsedControl"] button, [data-testid="stSidebarCollapsedControl"] button {{background:#701F35; width:auto; padding:6px 12px; border-radius:10px;}}
[data-testid="collapsedControl"] svg, [data-testid="stSidebarCollapsedControl"] svg {{display:none;}}
[data-testid="collapsedControl"] button::after, [data-testid="stSidebarCollapsedControl"] button::after {{content:"☰ Menu"; color:#fff; font-weight:800;}}
</style>"""

def close_sidebar(count):
    """On phones, close the menu after a choice. count changes with every new choice."""
    components.html(f"""<script>/* {count} */
if ({count} > 0 && window.parent.innerWidth < 768) setTimeout(() => {{
  const bar = window.parent.document.querySelector('section[data-testid="stSidebar"]');
  const b = bar && (bar.querySelector('[data-testid="stSidebarCollapseButton"] button') || bar.querySelector('button'));
  if (b) b.click();
}}, 250);
</script>""", height=0)
