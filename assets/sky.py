"""Draws the constellation banner: python assets/sky.py (needs fonttools and the Sitka fonts from Windows)."""
import math
import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONTS = Path("C:/Windows/Fonts")
OUT = Path(__file__).parent


def load(name, opsz, wght):
    return instantiateVariableFont(TTFont(FONTS / name), {"opsz": opsz, "wght": wght})


DISPLAY = load("SitkaVF-Italic.ttf", 27.5, 400)
ROMAN = load("SitkaVF.ttf", 14, 400)


BOXES = []  # areas that hold words or named stars, kept clear of background stars


def text(font, s, x, y, size, fill, anchor="start"):
    glyphs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    k = size / font["head"].unitsPerEm
    names = [cmap[ord(c)] for c in s]
    width = sum(hmtx[n][0] for n in names) * k
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    BOXES.append((x - 8, y - size, x + width + 8, y + size * .35))
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for n in names:
        glyphs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += hmtx[n][0] * k
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


THEMES = {
    "dark": dict(sky="#070b1f", edge="#26305e", grid="#25305f", line="#9fb4ea", ink="#f1f5ff", soft="#a9b8e3",
                 dust="#c9d6ff", security="#c08cff", apps="#6cc0ff", c="#f1f5ff",
                 clouds=[("#2a6fc0", .55), ("#5a35b5", .5), ("#7a2a86", .32)], glow=.6),
    "light": dict(sky="#f3f6ff", edge="#b9c5ea", grid="#cfd8f3", line="#4a5a9c", ink="#121a45", soft="#465389",
                  dust="#7f8dc0", security="#7a2fd0", apps="#1668b8", c="#121a45",
                  clouds=[("#9cc4f2", .5), ("#c3b2f2", .5), ("#e6c2ea", .4)], glow=.35),
}

# name, x, y, radius, label side, label dx, label dy; both arms are listed from the top down to security
WIDE = dict(
    w=1200, h=560, pole=(840, -420), rings=range(520, 1300, 130), spokes=range(20, 165, 12),
    name=(60, 232, 176), lines=[(68, 304), (68, 340)], size=26, label=31,
    apps=[("Cloud", 590, 92, 9, "end"), ("DevOps", 640, 196, 7, "end"),
          ("CI/CD", 716, 284, 7, "end"), ("AI", 756, 380, 7, "end")],
    c=[("Linux", 1062, 118, 7, "start"), ("Networks", 966, 268, 7, "start")],
    security=("Cybersecurity", 842, 480, 13), sec_label=(872, 489, "start"),
    band=[(130, 520, 420, 120, -26), (560, 330, 380, 110, -26), (1010, 120, 360, 120, -26)], stars=150, small=25,
    words=[("Open source", 92, 66), ("Web", 768, 140), ("Backend", 846, 214), ("Data", 812, 312), ("Identity", 1046, 376), ("Automation", 440, 436)],
    meteors=[(420, 40, 6), (1130, 180, 11), (330, 330, 17)],
    planet=(222, 452, 30), traveller=1.0, route=[(222, 452), (400, 512), (640, 510), "Cybersecurity", "Networks", "Linux",
           (1010, 26), (850, 60), (715, 104), "Cloud", "DevOps", "CI/CD", "AI", "Cybersecurity", (960, 680)])
TALL = dict(
    w=640, h=890, pole=(330, -420), rings=range(560, 1500, 130), spokes=range(50, 135, 10),
    name=(38, 170, 158), lines=[(44, 226), (44, 264)], size=29, label=33,
    apps=[("Cloud", 62, 390, 11, "start"), ("DevOps", 104, 486, 9, "start"),
          ("CI/CD", 176, 572, 9, "start"), ("AI", 218, 664, 9, "end")],
    c=[("Linux", 560, 420, 9, "end"), ("Networks", 436, 584, 9, "start")],
    security=("Cybersecurity", 320, 768, 15), sec_label=(320, 852, "middle"),
    band=[(90, 760, 330, 110, -38), (320, 520, 330, 110, -38), (560, 260, 300, 110, -38)], stars=130, small=27,
    words=[("Open source", 236, 338), ("Web", 312, 412), ("Backend", 312, 500), ("Data", 338, 640), ("Identity", 492, 690), ("Automation", 448, 772)],
    meteors=[(560, 60, 6), (330, 330, 11), (610, 640, 17)],
    planet=(92, 800, 25), traveller=1.15, route=[(92, 800), (196, 748), "Cybersecurity", "Networks", "Linux",
           (610, 330), (440, 306), (200, 300), (50, 318), "Cloud", "DevOps", "CI/CD", "AI", "Cybersecurity", (440, 990)])


