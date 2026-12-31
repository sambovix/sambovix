"""Draws every image of the profile README into ../assets (dark and light).

    pip install fonttools==4.66.1 uharfbuzz==0.57.0
    python design/build.py

Routes and distances come from waypoint-vrp (Algiers benchmark, CVRP, 3 vehicles) and
the network from routezone (Algeria demo dataset). Tool icons: Simple Icons (CC0).
"""
import csv, json
from pathlib import Path
from svgkit import Font, text, width, save

D = Path(__file__).resolve().parent
OUT = D.parent / "assets"
ICONS = json.loads((D / "data/icons.json").read_text())
big = Font("Archivo", wght=800, wdth=112)
bold = Font("Archivo", wght=700, wdth=100)
med = Font("Archivo", wght=500, wdth=100)

THEMES = {
    "dark": dict(bg="#0D1117", ink="#F0F6FC", mute="#9DA9B8", line="#3A4656", blue="#5B9DFF", orange="#FF9E3D", green="#35C98E", hub="#121C2B", on="#0D1117"),
    "light": dict(bg="#FFFFFF", ink="#183456", mute="#56657A", line="#C3CDD9", blue="#1D62A0", orange="#D9650B", green="#0B8A5F", hub="#F3F7FB", on="#FFFFFF"),
}
# The project posters keep the same navy ground in both themes.
POSTER = {k: dict(bg=b, ink="#FFFFFF", mute="#B4C4D8", line="#4A6688", blue="#6FB1FF", orange="#FFA24A", green="#4BDBA0") for k, b in (("dark", "#13294A"), ("light", "#183456"))}

P = lambda pts: "M" + "L".join(f"{x:g} {y:g}" for x, y in pts)
CSS = ("@keyframes draw{from{stroke-dasharray:0 1.01}to{stroke-dasharray:1.01 0}}"
       "@keyframes pop{from{transform:scale(0)}to{transform:scale(1)}}"
       "@keyframes fade{from{opacity:.75}to{opacity:0}}@keyframes in{from{opacity:0}to{opacity:1}}"
       "@keyframes go{0%{offset-distance:0%;opacity:0}6%{opacity:1}94%{opacity:1}100%{offset-distance:100%;opacity:0}}"
       "@keyframes drop{0%{transform:translateY(-70px);opacity:0}30%{opacity:1}75%{transform:none}87%{transform:translateY(-5px)}100%{transform:none}}"
       "@keyframes crane{0%{transform:translateX(-540px)}20%,38%{transform:none}50%,54%{transform:translateX(-540px)}67%,88%{transform:none}100%{transform:translateX(-540px)}}"
       "@keyframes wave{0%,7%,100%{transform:none}2.5%{transform:translateY(-11px)}}@keyframes hop{0%,9%,100%{transform:none}3%{transform:scale(1.16)}}"
       "@keyframes bump{0%,24%,100%{transform:none}9%{transform:scale(1.04)}}@keyframes ping{0%{transform:scale(1);opacity:.8}13%,100%{transform:scale(1.9);opacity:0}}"
       "@keyframes grow{from{transform:scaleX(1.673)}to{transform:none}}@keyframes ship{0%{transform:translateX(-380px)}14%,76%{transform:none}96%,100%{transform:translateX(-380px)}}"
       "@keyframes turn{to{transform:rotate(360deg)}}@keyframes back{to{transform:rotate(-360deg)}}@keyframes belt{from{stroke-dashoffset:28}to{stroke-dashoffset:0}}"
       "@keyframes ring{0%{transform:scale(1);opacity:.7}14%,100%{transform:scale(1.38);opacity:0}}"
       ".b{animation:drop .5s cubic-bezier(.4,0,.6,1) both,wave 12s infinite}.s{transform-box:fill-box;transform-origin:center}")


def route(pts, color, w, delay, dur, attrs=""):
    return (f'<path d="{P(pts)}" pathLength="1" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {attrs} '
            f'style="stroke-dasharray:1.01 0;animation:draw {dur}s {delay:.2f}s cubic-bezier(.5,0,.3,1) both,in .01s {delay:.2f}s both"/>')


def cargo(path, color, size, dur, delay):
    """A small load that keeps travelling along a path. Invisible when motion is off."""
    h = size / 2
    return (f'<rect x="{-h}" y="{-h}" width="{size}" height="{size}" rx="{size * .22:g}" fill="{color}" opacity="0" '
            f'style="offset-path:path(\'{path}\');animation:go {dur}s {delay:.2f}s linear infinite both"/>')


def truck(path, body, cab, k, dur, delay):
    """Seen from above, so it stays right whichever way the road turns."""
    return (f'<g opacity="0" style="offset-path:path(\'{path}\');animation:go {dur}s {delay:.2f}s linear infinite both"><g transform="scale({k:g})">'
            f'<rect x="-21" y="-10" width="28" height="20" rx="3" fill="{body}"/><rect x="9" y="-9" width="12" height="18" rx="4" fill="{cab}"/></g></g>')


def stop(x, y, r, n, color, fill, delay, sw=6, size=None, beat=None):
    s = size or r * 1.05
    more = f",hop 12s {beat:.2f}s infinite" if beat else ""
    return (f'<g class="s" style="animation:pop .45s {delay:.2f}s cubic-bezier(.3,1.6,.6,1) both{more}"><circle cx="{x:g}" cy="{y:g}" r="{r}" fill="{fill}" stroke="{color}" stroke-width="{sw}"/>'
            + (text(bold, str(n), s, x, y + s * .35, color, anchor="middle") if n else "") + "</g>")


