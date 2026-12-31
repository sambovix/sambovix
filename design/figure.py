"""Draws the fixed figures of the profile README: the Algiers sample of waypoint-vrp, the Algeria example of routezone
and the tools. The activity card is in metrics.py.

    pip install fonttools==4.66.1 uharfbuzz==0.57.0
    python design/figure.py

Coordinates come from the sample data of each project. The two Algiers maps share one scale. Distances are straight lines x 1.30,
the default road factor of the solver, and are computed here rather than typed in.
"""
import csv, json, math
from pathlib import Path
from style import THEMES, regular, strong
from svgkit import save, text, width

HERE = Path(__file__).resolve().parent
STOPS = {r["id"]: (float(r["latitude"]), float(r["longitude"])) for r in csv.DictReader((HERE / "data/algiers_stops.csv").open())}
DEPOT, FACTOR = "depot_dz", 1.30
LISTED = [DEPOT, *[k for k in STOPS if k != DEPOT], DEPOT]
SOLVED = [[DEPOT, *r.split(), DEPOT] for r in ("D11 D13 D18 D15 D12 D19 D05 D16", "D14 D09 D08 D04 D10 D03 D02", "D07 D17 D01 D06")]

LAT0, LON0 = max(a for a, _ in STOPS.values()), min(b for _, b in STOPS.values())
KM_LAT, KM_LON = 111.195, 111.195 * math.cos(math.radians(36.73))


def km(route):
    def leg(a, b):
        (p, x), (q, y) = STOPS[a], STOPS[b]
        p, q, d = math.radians(p), math.radians(q), math.radians(y - x)
        return 12742 * math.asin(math.sqrt(math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(d / 2) ** 2))
    return sum(leg(a, b) for a, b in zip(route, route[1:])) * FACTOR


def panel(t, x, y, k, routes, title, note, color, weight, size):
    """One map with its distance above. x, y is the top left corner, k is units per km."""
    at = lambda s: (x + (STOPS[s][1] - LON0) * KM_LON * k, y + (LAT0 - STOPS[s][0]) * KM_LAT * k)
    o = [text(strong, title, size * 2.1, x - 4, y - size * 2.5, color), text(regular, note, size, x, y - size * 1.05, t["soft"])]
    for r in routes:
        o.append(f'<path d="M{"L".join(f"{a:.1f} {b:.1f}" for a, b in map(at, r))}" fill="none" stroke="{color}" stroke-width="{weight}" stroke-linejoin="round"/>')
    for s in STOPS:
        a, b = at(s)
        o.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{size * .23:.1f}" fill="{t["bg"]}" stroke="{t["ink"]}" stroke-width="{size * .1:.1f}"/>' if s != DEPOT else "")
    a, b = at(DEPOT); h = size * .36
    return "".join(o) + f'<rect x="{a - h:.1f}" y="{b - h:.1f}" width="{2 * h:.1f}" height="{2 * h:.1f}" fill="{t["ink"]}"/>'


def key(t, x, y, k, size):
    """Scale bar and the two symbols, on one line."""
    m, h = y - size * .33, size * .36
    o = f'<path d="M{x} {m - 7}V{m + 7}M{x} {m}H{x + 2 * k}M{x + 2 * k} {m - 7}V{m + 7}" stroke="{t["ink"]}" stroke-width="2.500" fill="none"/>'
    x += 2 * k + size * .6; o += text(regular, "2 km", size, x, y, t["soft"]); x += width(regular, "2 km", size) + size * 1.8
    o += f'<rect x="{x}" y="{m - h}" width="{2 * h}" height="{2 * h}" fill="{t["ink"]}"/>'; x += 2 * h + size * .5
    o += text(regular, "Depot", size, x, y, t["soft"]); x += width(regular, "Depot", size) + size * 1.8
    o += f'<circle cx="{x}" cy="{m}" r="{size * .23:.1f}" fill="{t["bg"]}" stroke="{t["ink"]}" stroke-width="{size * .1:.1f}"/>'
    return o + text(regular, "Delivery", size, x + size * .75, y, t["soft"])


before, after = km(LISTED), sum(map(km, SOLVED))
assert (round(before, 1), round(after, 1)) == (125.5, 74.9), (before, after)
A = (f"{before:.1f} km", "One vehicle, in the order of the list")
B = (f"{after:.1f} km", "Three vehicles, in the order the solver found")