TRAIL = [(110, 2, .45), (70, 3.5, .4), (35, 5, .5)]  # length in thousandths of the route, width, opacity
TRAVEL, LOOP = 15, 20  # seconds: the journey, and the whole cycle


def star(x, y, r, glow, t, arrivals, big=False):
    color = t[glow]
    spike = r * (3.4 if big else 2.5)
    q = r * .34
    BOXES.append((x - spike, y - spike, x + spike, y + spike))
    d = f"M{x} {y-spike}L{x+q:.1f} {y-q:.1f}L{x+spike} {y}L{x+q:.1f} {y+q:.1f}L{x} {y+spike}L{x-q:.1f} {y+q:.1f}L{x-spike} {y}L{x-q:.1f} {y-q:.1f}Z"
    body = (f'<circle cx="{x}" cy="{y}" r="{r*4.6:.1f}" fill="url(#{glow})" opacity="{t["glow"]}"/>'
            f'<path d="{d}" fill="{color}"/><circle cx="{x}" cy="{y}" r="{r*.8:.1f}" fill="{color}"/>')
    for at in arrivals:
        body = f'<g class="p" style="animation-delay:{at:.2f}s;transform-origin:{x}px {y}px">{body}</g>'
    return body


def line(a, b, color, start, end):
    """A constellation line that is drawn while the traveller goes from a to b."""
    length, gap = math.dist(a, b), 24
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (f'<path class="l" style="animation-delay:{start:.2f}s;animation-duration:{end - start:.2f}s" pathLength="1" '
            f'd="M{a[0] + ux * gap:.1f} {a[1] + uy * gap:.1f}L{b[0] - ux * gap:.1f} {b[1] - uy * gap:.1f}" stroke="{color}"/>')


def journey(points):
    """A smooth curve through the points, and how far along it (0 to 1) each point is."""
    pts = [points[0], *points, points[-1]]
    d, lengths = f"M{points[0][0]} {points[0][1]}", [0]
    for p0, p1, p2, p3 in zip(pts, pts[1:], pts[2:], pts[3:]):
        c1 = [p1[i] + (p2[i] - p0[i]) / 6 for i in (0, 1)]
        c2 = [p2[i] - (p3[i] - p1[i]) / 6 for i in (0, 1)]
        d += f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]} {p2[1]}"
        curve = [[(1-u)**3*p1[i] + 3*(1-u)**2*u*c1[i] + 3*(1-u)*u*u*c2[i] + u**3*p2[i] for i in (0, 1)] for u in (k / 60 for k in range(61))]
        lengths.append(lengths[-1] + sum(math.dist(a, b) for a, b in zip(curve, curve[1:])))
    return d, [x / lengths[-1] for x in lengths]


def planet(x, y, r, moon):
    BOXES.append((x - r * 2.2, y - r * 1.5, x + r * 2.2, y + r * 1.5))
    ring = f'cx="{x}" cy="{y}" rx="{r*1.95:.1f}" ry="{r*.55:.1f}" fill="none" stroke="url(#ring)" stroke-width="{r*.24:.1f}"'
    return (f'<g transform="rotate(-20 {x} {y})"><circle cx="{x}" cy="{y}" r="{r*2.6:.0f}" fill="url(#apps)" opacity=".35"/><g class="o2"><circle class="o" r="{r*.2:.1f}" fill="{moon}"/></g><ellipse {ring}/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#planet)"/>'
            f'<path d="M{x - r*1.95:.1f} {y}A{r*1.95:.1f} {r*.55:.1f} 0 0 0 {x + r*1.95:.1f} {y}" fill="none" stroke="url(#ring)" stroke-width="{r*.24:.1f}"/>'
            f'<g class="o1"><circle class="o" r="{r*.2:.1f}" fill="{moon}"/></g></g>')