def depot(x, y, r, ink, bg):
    k = r / 30
    return (f'<rect x="{x - r}" y="{y - r}" width="{2 * r}" height="{2 * r}" rx="{r * .3:g}" fill="{ink}"/>'
            f'<path transform="translate({x} {y}) scale({k:g})" fill="{bg}" d="M0-18L19-3V17H9V3H-9V17H-19V-3Z"/>')


# 1. Signature: the full name is a supply chain. Raw material (MO), products (HA), crates in stock (MED), delivery routes (AYATI).
# Goods move in squares. Data moves in dots: every delivery feeds the information system, whose decisions go back to procurement.
CRATES = {"M": "10001 11011 10101 10001 10001", "O": "01110 10001 10001 10001 01110", "H": "10001 10001 11111 10001 10001",
          "A": "01110 10001 11111 10001 10001", "E": "11111 10000 11110 10000 11111", "D": "11110 10001 10001 10001 11110"}


def crate(x, y, color, tape, attrs=""):
    return f'<g {attrs}><rect x="{x}" y="{y}" width="33.5" height="33.5" rx="4" fill="{color}"/><path d="M{x + 16.75} {y}v10" stroke="{tape}" stroke-width="7" opacity=".32"/></g>'


# One order crosses the whole chain every 12 seconds: when it reaches each stage.
ORDER = {1: 4.5, 2: 5.6, 3: 6.7, 4: 8.4, 5: 10.8}


def raw(x, y, color, t, attrs):
    return f'<circle {attrs} cx="{x + 16.75}" cy="{y + 16.75}" r="16.5" fill="{color}"/>'


def product(x, y, color, t, attrs):
    return f'<g {attrs}><rect x="{x}" y="{y}" width="33.5" height="33.5" rx="4" fill="{color}"/><circle cx="{x + 16.75}" cy="{y + 16.75}" r="7" fill="{t["orange"]}"/></g>'


def packed(x, y, color, t, attrs):
    return crate(x, y, color, t["bg"], attrs)


def gear(cx, cy, r, teeth, color, hole, turn):
    k = "".join(f'<rect x="{cx - r * .2:g}" y="{cy - r * 1.3:g}" width="{r * .4:g}" height="{r * .6:g}" rx="2" transform="rotate({360 / teeth * i:g} {cx} {cy})"/>' for i in range(teeth))
    return f'<g fill="{color}" style="transform-origin:{cx}px {cy}px;animation:{turn} 6s linear infinite">{k}<circle cx="{cx}" cy="{cy}" r="{r}"/><circle cx="{cx}" cy="{cy}" r="{r * .4:g}" fill="{hole}"/></g>'


def stage(t, n, name, x, y, c, end, size):
    """Numbered caption, with an arrow towards the next stage."""
    r = size * .62; tx = x + 2 * r + size * .4; w = width(bold, name, size); a = tx + w + 22; m = y - size * .35
    o = f'<circle class="s" cx="{x + r:g}" cy="{m:g}" r="{r:g}" fill="{t[c]}" opacity="0" style="animation:ping 12s {ORDER[n]}s infinite"/><circle cx="{x + r:g}" cy="{m:g}" r="{r:g}" fill="{t[c]}"/>' + text(bold, str(n), size * .8, x + r, m + size * .28, t["bg"], anchor="middle") + text(bold, name, size, tx, y, t["ink"])
    return o + (f'<path d="M{a:g} {m:g}H{end}m-11 -10l11 10l-11 10" fill="none" stroke="{t["line"]}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>' if end and end - a > 40 else "")


def pill(t, cx, y, w, h, label, icon, size, solid=False):
    fg, k = (t["bg"], size / 34) if solid else (t["ink"], size / 34)
    tw = width(bold, label, size); x = cx - (tw + 44 * k) / 2; m = y + h / 2; c = fg if solid else t["blue"]
    art = {"erp": "".join(f'<rect x="{a}" y="{b}" width="12" height="12" rx="3"/>' for a in (0, 17) for b in (-14, 3)),
           "data": '<path d="M0-9a14.5 6 0 0 1 29 0v18a14.5 6 0 0 1-29 0Z"/><path d="M1-7a14 5.500 0 0 0 27 0M1 2a14 5.500 0 0 0 27 0" fill="none" stroke="%s" stroke-width="2.500"/>' % (t["hub"]),
           "ai": '<path d="M13-15Q15 0 28 2Q15 4 13 18Q11 4-2 2Q11 0 13-15ZM26-17Q27-11 32-10Q27-9 26-3Q25-9 20-10Q25-11 26-17Z"/>',
           "bars": '<rect x="0" y="1" width="7" height="13" rx="2"/><rect x="11" y="-6" width="7" height="20" rx="2"/><rect x="22" y="-14" width="7" height="28" rx="2"/>'}[icon]
    return (f'<rect x="{cx - w / 2}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{t["blue"] if solid else t["hub"]}" stroke="{t["blue"]}" stroke-width="5"/>'
            f'<g transform="translate({x:g} {m:g}) scale({k:g})" fill="{c}">{art}</g>' + text(bold, label, size, x + 44 * k, m + size * .35, fg))


