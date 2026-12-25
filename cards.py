"""Draws everything on the profile that is a picture: header, buttons and project cards, in one theme.

To add a project: put a cover in assets/covers (a 1200 px wide screenshot, or see-through art 1200x588), add a line to
CARDS and a link in README.md, then run python3 cards.py. Needs Google Chrome and Pillow (pip install pillow).
"""
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
THEMES = {
    "light": {"bg": "#ffffff", "edge": "#d1d9e0", "ink": "#101828", "grey": "#556070", "accent": "#1f6feb", "live": "#1a7f37"},
    "dark": {"bg": "#0f1729", "edge": "#26334d", "ink": "#f0f5fc", "grey": "#9aabc4", "accent": "#5ba0ff", "live": "#3fb950"}}
NAVY = "radial-gradient(120% 140% at 85% 0%,#16305f 0%,#0d1a36 48%,#0a1328 100%)"

# cover, name, badge, what it does, my role or the setting, tools
CARDS = [
    ("pahar-prohori", "Pahar Prohori", "Live", "Landslide early-warning prototype for the Chittagong Hill Tracts, built on ground sensors and NASA NISAR data.", "Team leader, NASA Space Apps 2026", "Python, FastAPI, Expo"),
    ("sentinelai", "SentinelAI", "Live", "Flags scam SMS and explains why. Caught 70 of 72 scams in a held-out test, with 3.8% false alarms.", "Team leader, YSSE", "Next.js, FastAPI, PostgreSQL"),
    ("nothighor", "Nothighor", "Live", "The case register for Bangladeshi law chambers: hearings, documents, fees and clients in one place.", "Sole developer", "Next.js, Spring Boot, Supabase"),
    ("trainleak", "TrainLeak", "Live", "Finds data leakage in ML datasets and notebooks, then shows the exact code to fix it.", "Sole developer", "Python, CLI, browser app"),
    ("paper-crawler", "Paper Crawler", "Live", "Reads any arXiv paper with you and explains it in simple Bangla, section by section.", "Sole developer", "JavaScript, WebLLM"),
    ("lipi", "Lipi", "5.6M parameters", "Transformer that turns Banglish into Bangla script. Character error rate 0.188, against 0.278 for Avro.", "Trained on a laptop", "PyTorch"),
    ("scamguard", "ScamGuard", "5 models", "The model that won in the lab lost on real scam messages. This shows why.", "NLP evaluation", "Transformers, scikit-learn"),
    ("datapipeline", "DataPipeline", "15 stages", "From a raw CSV to a price API with drift checks. Average miss cut from $140 to $73 a night.", "End-to-end data science", "LightGBM, FastAPI"),
    ("commerceguard", "CommerceGuard", "100k orders", "Predicts which online orders will arrive late, tested on a month the model had never seen.", "Risk modelling", "LightGBM, SHAP"),
    ("mlmodels", "15 ML Models", "15 models", "How each model works and when to use it, trained and compared on real data.", "Teaching project, CS Funda", "scikit-learn, PyTorch"),
]
ART = {"lipi", "scamguard", "datapipeline", "commerceguard", "mlmodels"}  # drawn covers, shown without a window frame
STATS = [("5", "live products"), ("2", "teams led"), ("NASA", "Space Apps 2026"), ("Finalist", "AI Innovation Hackathon")]
ICONS = {
    "Portfolio": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "LinkedIn": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M7.5 10.5v6M7.5 7.4v.1M11.5 16.5v-6M11.5 13c0-3.3 5-3.3 5 0v3.5"/>',
    "YouTube": '<rect x="2.5" y="5.5" width="19" height="13" rx="4"/><path d="M10.5 9.5v5l4-2.5z"/>'}


def network():
    """The real project graph, as a quiet backdrop for the header."""
    g = json.loads((ROOT / "docs" / "graph.json").read_text())
    n, top = g["nodes"], max(e["weight"] for e in g["edges"])
    lines = "".join(f'<path d="M{a["x"]} {a["y"]}C{a["x"] + 90} {a["y"]} {b["x"] - 90} {b["y"]} {b["x"]} {b["y"]}" stroke-opacity="{.12 + .6 * e["weight"] / top:.2f}"/>'
                    for e in g["edges"] for a, b in [(n[e["from"]], n[e["to"]])])
    dots = "".join(f'<circle cx="{d["x"]}" cy="{d["y"]}" r="{9 if d["live"] else 6}" fill="{"#5ba0ff" if d["live"] else "#c9dcf8"}"/>' for d in n)
    return f'<svg viewBox="60 0 740 {g["height"]}"><g fill="none" stroke="#5ba0ff" stroke-width="1.6">{lines}</g>{dots}</svg>'


def header(phone):
    stats = "".join(f"<div><b>{a}</b><small>{b}</small></div>" for a, b in STATS)
    return (f'<div class="header{" phone" if phone else ""}">{network()}<h1>Reazul Akter Zishan</h1>'
            f"<h3>AI and web products, from the model to the app</h3><section>{stats}</section></div>")


def button(name):
    return f'<div class="button{" main" if name == "Portfolio" else ""}"><svg viewBox="0 0 24 24">{ICONS[name]}</svg>{name}</div>'