def astronaut(scale):
    suit, shade, edge = "#f7f9ff", "#c9d3f2", "#2b3570"
    limb = lambda d, w: f'<path d="{d}" stroke="{edge}" stroke-width="{w + 3}"/><path d="{d}" stroke="{suit}" stroke-width="{w}"/>'
    return (f'<g transform="scale({scale})"><g class="f"><rect x="-15" y="-8" width="30" height="27" rx="7" fill="{shade}" stroke="{edge}" stroke-width="1.5"/>'
            f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">{limb("M-5 18L-9 29L-6 38", 8)}{limb("M6 18L13 27L20 31", 8)}'
            f'<g class="h" style="transform-origin:9px 0px">{limb("M9 0L20 -7L25 -18", 7)}</g>{limb("M-9 0L-19 5L-25 1", 7)}</g>'
            f'<rect x="-11" y="-7" width="22" height="28" rx="9" fill="{suit}" stroke="{edge}" stroke-width="1.5"/>'
            f'<rect x="-6" y="4" width="12" height="7" rx="2" fill="{shade}"/><circle cx="-2.5" cy="7.5" r="1.6" fill="#c08cff"/><circle cx="2.5" cy="7.5" r="1.6" fill="#6cc0ff"/>'
            f'<circle cy="-18" r="14" fill="{suit}" stroke="{edge}" stroke-width="1.5"/><rect x="-9" y="-25" width="20" height="14" rx="7" fill="url(#visor)" stroke="{edge}"/>'
            f'<path d="M-4 -21.500Q-1 -23 3 -22.500" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" opacity=".85"/></g></g>')