def information(t, B, phone):
    top, h, bus = B + 82, 78 if phone else 64, B + 58
    P4 = [(170, 250, "ERP", "erp"), (510, 260, "Data", "data"), (810, 190, "AI", "ai"), (1240, 390, "Decisions", "bars")] if phone else [(585, 170, "ERP", "erp"), (835, 180, "Data", "data"), (1060, 140, "AI", "ai"), (1320, 250, "Decisions", "bars")]
    m, first, last = top + h / 2, P4[0][0], P4[-1][0]
    dots = lambda d, w=5: f'<path d="{d}" fill="none" stroke="{t["blue"]}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1 11"/>'
    pulse = lambda d, dur, wait: f'<circle r="8" fill="{t["blue"]}" opacity="0" style="offset-path:path(\'{d}\');animation:go {dur}s {wait}s linear infinite both"/>'
    o = [dots(f"M{x} {B + 40}V{bus}") for x in (60, 350, 540, 730, 1020, 1195, 1440)]
    back = f"M{last} {m:g}H1508V10H14V60H30"  # decisions close the loop
    o += [dots(f"M60 {bus}H1440"), dots(f"M{first} {bus}V{top}"), dots(f"M{first} {m:g}H{last}", 6), dots(back),
          f'<path d="M22 51l10 9l-10 9" fill="none" stroke="{t["blue"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>']
    o += [pulse(f"M{x} {B + 40}V{bus}H{first}V{top + 10}", 4, w) for x, w in ((60, 4), (540, 5.5), (1020, 4.7), (1440, 6.2))]
    o += [pulse(f"M{first} {m:g}H{last}", 4, w) for w in (4.5, 6.5)] + [pulse(back, 9, w) for w in (5, 8, 11)]
    o += [f'<g class="s" style="animation:hop 12s {ORDER[5] + k * .45:.2f}s infinite">{pill(t, cx, top, w, h, l, i, 46 if phone else 34, l == "Decisions")}</g>' for k, (cx, w, l, i) in enumerate(P4)]
    return "".join(o) + (stage(t, 5, "Information system", 42, top + h + 66, "blue", 0, 46) if phone else stage(t, 5, "Information system", 42, m + 12, "blue", 0, 34))


