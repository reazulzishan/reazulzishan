"""Draws the header and the two result charts in assets/. Add a product to PRODUCTS, then run: python3 build.py"""
import base64
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
BG, PANEL, WHITE, GREY, AMBER = "#0c0f12", "#151a1f", "#f5f6f7", "#9aa5b1", "#ffb545"

# shown one after another in the header: (screenshot, name, one line)
PRODUCTS = [
    ("pahar-prohori", "Pahar Prohori", "Landslide early warning"),
    ("nothighor", "Nothighor", "Workspace for law chambers"),
    ("sentinelai", "SentinelAI", "Scam SMS checks for banks"),
    ("trainleak", "TrainLeak", "Data leakage detector for ML"),
    ("paper-crawler", "Paper Crawler", "Research papers in Bangla"),
]
CSS = ('text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}'
       "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")


def svg(w, h, title, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f"<style>{css}{CSS}</style>{body}</svg>\n")


def hero():
    n, each = len(PRODUCTS), 4
    step = 100 / n
    b = (f'<rect width="840" height="530" rx="18" fill="{BG}"/>'
         f'<text x="40" y="76" font-size="42" font-weight="700" letter-spacing="-1" fill="{WHITE}">Reazul Akter Zishan</text>'
         f'<text x="40" y="114" font-size="21" fill="{WHITE}">I build AI products end to end: the model, the API and the app.</text>'
         f'<text x="40" y="143" font-size="16" fill="{GREY}">Team leader, NASA Space Apps 2026. CSE, Daffodil International University, Dhaka.</text>'
         f'<rect x="293" y="175" width="512" height="320" rx="11" fill="{PANEL}"/>')
    for i, (shot, name, line) in enumerate(PRODUCTS):
        y, data = 175 + i * 64, base64.b64encode((ROOT / f"assets/shots/{shot}.webp").read_bytes()).decode()
        d = f'style="animation-delay:{i * each}s"'
        b += (f'<g class="on{" first" if not i else ""}" {d}><rect x="40" y="{y}" width="238" height="60" rx="10" fill="{PANEL}"/>'
              f'<rect x="40" y="{y + 14}" width="3" height="32" fill="{AMBER}"/>'
              f'<image x="293" y="175" width="512" height="320" href="data:image/webp;base64,{data}"/></g>'
              f'<text x="58" y="{y + 26}" font-size="17" font-weight="600" fill="{WHITE}">{name}</text>'
              f'<text x="58" y="{y + 47}" font-size="14" fill="{GREY}">{line}</text>')
    css = (f".on{{opacity:0;animation:on {n * each}s infinite}}.first{{opacity:1}}"
           f"@keyframes on{{0%,{step:.0f}%{{opacity:1}}{step + 2:.0f}%,98%{{opacity:0}}100%{{opacity:1}}}}")
    return svg(840, 530, "Reazul Akter Zishan. I build AI products end to end: the model, the API and the app.", b, css)


def card(title, line, art, css=""):
    return svg(412, 290, f"{title}. {line}",
               f'<rect width="412" height="290" rx="14" fill="{BG}"/>{art}'
               f'<text x="24" y="238" font-size="21" font-weight="700" fill="{WHITE}">{title}</text>'
               f'<text x="24" y="265" font-size="16" fill="{GREY}">{line}</text>', css)


def lipi():
    art = f'<text x="24" y="42" font-size="16" fill="{GREY}">Character error rate, lower is better</text>'
    for y, name, v, c in ((62, "Avro phonetic (rules)", .278, "#5b6773"), (130, "Lipi (my model)", .188, AMBER)):
        w = v * 1040
        art += (f'<text x="24" y="{y + 15}" font-size="16" fill="{WHITE}">{name}</text><rect x="24" y="{y + 24}" width="{w:.0f}" '
                f'height="24" rx="4" fill="{c}"/><text x="{w + 34:.0f}" y="{y + 42}" font-size="18" font-weight="700" fill="{WHITE}">{v}</text>')
    return card("Lipi: 32% fewer errors", "Tested on 6,523 unseen sentences", art)


def scamguard():
    y = lambda v: 62 + (1 - v) / .2 * 130
    art = (f'<text x="24" y="38" font-size="16" fill="{GREY}">Lab test</text><text x="388" y="38" font-size="16" fill="{GREY}" '
           'text-anchor="end">Real messages</text>')
    for name, a, b, c in (("XLM-RoBERTa", .999, .854, "#6d7a88"), ("Qwen2.5-3B", .881, .957, AMBER)):
        art += (f'<path d="M78 {y(a):.0f}L270 {y(b):.0f}" stroke="{c}" stroke-width="4"/><circle cx="78" cy="{y(a):.0f}" r="6" fill="{c}"/>'
                f'<circle cx="270" cy="{y(b):.0f}" r="6" fill="{c}"/><text x="66" y="{y(a) + 5:.0f}" font-size="15" fill="{WHITE}" text-anchor="end">{a}</text>'
                f'<text x="284" y="{y(b) + 1:.0f}" font-size="16" font-weight="700" fill="{WHITE}">{b}</text>'
                f'<text x="284" y="{y(b) + 19:.0f}" font-size="14" fill="{GREY}">{name}</text>')
    return card("ScamGuard: the lab winner lost", "PR-AUC on scam SMS, five models tested", art)


if __name__ == "__main__":
    for draw in (hero, lipi, scamguard):
        (ROOT / "assets" / f"{draw.__name__}.svg").write_text(draw())