def draw(L, t):
    w, h = L["w"], L["h"]
    rnd = random.Random(1337)
    px, py = L["pole"]
    places = {p[0]: p[1:3] for p in [*L["apps"], *L["c"], L["security"]]}
    route, along = journey([places.get(p, p) if isinstance(p, str) else p for p in L["route"]])
    arrive = {}
    for stop, part in zip(L["route"], along):
        arrive.setdefault(stop, []).append(part * TRAVEL)
    end = TRAVEL / LOOP * 100
    qx, qy, qr = L["planet"]
    # the moon passes in front of the planet on the first half of its orbit, behind it on the second
    orbit = f"M{qx - qr*2.5:.1f} {qy}A{qr*2.5:.1f} {qr*.95:.1f} 0 0 0 {qx + qr*2.5:.1f} {qy}A{qr*2.5:.1f} {qr*.95:.1f} 0 0 0 {qx - qr*2.5:.1f} {qy}"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="Viora. A constellation shaped like a V: Cloud, DevOps, CI/CD, AI, Linux and Networks, meeting at Cybersecurity, with Web, Backend, Data, Identity, Automation and Open source around it">',
         f'<style>.l{{fill:none;stroke-width:2;stroke-dasharray:1;animation:d 1s linear backwards}}'
         f'.p{{animation:p {LOOP}s ease-out infinite}}.k{{animation:k 4s ease-in-out infinite alternate}}.f{{animation:f 7s ease-in-out infinite alternate}}'
         f'.a{{offset-path:path("{route}");offset-rotate:0deg;offset-distance:9%;animation:a {LOOP}s linear infinite}}'
         f'.t{{fill:none;stroke-linecap:round;opacity:0;animation:{LOOP}s linear infinite}}'
         '@keyframes d{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes p{0%,9%{transform:scale(1)}2%{transform:scale(1.7)}}'
         '@keyframes k{to{opacity:.15}}@keyframes f{from{transform:rotate(-16deg)}to{transform:rotate(20deg)}}'
         f'@keyframes a{{0%{{offset-distance:0%;opacity:0}}3%{{opacity:1}}{end}%{{offset-distance:100%;opacity:1}}{end + .1}%,100%{{offset-distance:100%;opacity:0}}}}'
         + "".join(f'.t{n}{{animation-name:t{n}}}@keyframes t{n}{{0%{{stroke-dashoffset:{n};opacity:{o}}}{end}%{{stroke-dashoffset:{n - 1000};opacity:{o}}}{end + .1}%,100%{{opacity:0}}}}'
                   for n, _, o in TRAIL) +
         '.n{animation:n 16s ease-in-out infinite alternate}@keyframes n{from{transform:translate(-45px,18px)}to{transform:translate(45px,-18px)}}'
         '.w{animation:w 5s ease-in-out infinite alternate}@keyframes w{from{transform:translateY(-5px);opacity:.72}to{transform:translateY(5px);opacity:1}}'
         '.h{animation:h .7s ease-in-out infinite alternate}@keyframes h{from{transform:rotate(-14deg)}to{transform:rotate(24deg)}}'
         f'.m{{opacity:0;animation:m {LOOP}s linear infinite}}@keyframes m{{0%{{transform:translate(0,0);opacity:0}}1%{{opacity:1}}5%{{transform:translate(-190px,95px);opacity:0}}100%{{transform:translate(-190px,95px);opacity:0}}}}'
         '.r{fill:none;opacity:0;stroke-width:1.6;animation:r 5s ease-out infinite}@keyframes r{0%{transform:scale(.3);opacity:.8}70%,100%{transform:scale(1);opacity:0}}'
         f'.e{{fill:none;opacity:0;stroke-width:4;stroke-linecap:round;stroke-dasharray:30 2000;animation:e 3.2s ease-in {TRAVEL}s infinite}}'
         '@keyframes e{0%{stroke-dashoffset:30;opacity:0}10%,90%{opacity:.95}100%{stroke-dashoffset:-970;opacity:0}}'
         f'.o{{offset-path:path("{orbit}");offset-rotate:0deg;offset-distance:12%;animation:o 6s linear infinite}}@keyframes o{{from{{offset-distance:0%}}to{{offset-distance:100%}}}}'
         '.o1{animation:o1 6s steps(1) infinite}@keyframes o1{0%{opacity:1}50%,100%{opacity:0}}.o2{opacity:0;animation:o2 6s steps(1) infinite}@keyframes o2{0%{opacity:0}50%,100%{opacity:1}}'
         '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>',
         f'<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="14"/></clipPath>',
         *(f'<radialGradient id="cloud{i}"><stop stop-color="{c}"/><stop offset=".45" stop-color="{c}" stop-opacity=".55"/>'
           f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, (c, _) in enumerate(t["clouds"])),
         *(f'<radialGradient id="{k}"><stop stop-color="{t[k]}"/><stop offset=".35" stop-color="{t[k]}" stop-opacity=".45"/>'
           f'<stop offset="1" stop-color="{t[k]}" stop-opacity="0"/></radialGradient>' for k in ("security", "apps", "c")),
         '<linearGradient id="planet" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f28cf0"/><stop offset=".55" stop-color="#6a4be0"/><stop offset="1" stop-color="#4aa8f0"/></linearGradient>'
         f'<linearGradient id="meteor"><stop stop-color="{t["ink"]}"/><stop offset="1" stop-color="{t["ink"]}" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="ring"><stop stop-color="#5a8cf5"/><stop offset="1" stop-color="#8fe6ff"/></linearGradient>'
         '<linearGradient id="visor" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#16205c"/><stop offset=".6" stop-color="#5a35b5"/><stop offset="1" stop-color="#6cc0ff"/></linearGradient></defs>',
         f'<g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="{t["sky"]}"/>']
    for i, ((cx, cy, rx, ry, rot), (color, op)) in enumerate(zip(L["band"], t["clouds"])):
        o.append(f'<g class="n" style="animation-delay:-{i * 5}s"><ellipse cx="{cx}" cy="{cy}" rx="{rx * 1.35:.0f}" ry="{ry * 2.1:.0f}" transform="rotate({rot} {cx} {cy})" fill="url(#cloud{i})" opacity="{min(1, op * 1.5):.2f}"/></g>')
    o.append(f'<g fill="none" stroke="{t["grid"]}" stroke-width="1.2">')
    o += [f'<circle cx="{px}" cy="{py}" r="{r}"/>' for r in L["rings"]]
    for a in L["spokes"]:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        o.append(f'<path d="M{px + 300*c:.0f} {py + 300*s:.0f}L{px + 1700*c:.0f} {py + 1700*s:.0f}"/>')
    o.append('</g>')
    sky, o = o, []
    BOXES.clear()

    sec = L["security"]
    first, last = arrive[sec[0]]
    stops = [(sec[0], first)] + [(p[0], arrive[p[0]][0]) for p in reversed(L["c"])]
    down = [(p[0], arrive[p[0]][0]) for p in L["apps"]] + [(sec[0], last)]
    for leg in (stops, down):
        for (m, begin), (n, finish) in zip(leg, leg[1:]):
            o.append(line(places[m], places[n], t["line"], begin, finish))
    for key in ("apps", "c"):
        for name, x, y, r, side in L[key]:
            o.append(star(x, y, r, key, t, arrive[name]))
            dx = 30 if side == "start" else -30
            o.append(text(ROMAN, name, x + dx, y + L["label"] * .32, L["label"], t["ink"], side))
    for names in (L["apps"], L["c"]):
        way = "L".join(f"{x} {y}" for x, y in [*(p[1:3] for p in names), sec[1:3]])
        o.append(f'<path class="e" pathLength="1000" stroke="{t["security"]}" d="M{way}"/>')
    for i in range(2):
        o.append(f'<circle class="r" style="animation-delay:{i * 2.5}s;transform-origin:{sec[1]}px {sec[2]}px" cx="{sec[1]}" cy="{sec[2]}" r="{sec[3] * 7.5:.0f}" stroke="{t["security"]}"/>')
    for i, (word, x, y) in enumerate(L["words"]):
        o.append(f'<g class="w" style="animation-delay:-{i * 1.7:.1f}s"><circle cx="{x - 14}" cy="{y - L["small"] * .32:.1f}" r="3.2" fill="{t["dust"]}"/>'
                 f'{text(ROMAN, word, x, y, L["small"], t["soft"])}</g>')
    for x, y, at in L["meteors"]:
        o.append(f'<path class="m" style="animation-delay:{at}s" d="M{x} {y}l84 -42" stroke="url(#meteor)" stroke-width="2.6" stroke-linecap="round"/>')
    o.append(star(sec[1], sec[2], sec[3], "security", t, arrive[sec[0]], big=True))
    o.append(planet(*L["planet"], t["ink"]))
    lx, ly, anchor = L["sec_label"]
    o.append(text(ROMAN, sec[0], lx + (24 if anchor == "start" else 0), ly, L["label"] * 1.12, t["ink"], anchor))
    o.append(text(DISPLAY, "Viora", *L["name"], t["ink"]))
    for (x, y), s in zip(L["lines"], ["Computer engineering student.", "Free to explore everything."]):
        o.append(text(ROMAN, s, x, y, L["size"], t["soft"]))
    dust = [f'<g fill="{t["dust"]}">']
    for _ in range(L["stars"]):
        x, y, r = rnd.uniform(8, w - 8), rnd.uniform(8, h - 8), rnd.choice([.8, .8, 1.1, 1.1, 1.6, 2.1])
        opacity = rnd.uniform(.3, .85)
        if not any(x1 <= x <= x2 and y1 <= y <= y2 for x1, y1, x2, y2 in BOXES):
            twinkle = f' class="k" style="animation-delay:-{rnd.uniform(0, 8):.1f}s"' if r > 1.5 else ""
            dust.append(f'<circle{twinkle} cx="{x:.0f}" cy="{y:.0f}" r="{r}" opacity="{opacity:.2f}"/>')
    for n, width, _ in TRAIL:
        o.append(f'<path class="t t{n}" pathLength="1000" stroke-dasharray="{n} 2000" stroke-width="{width}" stroke="{t["apps"]}" d="{route}"/>')
    o.append(f'<g class="a">{astronaut(L["traveller"])}</g>')
    o = sky + dust + ["</g>"] + o
    o.append(f'</g><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="13" fill="none" stroke="{t["edge"]}" stroke-width="2"/></svg>')
    return "".join(o)


for theme, t in THEMES.items():
    for suffix, layout in (("", WIDE), ("-mobile", TALL)):
        (OUT / f"sky-{theme}{suffix}.svg").write_text(draw(layout, t), encoding="utf-8", newline="\n")