def signature(t, phone=False):
    X0, Y0, CELL, FLOOR, BELT, ROAD, T, B = 42, 168, 35, 346, 368, 448, 538, 790
    M, J, L = B - 80, T + 130, 46 if phone else 34
    o = [stage(t, 1, "Procurement", 42, 48, "green", 440, L), stage(t, 2, "Production", 462, 48, "orange", 860, L), stage(t, 3, "Warehousing", 882, 48, "blue", 1478, L), stage(t, 4, "Delivery", 42, 424 + (6 if phone else 0), "ink", 0, L)]
    # 1 a ship brings raw material
    ship = (f'<path d="M96 118H332L306 150H124Z" fill="{t["ink"]}"/><path d="M118 92h26v24h-26z" fill="{t["ink"]}"/>'
            + "".join(f'<rect x="{x}" y="{y}" width="38" height="17" rx="3" fill="{t[c]}"/>' for x, y, c in ((160, 98, "green"), (201, 98, "orange"), (242, 98, "blue"), (180, 78, "blue"), (221, 78, "green"))))
    o.append(f'<g style="animation:ship 12s ease-in-out infinite both">{ship}</g><path d="M42 153H427" stroke="{t["green"]}" stroke-width="5" stroke-linecap="round" stroke-dasharray="16 12" style="animation:belt 2s linear infinite reverse"/>')
    # 2 the machine turns
    o.append(gear(632, 112, 30, 8, t["orange"], t["bg"], "turn") + gear(697, 121, 22, 8, t["ink"], t["bg"], "back"))
    o.append(f'<path d="M462 153H586M734 153H847" stroke="{t["line"]}" stroke-width="6" stroke-linecap="round"/>')
    # 3 a crane stacks the crates
    o.append(f'<path d="M882 76H1478" stroke="{t["line"]}" stroke-width="7" stroke-linecap="round"/><g style="animation:crane 12s linear infinite both"><path d="M1455 80V108" stroke="{t["mute"]}" stroke-width="5"/><rect x="1427" y="66" width="56" height="20" rx="6" fill="{t["ink"]}"/>{crate(1438, 106, t["blue"], t["bg"])}</g>')
    accents = {(0, 4, 0): "green", (1, 0, 2): "green", (0, 1, 3): "green", (1, 3, 4): "green", (4, 4, 4): "green", (5, 2, 2): "blue", (6, 0, 1): "orange"}
    # faint plan of the name, readable before the first delivery
    slots = [(X0 + (i * 6 + col) * CELL, Y0 + row * CELL) for i, ch in enumerate("MOHAMED") for row, bits in enumerate(CRATES[ch].split()) for col, b in enumerate(bits) if b == "1"]
    o.append(f'<path d="{"".join(f"M{x + 5} {y + 5}h23v23h-23z" for x, y in slots)}" fill="{t["line"]}" opacity=".4"/>')
    for i, ch in enumerate("MOHAMED"):
        draw = raw if i < 2 else product if i < 4 else packed
        for row, bits in enumerate(CRATES[ch].split()):
            for col, bit in enumerate(bits):
                if bit == "1":
                    x = X0 + (i * 6 + col) * CELL
                    o.append(draw(x, Y0 + row * CELL, t[accents.get((i, row, col), "ink")], t, f'class="b" style="animation-delay:{(x - X0) / 1435 * 2.1 + (4 - row) * .09:.2f}s,{4.5 + (x - X0) / 1435 * 3.6 + (4 - row) * .04:.2f}s"'))
    # one belt links the stages, and what rides on it changes at each one
    o.append(f'<path d="M36 {FLOOR + 2}H1484" stroke="{t["line"]}" stroke-width="5" stroke-linecap="round"/><path d="M36 {BELT + 8}H1484" stroke="{t["mute"]}" stroke-width="6" stroke-linecap="round" stroke-dasharray="14 14" style="animation:belt 1.2s linear infinite"/>')
    ride = lambda a, b, shape, wait: f'<g opacity="0" style="offset-path:path(\'M{a} {BELT - 6}H{b}\');offset-rotate:0deg;animation:go 4s {wait}s linear infinite both">{shape}</g>'
    for k in (0, 2):
        o.append(ride(50, 445, f'<circle r="10" fill="{t["green"]}"/>', 2 + k))
        o.append(ride(445, 865, f'<rect x="-10" y="-10" width="20" height="20" rx="3" fill="{t["ink"]}"/><circle r="4.5" fill="{t["orange"]}"/>', 2 + k))
        o.append(ride(865, 1440, f'<rect x="-10" y="-10" width="20" height="20" rx="3" fill="{t["blue"]}"/><path d="M0 -10v7" stroke="{t["bg"]}" stroke-width="4"/>', 2 + k))
    # 4 three vehicles leave the depot
    V = [("blue", [[(60, B), (205, T), (350, B)], [(105, M), (305, M)]], [(205, T), (60, B), (350, B)], 2.0),
         ("blue", [[(405, T), (540, J), (675, T)], [(540, J), (540, B)]], [(405, T), (675, T), (540, J), (540, B)], 2.4),
         ("orange", [[(730, B), (875, T), (1020, B)], [(775, M), (975, M)]], [(875, T), (730, B), (1020, B)], 2.2),
         ("orange", [[(1060, T), (1330, T)], [(1195, T), (1195, B)]], [(1060, T), (1330, T), (1195, B)], 2.6),
         ("green", [[(1440, T), (1440, B)]], [(1440, T), (1440, B)], 2.8)]
    o.append(f'<path d="M1440 {BELT + 8}V{ROAD}" stroke="{t["line"]}" stroke-width="7"/>')
    for x, d in ((1440, 1.5), (875, 1.6), (205, 1.7)): o.append(route([(1440, ROAD), (x, ROAD), (x, T)] if x < 1440 else [(1440, ROAD), (1440, T)], t["line"], 7, d, .9))
    n = {"blue": 0, "orange": 0, "green": 0}; stops, loads = [], []
    plan = "".join(P(l) for v in V for l in v[1])
    o.append(f'<path d="{plan}" fill="none" stroke="{t["line"]}" stroke-width="30" stroke-linecap="round" stroke-linejoin="round" opacity=".4"/>')
    for c, lines, st, d in V:
        for i, l in enumerate(lines): o.append(route(l, t[c], 46, d + i * .5, .9))
        for j, (x, y) in enumerate(st):
            n[c] += 1; stops.append(stop(x, y, 31, n[c], t[c], t["bg"], d + .35 + j * .22, 8, 34, 8.6 + n[c] * .3))
    for i, (c, x) in enumerate((("blue", 205), ("orange", 875))): loads.append(truck(P([(1440, ROAD), (x, ROAD), (x, T)]), t[c], t["ink"], 1.15, 6, 4 + i * 3))
    for i, v in enumerate(V): loads.append(truck(P(v[1][0]), t["bg"], t["bg"], 1, 6, 5 + i * .8))
    goods = "".join(o + loads + stops) + depot(1440, ROAD - 14, 32, t["ink"], t["bg"])
    return f'<g transform="translate(0 24)">{goods}</g>' + information(t, B + 24, phone)


# 2. The system map: same labels and links as the original diagram.
SRC = ["Logistics & Distribution", "Production & Inventory", "Procurement & Sourcing"]
HUBS = [("blue", "Operations Research, Data & AI", ["Operations Research (VRP · Optimization)", "Python · SQL · Data & BI", "AI Agents & Process Automation"], "modeling & decision intelligence"),
        ("orange", "Enterprise IT, ERP & Web", ["ERP & CRM Systems (Odoo · Custom)", "Websites & Business Web Apps", "Databases · APIs & Integration"], "digital systems for business")]
OUTS = [("blue", ["Optimized &", "Sustainable Ops"]), ("blue", ["Live Dashboards &", "Decision Tools"]), ("orange", ["Custom Web &", "ERP Platforms"])]
STD = ["Git", "Testing", "CI/CD", "Docker", "Cloud"]


def hub(t, x, y, w, h, i, ts, bs, lh):
    c, title, lines, _ = HUBS[i]
    o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="{t["hub"]}" stroke="{t[c]}" stroke-width="5"/>' + text(bold, title, ts, x + w / 2, y + 30 + ts, t[c], anchor="middle")
    return o + "".join(text(med, l, bs, x + w / 2, y + 42 + ts + lh * (k + 1), t["ink"], anchor="middle") for k, l in enumerate(lines))


def flow(d, color, i, w=6):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>', cargo(d, color, 20, 3.6, i * .6)