def card(cover, name, badge, about, role, tools):
    src, dot = (ASSETS / "covers" / f"{cover}.webp").as_uri(), "<i></i>" if badge == "Live" else ""
    top = f'<img src="{src}">' if cover in ART else f'<div class="window"><u></u><u></u><u></u><img src="{src}"></div>'
    return (f'<div class="card"><div class="cover">{top}</div><div class="text"><h2>{escape(name)}<span>{dot}{escape(badge)}</span></h2>'
            f"<p>{escape(about)}</p><footer><b>{escape(role)}</b><em>{escape(tools)}</em></footer></div></div>")


def css(c):
    return f"""@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=block");
*{{box-sizing:border-box;margin:0}} body{{font-family:Inter,sans-serif;color:{c["ink"]}}}
.card{{width:600px;height:470px;border:1px solid {c["edge"]};border-radius:16px;overflow:hidden;background:{c["bg"]};display:flex;flex-direction:column}}
.cover{{height:294px;background:{NAVY};overflow:hidden}} .cover>img{{display:block;width:100%}}
.window{{margin:24px 24px 0;border:1px solid #ffffff2e;border-bottom:0;border-radius:11px 11px 0 0;overflow:hidden;background:#1b2740;box-shadow:0 18px 50px #0009;padding-top:22px;position:relative}}
.window img{{display:block;width:100%}} u{{position:absolute;top:8px;left:12px;width:7px;height:7px;border-radius:9px;background:#ffffff4d}} u+u{{left:25px}} u+u+u{{left:38px}}
.text{{flex:1;padding:16px 22px 17px;display:flex;flex-direction:column}}
h2{{font-size:24px;font-weight:700;letter-spacing:-.6px;display:flex;justify-content:space-between;align-items:center}}
span{{font-size:14px;font-weight:600;letter-spacing:0;color:{c["accent"]};border:1px solid {c["edge"]};border-radius:99px;padding:3px 12px;display:flex;align-items:center;gap:7px}}
span:has(i){{color:{c["live"]}}} i{{width:8px;height:8px;border-radius:9px;background:{c["live"]}}}
p{{font-size:16.5px;line-height:1.42;color:{c["grey"]};margin-top:6px}}
footer{{margin-top:auto;display:flex;justify-content:space-between;font-size:14.5px}} footer b{{font-weight:600}} em{{font-style:normal;color:{c["grey"]}}}
.header{{width:846px;height:272px;border-radius:16px;background:{NAVY};color:#fff;position:relative;overflow:hidden;padding:44px 40px}}
.header>svg{{position:absolute;right:-70px;top:-4px;width:430px;-webkit-mask:linear-gradient(90deg,#0000 12%,#000c 60%)}}
.header>*:not(svg){{position:relative}} h1{{font-size:42px;font-weight:800;letter-spacing:-1.6px}} h3{{font-size:18px;font-weight:500;color:#b9cbe8;margin-top:8px}}
section{{position:absolute!important;left:40px;right:40px;bottom:32px;display:flex;gap:38px}} section b{{display:block;font-size:22px;font-weight:700;letter-spacing:-.5px}} small{{font-size:13.5px;color:#a5b9d8}}
.phone{{width:400px;height:330px;padding:30px 26px}} .phone h1{{font-size:33px;letter-spacing:-1.2px}} .phone h3{{font-size:16px;max-width:300px;line-height:1.4}}
.phone>svg{{width:420px;right:-150px;top:10px;opacity:.55}} .phone section{{left:26px;right:26px;bottom:26px;display:grid;grid-template-columns:1fr 1.3fr;gap:16px 20px}}
.button{{width:98px;height:36px;border-radius:8px;border:1px solid {c["edge"]};background:{c["bg"]};display:flex;align-items:center;justify-content:center;gap:6px;font-size:13px;font-weight:600}}
.main{{background:#1f6feb;border-color:#1f6feb;color:#fff}} .button svg{{width:16px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}}"""


def shoot(theme):
    """One screenshot holds every piece of a theme, stacked, then it is cut up."""
    pieces = [("header", 846, 272, header(False)), ("header-phone", 400, 330, header(True))] if theme == "dark" else []
    pieces = [(f"assets/{n}", w, h, x) for n, w, h, x in pieces]
    pieces += [(f"assets/buttons/{b.lower()}-{theme}", 98, 36, button(b)) for b in ICONS]
    pieces += [(f"assets/cards/{x[0]}-{theme}", 600, 470, card(*x)) for x in CARDS]
    total = sum(p[2] for p in pieces)
    with tempfile.TemporaryDirectory() as tmp:
        html, shot = Path(tmp, "p.html"), Path(tmp, "p.png")
        html.write_text(f'<!doctype html><meta charset="utf-8"><style>{css(THEMES[theme])}</style>{"".join(p[3] for p in pieces)}')
        subprocess.run([CHROME, "--headless", "--hide-scrollbars", "--force-device-scale-factor=2", "--default-background-color=00000000",
                        "--virtual-time-budget=8000", f"--user-data-dir={tmp}/chrome", f"--window-size=846,{total}", f"--screenshot={shot}", html.as_uri()],
                       check=True, capture_output=True, timeout=60)
        sheet, y = Image.open(shot).convert("RGBA"), 0
        assert sheet.size == (1692, total * 2), sheet.size
        for name, w, h, _ in pieces:
            out = ROOT / f"{name}.webp"
            out.parent.mkdir(exist_ok=True)
            sheet.crop((0, y * 2, w * 2, (y + h) * 2)).save(out, quality=88, method=4)
            y += h


if __name__ == "__main__":
    with ThreadPoolExecutor() as pool:
        list(pool.map(shoot, THEMES))
