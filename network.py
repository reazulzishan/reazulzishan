"""Draws my public repositories as a neural network, for the README and for docs/index.html.

It clones every public repo, reads which libraries the code really imports, and weights each connection by
TF-IDF cosine similarity: two repos sharing a rare library (SHAP) are joined more strongly than two sharing a
common one (NumPy). Nothing in the clones is executed. New repos appear by themselves on the next run.

    python3 network.py                 clone everything, then draw (needs git; GH_TOKEN is optional)
    python3 network.py --repos DIR     use clones that are already in DIR
    python3 network.py test            self-check
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
USER = "reazulzishan"
LAYERS = ["Foundations", "Data and ML", "Deep learning", "Live products"]
# module or npm package -> name shown to people. Anything not listed is ignored.
TOOLS = {
    "numpy": "NumPy", "pandas": "pandas", "matplotlib": "Matplotlib", "seaborn": "Seaborn", "plotly": "Plotly", "scipy": "SciPy",
    "sklearn": "scikit-learn", "statsmodels": "statsmodels", "lightgbm": "LightGBM", "xgboost": "XGBoost", "shap": "SHAP",
    "imblearn": "imbalanced-learn", "pyarrow": "PyArrow", "joblib": "joblib", "torch": "PyTorch", "torchvision": "PyTorch",
    "tensorflow": "TensorFlow", "transformers": "Transformers", "sentence_transformers": "Transformers", "nltk": "NLTK",
    "gensim": "Gensim", "cv2": "OpenCV", "fastapi": "FastAPI", "sqlalchemy": "SQLAlchemy", "next": "Next.js", "react": "React",
    "expo": "Expo", "leaflet": "Leaflet"}
DEEP = {"PyTorch", "TensorFlow", "Transformers", "Gensim"}
CLASSIC = {"pandas", "scikit-learn", "LightGBM", "XGBoost"}
LANGS = {".c": "C", ".js": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".java": "Java", ".py": "Python", ".ipynb": "Python"}
# repo -> (short name, what it does). A repo that isn't here uses its own name and GitHub description.
ABOUT = {
    "Parking-Lot-Management-System-C": ("Parking Lot", "Finds the nearest free spot with Dijkstra, in C"),
    "read-with-shanto": ("Read with Shanto", "Bengali book review and digital library site"),
    "numpy-from-scratch": ("NumPy by hand", "Rebuilds NumPy broadcasting from the stride trick up"),
    "Titanic-ML-Project": ("Titanic", "First end-to-end ML pipeline, 75.8% to 81.0%"),
    "Auspify-Netflix-Data-Science": ("Netflix Data", "Six internship tasks on 8,790 titles"),
    "CommerceGuard": ("CommerceGuard", "Predicts late deliveries on about 100k real orders"),
    "DataPipeline": ("DataPipeline", "Raw CSV to a FastAPI service with drift checks, in 15 stages"),
    "ML-from-Zero": ("ML from Zero", "A 240-day ML course with code for every lesson"),
    "Handwritten-Digit-Recognition": ("Digit CNN", "99.36% on MNIST, with the learned filters drawn"),
    "IMDB-Sentiment-Analysis-LSTM": ("Review LSTM", "Bidirectional LSTM for film reviews"),
    "mastering-text-vectorization": ("Text Vectors", "One-hot to Word2Vec, with 3D embedding plots"),
    "MLModels": ("15 ML Models", "Fifteen models explained on real data"),
    "Lipi": ("Lipi", "5.6M-parameter Transformer, Banglish to Bangla script"),
    "ScamGuard": ("ScamGuard", "Why the best lab model failed on real scam SMS"),
    "TrainLeak": ("TrainLeak", "Finds data leakage in ML datasets and notebooks"),
    "paper-crawler": ("Paper Crawler", "Explains research papers in Bangla, in the browser"),
    "pahar-prohori": ("Pahar Prohori", "Landslide early warning, NASA Space Apps 2026"),
    "Gr.8-YSSE-Innovation_1.0": ("SentinelAI", "Tells a bank helpdesk if an SMS is a scam"),
}
LIVE = {
    "TrainLeak": "https://reazulzishan.github.io/TrainLeak/",
    "paper-crawler": "https://reazulzishan.github.io/paper-crawler/",
    "pahar-prohori": "https://pahar-prohori-204-136-10-51.sslip.io",
    "Gr.8-YSSE-Innovation_1.0": "https://sentinelai-bd.onrender.com",
}
# live, but its code is private, so the dot opens the site
PRIVATE = [{"repo": "nothighor", "name": "Nothighor", "about": "Workspace for Bangladeshi law chambers (private code, opens the site)",
            "url": "https://nothighor-web.vercel.app", "live": "https://nothighor-web.vercel.app", "layer": 3, "pushed": "",
            "tools": ["Java", "Next.js", "React", "TypeScript"]}]


# ---- read the repositories ----

def list_repos():
    head = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        head["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    # shortcut: first 100 repos only, add paging when there are more
    req = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner", headers=head)
    with urllib.request.urlopen(req, timeout=30) as r:
        return [x for x in json.load(r) if not (x["fork"] or x["private"] or x["archived"] or x["name"] == USER)]


def clone(name, into):
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/{USER}/{name}.git", str(into / name)],
                   check=True, timeout=180)


def tools_in(folder):
    found = set()
    for p in folder.rglob("*"):
        inside = p.relative_to(folder).parts
        if (not p.is_file() or p.is_symlink() or {"node_modules", "dist", "vendor"} & set(inside)
                or any(d.startswith(".") for d in inside) or p.name.endswith(".min.js")):
            continue
        if p.suffix in LANGS:
            found.add(LANGS[p.suffix])
        text = ""
        if p.suffix == ".py":
            text = p.read_text(errors="ignore")
        elif p.suffix == ".ipynb":
            cells = json.loads(p.read_text(errors="ignore")).get("cells", [])
            text = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
        elif p.name == "package.json":
            found |= {TOOLS[d] for d in json.loads(p.read_text()).get("dependencies", {}) if d in TOOLS}
        found |= {TOOLS[m] for m in re.findall(r"^\s*(?:from|import)\s+(\w+)", text, re.M) if m in TOOLS}
    return sorted(found)


def layer_of(repo, tools):
    tools = set(tools)
    return 3 if repo in LIVE else 2 if tools & DEEP else 1 if tools & CLASSIC else 0


# ---- turn them into a weighted, ordered network ----

def connect(nodes):
    """Edges between neighbouring layers, weighted 0 to 1 by TF-IDF cosine similarity of their tools."""
    count = {}
    for n in nodes:
        for t in n["tools"]:
            count[t] = count.get(t, 0) + 1
    idf = {t: math.log((1 + len(nodes)) / (1 + c)) for t, c in count.items()}
    norm = lambda n: math.sqrt(sum(idf[t] ** 2 for t in n["tools"])) or 1
    edges = []
    for i, a in enumerate(nodes):
        for j, b in enumerate(nodes):
            if b["layer"] == a["layer"] + 1:
                shared = sorted(set(a["tools"]) & set(b["tools"]), key=lambda t: -idf[t])
                edges.append({"from": i, "to": j, "shared": shared,
                              "weight": round(sum(idf[t] ** 2 for t in shared) / (norm(a) * norm(b)), 3)})
    return edges


def order(nodes, edges):
    """Barycentre sweeps: put each node near the nodes it is most strongly tied to, so fewer lines cross."""
    pos = {}
    for layer in range(len(LAYERS)):
        ids = [i for i, n in enumerate(nodes) if n["layer"] == layer]
        pos.update({i: (k + .5) / len(ids) for k, i in enumerate(ids)})
    for sweep in range(12):
        for layer in (range(1, len(LAYERS)) if sweep % 2 == 0 else range(len(LAYERS) - 2, -1, -1)):
            ids, pull = [i for i, n in enumerate(nodes) if n["layer"] == layer], {}
            for i in ids:
                near = [(e["weight"], pos[e["from"] if e["to"] == i else e["to"]]) for e in edges
                        if (e["to"] if sweep % 2 == 0 else e["from"]) == i]
                total = sum(w for w, _ in near)
                pull[i] = sum(w * p for w, p in near) / total if total else pos[i]
            pos.update({i: (k + .5) / len(ids) for k, i in enumerate(sorted(ids, key=lambda i: (pull[i], i)))})
    return pos


def place(nodes, pos):
    """Give every node its own tile in a rows x 4 grid, as close as possible to an even spread."""
    rows = max(sum(n["layer"] == k for n in nodes) for k in range(len(LAYERS)))
    for layer in range(len(LAYERS)):
        ids, free = sorted((i for i, n in enumerate(nodes) if n["layer"] == layer), key=pos.get), 0
        for k, i in enumerate(ids):
            want = pos[i] * rows * ROW
            fits = lambda r: min(max(want, r * ROW + 18), (r + 1) * ROW - 32)
            left = len(ids) - k - 1  # leave a row for everyone still to come
            r = min(range(free, rows - left), key=lambda r: abs(fits(r) - want))
            nodes[i].update(row=r, x=layer * COL + COL // 2, y=round(fits(r)))
            free = r + 1
    return rows


# ---- draw ----

COL, ROW, HEAD, FOOT = 210, 72, 42, 34
# Tiles are see-through, so there is no background to show a seam where two meet. Each theme needs its own colours.
THEMES = {"light": {"bg": "#ffffff", "ink": "#1f2328", "grey": "#59636e", "live": "#1f6feb", "line": "#57697d"},
          "dark": {"bg": "#0d1117", "ink": "#f0f6fc", "grey": "#9198a1", "live": "#5ba0ff", "line": "#8ba0b8"}}
FONT = 'text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}'
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def crop(x, y, w, h, body, title, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<style>{FONT}{css}{STILL}</style>{body}</svg>\n')


def scene(nodes, edges, c):
    """The whole drawing in one theme. Every tile is a window onto it."""
    top = max((e["weight"] for e in edges), default=0) or 1
    best = {}
    for k, e in enumerate(edges):  # the strongest link into and out of each node carries a signal
        for key in (("in", e["to"]), ("out", e["from"])):
            if e["weight"] and (key not in best or e["weight"] > edges[best[key]]["weight"]):
                best[key] = k
    lines, signals = "", ""
    for k, e in sorted(enumerate(edges), key=lambda p: p[1]["weight"]):
        a, b, w = nodes[e["from"]], nodes[e["to"]], e["weight"] / top
        d = f'M{a["x"]} {a["y"]}C{a["x"] + 90} {a["y"]} {b["x"] - 90} {b["y"]} {b["x"]} {b["y"]}'
        lines += f'<path d="{d}" stroke-opacity="{.13 + .5 * w:.2f}" stroke-width="{.8 + 1.6 * w:.1f}"/>'
        if k in best.values():
            signals += f'<path class="s" d="{d}" style="animation-delay:{-(k * .37) % 3:.2f}s"/>'
    dots = ""
    for i, n in enumerate(nodes):
        fill, r = (c["live"], 8) if n["live"] else (c["ink"], 6.5)
        dots += (f'<circle class="h" cx="{n["x"]}" cy="{n["y"]}" r="{r + 7}" fill="{fill}" style="animation-delay:{n["layer"] * .55 + i % 3 * .12:.2f}s"/>'
                 f'<circle cx="{n["x"]}" cy="{n["y"]}" r="{r}" fill="{fill}" stroke="{c["bg"]}" stroke-width="2.5"/>'
                 f'<text x="{n["x"]}" y="{n["y"] + 25}" font-size="16" font-weight="600" fill="{c["ink"]}" stroke="{c["bg"]}" stroke-width="5" '
                 f'stroke-linejoin="round" paint-order="stroke" text-anchor="middle">{escape(n["name"])}</text>')
    css = (f".s{{stroke:{c["live"]};stroke-width:2.2;stroke-linecap:round;stroke-dasharray:2 34;animation:s 3s linear infinite}}"
           "@keyframes s{to{stroke-dashoffset:-72}}.h{opacity:.1;animation:h 3.3s ease-in-out infinite}@keyframes h{0%,60%,100%{opacity:.1}20%{opacity:.38}}")
    return f'<g fill="none" stroke="{c["line"]}">{lines}{signals}</g>{dots}', css


def draw(nodes, edges, rows):
    out = ROOT / "assets" / "network"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.svg"):
        f.unlink()
    recent = sorted((n for n in nodes if n["pushed"]), key=lambda n: n["pushed"], reverse=True)[:3]
    day = lambda s: f'{datetime.fromisoformat(s[:10]).day} {datetime.fromisoformat(s[:10]):%b}'
    foot = "Last updated: " + escape(", ".join(f'{n["name"]} ({day(n["pushed"])})' for n in recent))
    scenes = {}
    for theme, c in THEMES.items():
        body, css = scene(nodes, edges, c)
        small = f'font-size="14" fill="{c["grey"]}" text-anchor="middle"'
        body += "".join(f'<text x="{k * COL + COL // 2}" y="-16" {small}>{t}</text>' for k, t in enumerate(LAYERS))
        scenes[theme] = body + f'<text x="{COL * len(LAYERS) // 2}" y="{rows * ROW + 18}" {small}>{foot}</text>', css
    html = []
    for r in range(rows):
        # the first and last rows also carry the layer names and the footer: a separate thin strip would be
        # shorter than a line of text on a phone, which opens a gap and shifts every link
        y0, y1 = r * ROW - HEAD * (r == 0), (r + 1) * ROW + FOOT * (r == rows - 1)
        for layer in range(len(LAYERS)):
            # an empty tile belongs to the nearest dot in its column, so there is no dead space
            n = min((n for n in nodes if n["layer"] == layer), key=lambda n: abs(n["y"] - (r + .5) * ROW) + (n["row"] != r) * 1e-3)
            mine, tip = n["row"] == r, f'{n["name"]}: {n["about"]}'
            for theme, (body, css) in scenes.items():
                (out / f"{r}-{layer}-{theme}.svg").write_text(crop(layer * COL, y0, COL, y1 - y0, body, tip if mine else "", css))
            html.append(f'<a href="{n["url"]}" title="{escape(tip)}"><picture><source media="(prefers-color-scheme: dark)" '
                        f'srcset="assets/network/{r}-{layer}-dark.svg"><img src="assets/network/{r}-{layer}-light.svg" '
                        f'width="{100 / len(LAYERS):g}%" align="top" alt="{escape(n["name"]) if mine else ""}"></picture></a>')
    return "<p>" + "".join(html) + "</p>"


def build(repos, folder):
    nodes = []
    for r in repos:
        name, about = ABOUT.get(r["name"], (r["name"][:18], r["description"] or "New project"))
        tools = tools_in(folder / r["name"])
        nodes.append({"repo": r["name"], "name": name, "about": about, "url": r["html_url"], "live": LIVE.get(r["name"], ""),
                      "layer": layer_of(r["name"], tools), "pushed": r["pushed_at"][:10], "tools": tools})
    nodes = sorted(nodes + [dict(p) for p in PRIVATE], key=lambda n: n["repo"].lower())
    edges = connect(nodes)
    return nodes, edges, place(nodes, order(nodes, edges))


def test():
    n = [{"tools": t, "layer": l} for t, l in ((["NumPy"], 0), ([], 0), (["NumPy", "SHAP"], 1), (["SHAP"], 1), (["SHAP"], 2), (["C"], 3))]
    e = connect(n)
    w = {(x["from"], x["to"]): x["weight"] for x in e}
    assert (0, 4) not in w and w[1, 2] == 0 and 0 < w[0, 2] < 1 and w[3, 4] == 1  # neighbours only, scaled 0 to 1
    rows = place(n, order(n, e))
    assert rows == 2 and all(r * ROW <= m["y"] < (r + 1) * ROW for m in n for r in [m["row"]])  # each dot sits inside its own tile
    assert len({(m["layer"], m["row"]) for m in n}) == len(n)
    assert layer_of("x", ["pandas"]) == 1 and layer_of("x", ["pandas", "PyTorch"]) == 2 and layer_of("TrainLeak", []) == 3
    print("ok")


def main(args):
    repos = list_repos()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(args[1]) if args[:1] == ["--repos"] else Path(tmp)
        if folder == Path(tmp):
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(lambda r: clone(r["name"], folder), repos))
        nodes, edges, rows = build(repos, folder)
    readme = (ROOT / "README.md").read_text()
    assert readme.count("<!-- network -->") == readme.count("<!-- /network -->") == 1, "README.md is missing its network markers"
    before, rest = readme.split("<!-- network -->")
    (ROOT / "README.md").write_text(before + "<!-- network -->\n" + draw(nodes, edges, rows) + "\n<!-- /network -->" + rest.split("<!-- /network -->")[1])
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "graph.json").write_text(json.dumps({"layers": LAYERS, "height": rows * ROW, "nodes": nodes, "edges": edges}, indent=1) + "\n")


if __name__ == "__main__":
    test() if sys.argv[1:] == ["test"] else main(sys.argv[1:])