def standards(t, w, y, size, gap):
    label = "Engineering Standards"; lw = width(bold, label, size)
    tot = lw + gap + sum(width(med, s, size) + gap for s in STD); x = (w - tot + gap) / 2
    o = text(bold, label, size, x, y, t["ink"]); x += lw + gap
    for s in STD:
        o += f'<circle cx="{x - gap / 2:g}" cy="{y - size * .34:g}" r="5" fill="{t["green"]}"/>' + text(med, s, size, x, y, t["ink"]); x += width(med, s, size) + gap
    return o


def system(t):
    ys = [160, 345, 530]; hx, hw = 474, 540; o, loads = [], []
    o += [text(bold, "SUPPLY CHAIN & OPS", 24, 10, 46, t["mute"], 1), text(bold, "DELIVERABLES & IMPACT", 24, 1510, 46, t["mute"], 1, "end")]
    links = [(f"M356 {ys[0]}H{hx}", "blue"), (f"M356 {ys[1]}C430 {ys[1]} 400 220 {hx} 220", "blue"), (f"M356 {ys[1]}C430 {ys[1]} 400 470 {hx} 470", "orange"), (f"M356 {ys[2]}H{hx}", "orange"),
             (f"M{hx + hw} {ys[0]}H1206", "blue"), (f"M{hx + hw} 220C1120 220 1110 {ys[1]} 1206 {ys[1]}", "blue"), (f"M{hx + hw} {ys[2]}H1206", "orange")]
    for i, (d, c) in enumerate(links):
        a, b = flow(d, t[c], i); o.append(a); loads.append(b)
    a, b = flow("M744 282V408", t["mute"], 2, 5); b = b.replace("linear infinite both", "linear infinite alternate both"); o.append(a.replace("/>", ' stroke-dasharray="2 13"/>')); loads.append(b)
    for i, s in enumerate(SRC):
        o.append(f'<circle cx="356" cy="{ys[i]}" r="13" fill="{t["bg"]}" stroke="{t["ink"]}" stroke-width="6"/>' + text(bold, s, 27, 330, ys[i] + 9, t["ink"], anchor="end"))
    o += [hub(t, hx, 82, hw, 200, 0, 32, 25, 36), hub(t, hx, 408, hw, 200, 1, 32, 25, 36)]
    o += [text(med, HUBS[0][3], 24, 744, 58, t["mute"], anchor="middle"), text(med, HUBS[1][3], 24, 744, 646, t["mute"], anchor="middle")]
    o += [text(med, "Ops Data", 22, 418, 140, t["mute"], anchor="middle"), text(med, "Models & KPIs", 22, 1110, 140, t["mute"], anchor="middle"), text(med, "SQL / APIs", 24, 768, 353, t["mute"])]
    for k, ((c, ls), y) in enumerate(zip(OUTS, ys)):
        o.append(f'<g class="s" style="animation:bump 3.6s {5.9 + k * .6:.1f}s infinite"><rect x="1206" y="{y - 56}" width="304" height="112" rx="18" fill="{t["bg"]}" stroke="{t[c]}" stroke-width="4"/>' + "".join(text(bold, l, 27, 1358, y - 8 + q * 36, t["ink"], anchor="middle") for q, l in enumerate(ls)) + "</g>")
    o.append(f'<path d="M10 684H1510" stroke="{t["line"]}" stroke-width="3"/>' + standards(t, 1520, 736, 27, 52))
    return "".join(o + loads)


def system_phone(t):
    o, loads = [], []
    o.append(text(bold, "SUPPLY CHAIN & OPS", 32, 20, 44, t["mute"], 1))
    for i, s in enumerate(SRC):
        y = 104 + i * 66
        o.append(text(bold, s, 40, 160, y + 14, t["ink"]))
    def add(d, c, i):
        a, b = flow(d, t[c], i, 8); o.append(a); loads.append(b)
    H1, H2, HH = 400, 830, 254
    add(f"M120 104V{H1}", "blue", 0); add(f"M80 170V{H1}", "blue", 1)
    add(f"M80 170L40 236V330H8V{H2 + 120}H20", "orange", 2)
    for y, x in ((104, 120), (170, 80), (236, 40)): o.append(f'<circle cx="{x}" cy="{y}" r="16" fill="{t["bg"]}" stroke="{t["ink"]}" stroke-width="7"/>')
    o.append(text(med, "Ops Data", 32, 160, 318, t["mute"])); o.append(text(med, HUBS[0][3], 32, 160, 372, t["mute"]))
    o += [hub(t, 20, H1, 720, HH, 0, 43, 34, 48), hub(t, 20, H2, 720, HH, 1, 43, 34, 48)]
    a, b = flow(f"M380 {H1 + HH}V{H2}", t["mute"], 1, 6); b = b.replace("linear infinite both", "linear infinite alternate both"); o.append(a.replace("/>", ' stroke-dasharray="2 15"/>')); loads.append(b)
    o.append(text(med, "SQL / APIs", 32, 412, 728, t["mute"])); o.append(text(med, HUBS[1][3], 32, 380, H2 + HH + 46, t["mute"], anchor="middle"))
    y0 = 1230
    o.append(text(bold, "DELIVERABLES & IMPACT", 32, 20, y0 - 34, t["mute"], 1)); o.append(text(med, "Models & KPIs", 32, 740, y0 - 34, t["mute"], anchor="end"))
    for i, (c, ls) in enumerate(OUTS):
        y = y0 + i * 100
        o.append(f'<rect x="20" y="{y}" width="720" height="80" rx="18" fill="{t["bg"]}" stroke="{t[c]}" stroke-width="5"/>' + text(bold, " ".join(ls), 38, 380, y + 53, t["ink"], anchor="middle"))
    o.append(f'<path d="M20 1552H740" stroke="{t["line"]}" stroke-width="4"/>' + text(bold, "Engineering Standards", 36, 380, 1608, t["ink"], anchor="middle"))
    o.append(text(med, "  ·  ".join(STD), 34, 380, 1660, t["ink"], anchor="middle"))
    return "".join(o + loads)