def wide(t):
    k = 48.5
    return (f'<rect width="1600" height="730" fill="{t["bg"]}"/>' + panel(t, 14, 150, k, [LISTED], *A, t["line"], 3, 27)
            + panel(t, 860, 150, k, SOLVED, *B, t["accent"], 5, 27) + key(t, 14, 672, k, 25))


def tall(t):
    k = 51
    return (f'<rect width="780" height="1490" fill="{t["bg"]}"/>' + panel(t, 18, 172, k, [LISTED], *A, t["line"], 4, 35)
            + panel(t, 18, 870, k, SOLVED, *B, t["accent"], 6, 35) + key(t, 18, 1432, k, 33))


TITLE = f"The same 19 deliveries in Algiers: {before:.1f} km before, {after:.1f} km after"
save(HERE.parent / "assets", "algiers", 1600, 730, wide, THEMES, TITLE)
save(HERE.parent / "assets", "algiers-phone", 780, 1490, tall, THEMES, TITLE)


# routezone: SERVED and SUPPLIED are the optimal plan its solver returns for the three algeria_*.csv files.
rows = lambda n: list(csv.DictReader((HERE / f"data/algeria_{n}.csv").open()))
spot = lambda r: (float(r["latitude"]), float(r["longitude"]))
MARKETS = {r["region_name"]: spot(r) for r in rows("markets")}
SITES = {r["facility_name"].removeprefix("DC "): spot(r) for r in rows("warehouses")}
BEJAIA = next(spot(r) for r in rows("ports") if "Bejaia" in r["supplier_name"])
SERVED = {"Alger": ["Oran", "Setif"], "Constantine": ["Annaba", "Batna"]}
SUPPLIED = "Constantine"


def network(t, w, h, x, y, k, size, stacked):
    """The Algeria map: every possible link in grey, the chosen plan in green. k is units per km."""
    at = lambda c: (x + (c[1] + .633) * 111.195 * math.cos(math.radians(36.2)) * k, y + (36.9 - c[0]) * KM_LAT * k)
    seg = lambda a, b, extra: '<path d="M{:.1f} {:.1f}L{:.1f} {:.1f}" fill="none" {}/>'.format(*at(a), *at(b), extra)
    o = [f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>',
         text(strong, "2 of 4 warehouses", size * 2.1, 14, size * 2, t["accent"]),
         text(regular, "The cheapest plan that still serves all six cities", size, 16, size * 3.5, t["soft"])]
    o += [seg(a, b, f'stroke="{t["line"]}" stroke-width="1.500" opacity=".45"') for a in SITES.values() for b in MARKETS.values() if a != b]
    o += [seg(SITES[a], MARKETS[b], f'stroke="{t["accent"]}" stroke-width="{size * .19:.1f}"') for a in SERVED for b in SERVED[a]]
    o.append(seg(BEJAIA, SITES[SUPPLIED], f'stroke="{t["ink"]}" stroke-width="{size * .12:.1f}" stroke-dasharray="{size * .3:.1f} {size * .25:.1f}"'))

    def mark(kind, a, b):
        q = size * .42
        if kind == "port":
            return f'<path d="M{a:.1f} {b - q * 1.2:.1f}l{q * 1.2:.1f} {q * 1.2:.1f}l{-q * 1.2:.1f} {q * 1.2:.1f}l{-q * 1.2:.1f} {-q * 1.2:.1f}z" fill="{t["ink"]}"/>'
        if kind == "city":
            return f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{size * .3:.1f}" fill="{t["bg"]}" stroke="{t["ink"]}" stroke-width="{size * .11:.1f}"/>'
        fill, edge = (t["accent"], t["accent"]) if kind == "open" else (t["bg"], t["ink"])
        return f'<rect x="{a - q:.1f}" y="{b - q:.1f}" width="{2 * q:.1f}" height="{2 * q:.1f}" fill="{fill}" stroke="{edge}" stroke-width="{size * .11:.1f}"/>'

    for name, c in {**MARKETS, "Bejaia": BEJAIA}.items():
        kind = "port" if name == "Bejaia" else "city" if name not in SITES else "open" if name in SERVED else "closed"
        a, b = at(c); font = strong if kind == "open" else regular; label = {"Alger": "Algiers"}.get(name, name); lw = width(font, label, size)
        below = name in ("Oran", "Setif", "Batna")
        dx = {"Oran": -size * .42, "Constantine": size * .8, "Annaba": size * .5 - lw}.get(name, -lw / 2)
        dy = size * .35 + size * .2 if name == "Constantine" else size * 1.4 if below else -size * .8
        o += [mark(kind, a, b), text(font, label, size, a + dx, b + dy, t["ink"])]

    kx, ky = 14 + size * .5, h - 40 - size * (2 if stacked else .3)
    for i, (kind, label) in enumerate((("open", "Open warehouse"), ("closed", "Left closed"), ("city", "City served"), ("port", "Supply port"))):
        if stacked and i == 2:
            kx, ky = 14 + size * .5, h - 40 - size * .5
        o += [mark(kind, kx, ky - size * .33), text(regular, label, size, kx + size * .85, ky, t["soft"])]
        kx += size * 11 if stacked else width(regular, label, size) + size * 2.8
    return "".join(o)


