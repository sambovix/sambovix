"""Draws the activity card: one year of contributions as an isometric yard, one column per day.

    python design/metrics.py LOGIN            (every night, .github/workflows/update-stats.yml)
    python design/metrics.py LOGIN page.html  (same, from a saved copy)

Reads the public calendar. Stops without touching the current card when GitHub answers something unexpected.
"""
import re, sys, urllib.request
from datetime import date
from pathlib import Path

from style import THEMES, regular, strong
from svgkit import save, text

OUT = Path(__file__).resolve().parent.parent / "assets"
MONTHS = "January February March April May June July August September October November December".split()


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-card"}), timeout=30) as r:
        return r.read().decode("utf-8")


def calendar(html):
    """{date: contributions}. Each day is a cell, its count is in the tooltip that points to the cell."""
    cells = {}
    for td in re.findall(r"<td[^>]*data-date[^>]*>", html):
        cells[re.search(r'\bid="([^"]+)"', td)[1]] = date.fromisoformat(re.search(r'data-date="([\d-]+)"', td)[1])
    tips = {m[1]: m[2] for m in re.finditer(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([\d,]+|No) contribution', html)}
    if len(cells) < 350 or any(i not in tips for i in cells):
        sys.exit(f"Unexpected calendar ({len(cells)} days, {len(tips)} counts), keeping the current card.")
    days = {d: 0 if tips[i] == "No" else int(tips[i].replace(",", "")) for i, d in cells.items()}
    return dict(sorted(days.items())) if any(days.values()) else sys.exit("No contributions found, keeping the current card.")


def mix(a, b, k):
    """Colour a moved towards b by k, from 0 to 1."""
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02X}" for i in (1, 3, 5))


def yard(t, days, x, y, a, tall, size):
    """The year seen from above. x, y is the top corner of the first week, a is half a tile wide."""
    b, first, peak = a * .5, min(days), max(days.values())
    lead = (first.weekday() + 1) % 7
    at = lambda w, d: (x + (w - d) * a, y + (w + d) * b)
    cells = [(*divmod((day - first).days + lead, 7), n, day) for day, n in days.items()]
    o, g = [], .86  # g leaves a gap between tiles
    for w, d, n, day in sorted(cells, key=lambda c: (c[0] + c[1], c[0])):
        cx, cy = at(w, d); h = tall * n / peak; top = cy - h; p, q = a * g, b * g
        c = mix(t["tile"], t["accent"], .35 + .65 * (n / peak) ** .5) if n else t["tile"]
        o.append(f'<path fill="{c}" d="M{cx:.1f} {top - q:.1f}l{p:.1f} {q:.1f}l{-p:.1f} {q:.1f}l{-p:.1f} {-q:.1f}z"/>')
        if n:
            o.append(f'<path fill="{mix(c, "#000000", .22)}" d="M{cx - p:.1f} {top:.1f}l{p:.1f} {q:.1f}v{h:.1f}l{-p:.1f} {-q:.1f}z"/>'
                     f'<path fill="{mix(c, "#000000", .42)}" d="M{cx + p:.1f} {top:.1f}l{-p:.1f} {q:.1f}v{h:.1f}l{p:.1f} {-q:.1f}z"/>')
    seen = None
    for w, d, n, day in cells:
        if day.day == 1 and day.month != seen and day.month % 2 == 1 and w > 3:
            seen = day.month; cx, cy = at(w, 6)
            o.append(text(regular, MONTHS[day.month - 1][:3], size, cx - a * 1.6, cy + size * 1.0, t["soft"], anchor="end"))
    return "".join(o)


def facts(days):
    best = run = 0
    for n in days.values():
        run = run + 1 if n else 0; best = max(best, run)
    months = {}
    for d, n in days.items():
        months[d.year, d.month] = months.get((d.year, d.month), 0) + n
    top = max(months, key=months.get)
    return [(str(sum(1 for n in days.values() if n)), "active days"), (str(best), "days in a row, best run"),
            (str(max(days.values())), "on the busiest day"), (str(months[top]), f"in {MONTHS[top[1] - 1]}, the busiest month")]


def numbers(t, total, rows, x, y, size):
    o = [text(strong, f"{total:,} contributions", size * 2.1, x - 2, y, t["accent"]), text(regular, "In the last year", size, x, y + size * 1.5, t["soft"])]
    for i, (n, label) in enumerate(rows):
        yy = y + size * (3.6 + i * 1.65)
        o += [text(strong, n, size * 1.2, x + size * 2, yy, t["ink"], anchor="end"), text(regular, label, size, x + size * 2.5, yy, t["soft"])]
    return "".join(o)


def main(login, page=None):
    days = calendar(Path(page).read_text("utf-8") if page else get(f"https://github.com/users/{login}/contributions"))
    total, rows = sum(days.values()), facts(days)
    wide = lambda t: f'<rect width="1600" height="640" fill="{t["bg"]}"/>' + yard(t, days, 124, 150, 15.600, 135, 28) + numbers(t, total, rows, 1060, 170, 31)
    tall = lambda t: f'<rect width="780" height="890" fill="{t["bg"]}"/>' + numbers(t, total, rows, 16, 72, 33) + yard(t, days, 92, 480, 12.400, 110, 29)
    title = f"{total} contributions in the last year: " + "; ".join(f"{n} {label}" for n, label in rows)
    save(OUT, "metrics", 1600, 640, wide, THEMES, title)
    save(OUT, "metrics-phone", 780, 890, tall, THEMES, title)


if __name__ == "__main__":
    main(*sys.argv[1:])