# 3. The stack: every group is a line, every tool a stop on it.
LINES = [("ERP, automation, AI & design", "orange", [("odoo", "Odoo"), ("n8n", "n8n"), ("claude", "Claude"), ("googlegemini", "Gemini"), (None, "Antigravity"), ("figma", "Figma"), ("notion", "Notion")]),
         ("Databases & BI", "green", [("postgresql", "PostgreSQL"), ("sqlite", "SQLite"), ("supabase", "Supabase"), ("microsoftsqlserver", "SQL Server"), ("powerbi", "Power BI"), ("streamlit", "Streamlit")]),
         ("Languages", "blue", [("python", "Python"), ("typescript", "TypeScript"), ("javascript", "JavaScript"), ("html5", "HTML"), ("css3", "CSS"), ("latex", "LaTeX")]),
         ("Web frameworks", "orange", [("fastapi", "FastAPI"), ("react", "React"), ("nextdotjs", "Next.js"), ("vuedotjs", "Vue"), ("astro", "Astro"), ("nestjs", "NestJS"), ("nodedotjs", "Node.js"), ("tailwindcss", "Tailwind")]),
         ("Cloud & developer tools", "blue", [("docker", "Docker"), ("amazonwebservices", "AWS"), ("cloudflare", "Cloudflare"), ("git", "Git"), ("githubactions", "GitHub Actions"), ("linux", "Linux"), ("fedora", "Fedora"), ("visualstudiocode", "VS Code")])]


def tool(t, x, y, r, icon, name, c, size, wait=0):
    k = r * 1.08 / 24
    g = f'<path transform="translate({x - 12 * k:g} {y - 12 * k:g}) scale({k:g})" fill="{t["ink"]}" d="{ICONS[icon]}"/>' if icon else text(big, name[0], r * 1.1, x, y + r * .4, t["ink"], anchor="middle")
    ring = f'<circle class="s" cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{t[c]}" stroke-width="5" opacity="0" style="animation:ring 7s {wait:.2f}s infinite both"/>'
    return f'{ring}<circle cx="{x}" cy="{y}" r="{r}" fill="{t["bg"]}" stroke="{t[c]}" stroke-width="6"/>{g}' + text(med, name, size, x, y + r + size + 12, t["ink"], anchor="middle")


def stack(t):
    o = []; step = 192
    for i, (title, c, tools) in enumerate(LINES):
        y = 92 + i * 192; xs = [88 + step * j for j in range(len(tools))]
        o.append(text(bold, title, 28, 48, y - 58, t[c])); d = f"M{xs[0]} {y}H{xs[-1]}"
        o.append(f'<path d="{d}" stroke="{t[c]}" stroke-width="12"/>' + cargo(d, t["bg"], 9, 7, i * .9))
        o += [tool(t, x, y, 40, a, b, c, 25, i * .9 + 7 * j / (len(tools) - 1)) for j, (x, (a, b)) in enumerate(zip(xs, tools))]
    return "".join(o)