PLAN = "Algeria example: the cheapest plan opens 2 of the 4 candidate warehouses, Algiers and Constantine"
save(HERE.parent / "assets", "algeria", 1600, 610, lambda t: network(t, 1600, 610, 40, 190, 1.93, 28, False), THEMES, PLAN)
save(HERE.parent / "assets", "algeria-phone", 780, 560, lambda t: network(t, 780, 560, 34, 215, .80, 32, True), THEMES, PLAN)


# Tools: one colour for every logo, so that no brand shouts louder than the work above. Logos: Simple Icons (CC0),
# except Antigravity, traced from its official mark.
ICONS = json.loads((HERE / "data/icons.json").read_text("utf-8"))
TOOLS = [("Optimization and data", [("python", "Python"), ("google", "Google OR-Tools"), ("powerbi", "Power BI"), ("streamlit", "Streamlit")]),
         ("ERP, automation and AI", [("odoo", "Odoo"), ("n8n", "n8n"), ("claude", "Claude"), ("googlegemini", "Gemini"), ("antigravity", "Antigravity")]),
         ("Databases", [("microsoftsqlserver", "SQL Server"), ("postgresql", "PostgreSQL"), ("supabase", "Supabase")]),
         ("Web and cloud", [("typescript", "TypeScript"), ("fastapi", "FastAPI"), ("nestjs", "NestJS"), ("nextdotjs", "Next.js"), ("react", "React"), ("vuedotjs", "Vue"),
                            ("astro", "Astro"), ("docker", "Docker"), ("githubactions", "GitHub Actions"), ("amazonwebservices", "AWS"), ("cloudflare", "Cloudflare")])]


def tools(t, w, size, columns, left, step, row, head):
    """Groups of logos. left is where logos start, head is the room a group name takes above them (0: beside)."""
    o, y = [], size * .4
    for i, (group, items) in enumerate(TOOLS):
        if i:
            o.append(f'<path d="M14 {y:.1f}H{w - 14}" stroke="{t["line"]}" stroke-width="1.500" opacity=".5"/>'); y += row * .3
        o.append(text(strong, group, size, 14, y + (head or row) * .5 + size * .35, t["ink"])); y += head
        for j, (icon, name) in enumerate(items):
            x, cy = left + j % columns * step, y + (j // columns + .5) * row; k = size * 1.45 / 24
            o += [f'<path transform="translate({x:.1f} {cy - 12 * k:.1f}) scale({k:.3f})" fill="{t["ink"]}" d="{ICONS[icon]}"/>',
                  text(regular, name, size, x + size * 1.95, cy + size * .35, t["ink"])]
        y += -(-len(items) // columns) * row + row * .3
    return "".join(o), round(y)


NAMES = "Tools. " + ". ".join(f"{g}: {', '.join(n for _, n in items)}" for g, items in TOOLS)
for name, spec in (("tools", (1600, 29, 4, 420, 295, 84, 0)), ("tools-phone", (780, 34, 2, 14, 390, 92, 76))):
    h = tools(THEMES["light"], *spec)[1]
    save(HERE.parent / "assets", name, spec[0], h, lambda t: f'<rect width="{spec[0]}" height="{h}" fill="{t["bg"]}"/>' + tools(t, *spec)[0], THEMES, NAMES)
