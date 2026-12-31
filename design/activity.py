"""Draws the contributions card: one stack of crates per month, from the public GitHub calendar.

    python design/activity.py LOGIN            (run daily by .github/workflows/update-stats.yml)
    python design/activity.py LOGIN page.html  (same, from a saved copy of the calendar)

Stops without touching the current card when GitHub answers something unexpected.
"""
import re, sys, urllib.request
from datetime import date
from pathlib import Path

from build import THEMES, big, bold, med
from svgkit import save, text, width

OUT = Path(__file__).resolve().parent.parent / "profile"
W, H, ROWS = 990, 380, 8


def fetch(user):
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions", headers={"User-Agent": "profile-card"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(html):
    """{date: contributions}. Each day is a cell, its count is in the tooltip that points to the cell."""
    cells = {}
    for td in re.findall(r"<td[^>]*data-date[^>]*>", html):
        cells[re.search(r'\bid="([^"]+)"', td)[1]] = date.fromisoformat(re.search(r'data-date="([\d-]+)"', td)[1])
    tips = {m[1]: m[2] for m in re.finditer(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([\d,]+|No) contribution', html)}
    if len(cells) < 350 or any(i not in tips for i in cells):
        sys.exit(f"Unexpected calendar ({len(cells)} days, {len(tips)} counts), keeping the current card.")
    days = {d: 0 if tips[i] == "No" else int(tips[i].replace(",", "")) for i, d in cells.items()}
    if not any(days.values()):
        sys.exit("No contributions found, keeping the current card.")
    return dict(sorted(days.items()))


def longest(days):
    best = run = 0
    for n in days.values():
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def last_months(days):
    y, m = max(days).year, max(days).month
    keys = [((y * 12 + m - 1 - k) // 12, (y * 12 + m - 1 - k) % 12 + 1) for k in range(11, -1, -1)]
    return [(k, sum(n for d, n in days.items() if (d.year, d.month) == k)) for k in keys]


def card(days):
    months, total = last_months(days), sum(days.values())
    peak = max(n for _, n in months); unit = max(1, -(-peak // ROWS))
    active, streak = sum(1 for n in days.values() if n), longest(days)

    def draw(t):
        o = [f'<rect x="1.500" y="1.500" width="{W - 3}" height="{H - 3}" rx="10" fill="{t["bg"]}" stroke="{t["line"]}" stroke-width="2.500"/>']
        o += [text(bold, "Contributions", 36, 44, 72, t["ink"]), text(big, f"{total:,}", 118, 38, 194, t["blue"], track=-3), text(med, "in the last year", 28, 44, 238, t["mute"])]
        for i, (n, label) in enumerate(((active, "active days"), (streak, "days in a row, best run"))):
            y = 290 + i * 40
            o.append(text(bold, str(n), 28, 44, y, t["ink"]) + text(med, label, 28, 44 + width(bold, str(n), 28) + 10, y, t["mute"]))
        x0, step, base = 446, 42.500, 318
        o.append(f'<path d="M{x0 - 8} {base + 5}H{x0 + 12 * step}" stroke="{t["line"]}" stroke-width="6" stroke-linecap="round"/>')
        for i, ((y, m), n) in enumerate(months):
            x, top = x0 + i * step, base - 30 * -(-n // unit); c = "orange" if n == peak else "blue"
            for k in range(-(-n // unit)):
                yy = base - 30 * (k + 1)
                o.append(f'<g class="b" style="animation-delay:{i * .1 + k * .07:.2f}s,{4 + i * .16 + k * .04:.2f}s"><rect x="{x:g}" y="{yy}" width="35" height="28" rx="4" fill="{t[c]}"/><path d="M{x + 17.500:g} {yy}v8" stroke="{t["bg"]}" stroke-width="6" opacity=".4"/></g>')
            if n == peak: o.append(text(bold, str(n), 26, x + 17.500, top - 12, t["orange"], anchor="middle"))
            o.append(text(med, "JFMAMJJASOND"[m - 1], 24, x + 17.500, 354, t["mute"], anchor="middle"))
        return "".join(o)
    return draw, f"{total} contributions in the last year, {active} active days, longest streak {streak} days"


CSS = ("@keyframes drop{0%{transform:translateY(-60px);opacity:0}40%{opacity:1}100%{transform:none}}"
       "@keyframes wave{0%,9%,100%{transform:none}3%{transform:translateY(-7px)}}"
       ".b{animation:drop .45s cubic-bezier(.4,0,.6,1) both,wave 9s infinite}")

if __name__ == "__main__":
    html = Path(sys.argv[2]).read_text("utf-8") if len(sys.argv) > 2 else fetch(sys.argv[1])
    draw, title = card(parse(html))
    save(OUT, "activity", W, H, draw, THEMES, title, CSS)