def stack_phone(t):
    o, y = [], 40
    for i, (title, c, tools) in enumerate(LINES):
        o.append(text(bold, title, 38, 24, y, t[c])); y += 74
        pts = [(100 + 187 * (j % 4), y + 154 * (j // 4)) for j in range(len(tools))]
        o += [f'<path d="{P([row[0], row[-1]])}" stroke="{t[c]}" stroke-width="13"/>' for row in (pts[:4], pts[4:])]
        o += [tool(t, x, yy, 42, a, b, c, 27, i * .9 + 7 * j / (len(tools) - 1)) for j, ((x, yy), (a, b)) in enumerate(zip(pts, tools))]
        y = pts[-1][1] + 154
    return "".join(o)


# 4. waypoint-vrp: the solved Algiers benchmark, stop order as shown in the app.
S = {r["id"]: r for r in csv.DictReader((D / "data/algiers_stops.csv").open())}
VEH = [("blue", "Vehicle 1", "32.1 km, 8 stops", "D11 D13 D18 D15 D12 D19 D05 D16"), ("orange", "Vehicle 2", "33.5 km, 7 stops", "D14 D09 D08 D04 D10 D03 D02"), ("green", "Vehicle 3", "9.4 km, 4 stops", "D07 D17 D01 D06")]


def waypoint(t, phone=False):
    W, H = (760, 1000) if phone else (1520, 700)
    ox, oy, kx = (50, 520, 3950) if phone else (650, 62, 4980); ky = kx * 1.25 * (.92 if phone else .98)
    pos = lambda k: (ox + (float(S[k]["longitude"]) - 3.010) * kx, oy + (36.7705 - float(S[k]["latitude"])) * ky)
    o = [f'<rect width="{W}" height="{H}" rx="28" fill="{t["bg"]}"/>']
    o.append(f'<path d="{P([pos(k) for k in S] + [pos("depot_dz")])}" fill="none" stroke="{t["mute"]}" stroke-width="3" stroke-dasharray="3 10" stroke-linecap="round" opacity=".38"/>')
    dots, x0 = [], 48 if phone else 64
    for i, (c, name, info, ids) in enumerate(VEH):
        pts = [pos(k) for k in ["depot_dz", *ids.split(), "depot_dz"]]
        o.append(route(pts, t[c], 9, .4 + i * .5, 2)); o.append(truck(P(pts), "#fff", t[c], .95, 9 if i < 2 else 4.5, 3 + i * .8))
        dots += [stop(x, y, 18, j + 1, t[c], t["bg"], .6 + i * .5 + j * .2, 5, 21) for j, (x, y) in enumerate(pts[1:-1])]
    o += dots + [depot(*pos("depot_dz"), 24, "#FFFFFF", t["bg"])]
    s = 1.12 if phone else 1
    o.append(text(big, "RouteOptim", 74 * s, x0, 118, t["ink"], track=-1))
    o.append(text(big, "-40.3%", 128 * s, x0 - 6, 262 if not phone else 268, t["orange"], track=-3))
    y, fs, k = (322, 38, 3.2) if not phone else (330, 42, 3.9)
    o.append(text(bold, "distance", fs, x0, y, t["ink"]) + text(med, "Algiers benchmark", fs * .78, x0 + width(bold, "distance", fs) + 20, y, t["mute"]))
    # before and after, to scale: the second bar is the three routes end to end
    h, y = (30, 356) if not phone else (34, 366); full = 125.5 * k; x = x0
    o.append(f'<rect x="{x0 + 2}" y="{y + 2}" width="{full - 4:g}" height="{h - 4}" rx="7" fill="none" stroke="{t["mute"]}" stroke-width="3" stroke-dasharray="4 8"/>' + text(bold, "125.5 km", h * .9, x0 + full + 16, y + h * .82, t["mute"]))
    y += h + 14; o.append('<g style="transform-origin:%gpx 0;animation:grow 1.6s 1s cubic-bezier(.5,0,.2,1) both">' % x0)
    for c, km in (("blue", 32.1), ("orange", 33.5), ("green", 9.4)):
        o.append(f'<rect x="{x:g}" y="{y}" width="{km * k - 4:g}" height="{h}" rx="7" fill="{t[c]}"/>'); x += km * k
    o.append("</g>" + text(bold, "75.0 km", h * .9, x + 12, y + h * .82, t["ink"], attrs='style="animation:in .4s 2.5s both"'))
    if not phone:
        for i, (c, name, info, _) in enumerate(VEH):
            y = 500 + i * 48; o.append(f'<path d="M{x0 + 5} {y - 9}h36" stroke="{t[c]}" stroke-width="10" stroke-linecap="round"/>' + text(bold, name, 27, x0 + 66, y, t["ink"]) + text(med, info, 27, x0 + 214, y, t["mute"]))
        y += 48; o.append(f'<path d="M{x0} {y - 9}h48" stroke="{t["mute"]}" stroke-width="4" stroke-dasharray="3 10" stroke-linecap="round"/>' + text(med, "Before optimization", 27, x0 + 66, y, t["mute"]))
    return "".join(o)


# 5. routezone: the solved two-echelon network, 2 of 4 candidate warehouses open.
C = {"Oran": (35.733, -.633), "Alger": (36.754, 3.059), "Bejaia": (36.754, 5.084), "Setif": (36.190, 5.410), "Constantine": (36.365, 6.614), "Annaba": (36.900, 7.767), "Batna": (35.556, 6.174)}


def network(t, phone=False):
    W, H = (760, 900) if phone else (1520, 640)
    ox, oy, kx, ky = (80, 440, 59, 190) if phone else (560, 120, 97, 245)
    p = {k: (ox + (b + .633) * kx, oy + (36.9 - a) * ky) for k, (a, b) in C.items()}
    o = [f'<rect width="{W}" height="{H}" rx="28" fill="{t["bg"]}"/>']
    a, b = p["Bejaia"], p["Constantine"]
    o.append(f'<path d="{P([a, b])}" stroke="{t["blue"]}" stroke-width="7" stroke-dasharray="2 14" stroke-linecap="round"/>'); runs = [cargo(P([a, b]), t["blue"], 18, 3, 1)]
    for i, (a, b) in enumerate((("Alger", "Oran"), ("Alger", "Setif"), ("Constantine", "Annaba"), ("Constantine", "Batna"))):
        o.append(route([p[a], p[b]], t["green"], 8, .3 + i * .3, 1)); runs.append(truck(P([p[a], p[b]]), "#fff", t["green"], .9, 5, 2 + i * .9))
    o += runs; fs = 32 if phone else 28
    off = {"Oran": (0, 74, "middle"), "Alger": (0, -46, "middle"), "Bejaia": (0, -40, "middle"), "Setif": (0, 58, "middle"), "Constantine": (40, 16, "start"), "Annaba": (0, -46, "middle"), "Batna": (0, 58, "middle")}
    if phone: off["Constantine"] = (40, 14, "start")
    for k, (x, y) in p.items():
        if k in ("Alger", "Constantine"): g = f'<rect class="s" x="{x - 28}" y="{y - 28}" width="56" height="56" rx="9" fill="{t["green"]}" opacity="0" style="animation:ping 6s {1 if k == "Alger" else 4}s infinite"/>' + depot(x, y, 28, t["green"], t["bg"])
        elif k in ("Oran", "Annaba"): g = f'<rect x="{x - 24}" y="{y - 24}" width="48" height="48" rx="9" fill="{t["bg"]}" stroke="{t["mute"]}" stroke-width="5"/><path d="M{x - 9} {y - 9}l18 18m0-18l-18 18" stroke="{t["mute"]}" stroke-width="5" stroke-linecap="round"/>'
        elif k == "Bejaia": g = f'<rect x="{x - 18}" y="{y - 18}" width="36" height="36" rx="5" transform="rotate(45 {x} {y})" fill="{t["blue"]}"/>'
        else: g = f'<circle cx="{x}" cy="{y}" r="17" fill="{t["bg"]}" stroke="{t["orange"]}" stroke-width="7"/>'
        dx, dy, an = off[k]; o.append(g + text(bold, k, fs, x + dx, y + dy, t["ink"], anchor=an))
    x0 = 48 if phone else 64
    o.append(text(big, "routezone", 84 if phone else 74, x0, 122, t["ink"], track=-1))
    ls = ["Warehouse location and", "network optimizer"]
    o += [text(med, l, 38 if phone else 32, x0, (186 if phone else 178) + i * (48 if phone else 42), t["mute"]) for i, l in enumerate(ls)]
    leg = [("green", "Open warehouse"), ("mute", "Closed candidate"), ("blue", "Supply port"), ("orange", "Market")]
    for i, (c, n) in enumerate(leg):
        x, y = (x0 + (i % 2) * 340, 800 + i // 2 * 52) if phone else (x0, 408 + i * 48)
        s = {"green": f'<rect x="{x}" y="{y - 21}" width="24" height="24" rx="6" fill="{t[c]}"/>', "mute": f'<rect x="{x + 2}" y="{y - 19}" width="20" height="20" rx="5" fill="none" stroke="{t[c]}" stroke-width="4"/>',
             "blue": f'<rect x="{x + 3}" y="{y - 18}" width="18" height="18" rx="3" transform="rotate(45 {x + 12} {y - 9})" fill="{t[c]}"/>', "orange": f'<circle cx="{x + 12}" cy="{y - 9}" r="10" fill="none" stroke="{t[c]}" stroke-width="5"/>'}[c]
        o.append(s + text(med, n, 31 if phone else 27, x + 42, y, t["ink"]))
    return "".join(o)


# 6. Links as stops.
def button(label, c, solid):
    w = width(bold, label, 30) + 100
    def draw(t):
        fg = t["on"] if solid else t["ink"]
        return (f'<rect x="3" y="3" width="{w - 6:g}" height="66" rx="33" fill="{t[c] if solid else t["bg"]}" stroke="{t[c]}" stroke-width="5"/>'
                f'<circle class="s" cx="38" cy="36" r="9" fill="none" stroke="{fg if solid else t[c]}" stroke-width="4" opacity="0" style="animation:beat 2.8s infinite"/>'
                f'<circle cx="38" cy="36" r="9" fill="none" stroke="{fg if solid else t[c]}" stroke-width="6"/>' + text(bold, label, 30, 62, 46.5, fg))
    return round(w), draw


def panel(w, h, draw, pad=20):
    """Own background behind a drawing. The browser picks dark or light from the computer's setting, which can
    differ from the GitHub theme: without a background the dark ink then lands on a white page."""
    return lambda t: f'<rect width="{w + 2 * pad}" height="{h + 2 * pad}" rx="28" fill="{t["bg"]}"/><g transform="translate({pad} {pad})">{draw(t)}</g>'


if __name__ == "__main__":
    def save_panel(name, w, h, draw, title):
        save(OUT, name, w + 40, h + 40, panel(w, h, draw), THEMES, title, CSS)

    NAME = "MOHAMED AYATI as a supply chain: procurement, production, warehousing, delivery, and the information system that steers it"
    save_panel("signature", 1520, 976, signature, NAME)
    save_panel("signature-phone", 1520, 1060, lambda t: signature(t, True), NAME)
    save_panel("system", 1520, 760, system, "Supply chain operations connected to operations research, data, AI, ERP and web")
    save_panel("system-phone", 760, 1690, system_phone, "Supply chain operations connected to operations research, data, AI, ERP and web")
    save_panel("stack", 1520, 960, stack, "Languages and tech stack")
    save_panel("stack-phone", 760, 1900, stack_phone, "Languages and tech stack")
    for n, f, a, b, ti in (("waypoint", waypoint, (1520, 700), (760, 1000), "RouteOptim: optimized delivery routes in Algiers"), ("routezone", network, (1520, 640), (760, 900), "routezone: two-echelon warehouse network in Algeria")):
        save(OUT, n, *a, f, POSTER, ti, CSS); save(OUT, n + "-phone", *b, lambda t, f=f: f(t, True), POSTER, ti, CSS)
    for n, l, c, s in (("site", "devaultos.me", "blue", True), ("linkedin", "LinkedIn", "blue", False), ("x", "X", "blue", False), ("mail", "contact@devaultos.me", "orange", False)):
        w, d = button(l, c, s); save(OUT, "link-" + n, w, 72, d, THEMES, l, "@keyframes beat{0%{transform:scale(1);opacity:.8}60%,100%{transform:scale(2);opacity:0}}.s{transform-box:fill-box;transform-origin:center}")
