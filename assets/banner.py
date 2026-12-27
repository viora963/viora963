"""Draws the profile banner: python assets/banner.py (needs fonttools and the Segoe UI Variable font from Windows).

A globe turns once every TURN seconds. Its points are projected from real 3D positions, and an arc is a 3D
Bezier curve, so projecting its four control points is enough to draw it exactly.
"""
import math
import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).parent
FIELDS = ["Cybersecurity", "Cloud", "DevOps", "CI/CD", "AI", "Linux", "Networks"]
STEP = 4  # seconds each field is in focus
TURN = STEP * len(FIELDS) * 2  # every field has two points on the globe
FRAMES = 56
TILT = math.radians(12)
BACK, INK, MUTED, ACCENT, DOT = "#0a101d", "#f3f6fb", "#8d9ab1", "#7fb5ff", "#6f93cc"


def font(opsz, wght):
    f = TTFont("C:/Windows/Fonts/SegUIVar.ttf")
    for table in ("GPOS", "GSUB", "GDEF"):  # only the shapes are needed
        if table in f:
            del f[table]
    return instantiateVariableFont(f, {"opsz": opsz, "wght": wght})


DISPLAY, TEXT, STRONG = font(36, 600), font(14, 400), font(14, 600)
num = lambda v: f"{v:.1f}".rstrip("0").rstrip(".").replace("-0", "0" if abs(v) < .05 else "-0")


def width(f, s, size, track=0):
    cmap = f.getBestCmap()
    return sum(f["hmtx"][cmap[ord(c)]][0] for c in s) * size / f["head"].unitsPerEm + track * (len(s) - 1)


def outline(f, s, x, y, size, track=0):
    glyphs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=num)
    for c in s:
        glyphs[cmap[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += f["hmtx"][cmap[ord(c)]][0] * k + track
    return pen.getCommands()


# ---------- three dimensions ----------
def place(lat, lon, r=1):
    a, b = math.radians(lat), math.radians(lon)
    return r * math.cos(a) * math.sin(b), r * math.sin(a), r * math.cos(a) * math.cos(b)


def project(L, p, turn):
    """Turns a point around the globe's axis, tilts it, and returns x, y and depth (1 is nearest)."""
    a = math.radians(turn)
    x, y, z = p[0] * math.cos(a) + p[2] * math.sin(a), p[1], p[2] * math.cos(a) - p[0] * math.sin(a)
    y, z = y * math.cos(TILT) - z * math.sin(TILT), y * math.sin(TILT) + z * math.cos(TILT)
    cx, cy, r = L["globe"]
    return cx + r * x, cy - r * y, z


def arc(p, q, lift):
    mix = lambda t: [a + (b - a) * t for a, b in zip(p, q)]
    def push(v):
        size = math.sqrt(sum(c * c for c in v))
        return [c / size * lift for c in v]
    return p, push(mix(.3)), push(mix(.7)), q


def facing(z):
    return max(0, min(1, (z - .02) / .35))


class Scene:
    def __init__(self, L, moving):
        self.L, self.moving = L, moving

    def animate(self, attribute, values, dur, extra=""):
        return f'<animate attributeName="{attribute}" values="{";".join(values)}" dur="{dur}s" repeatCount="indefinite" {extra}/>' if self.moving else ""

    def timed(self, attribute, pairs, dur=TURN, extra=""):
        """pairs of (second, value), starting at 0 and ending at dur."""
        times = ";".join(f"{t / dur:.4f}".rstrip("0").rstrip(".") or "0" for t, _ in pairs)
        return self.animate(attribute, [str(v) for _, v in pairs], dur, f'keyTimes="{times}" {extra}')

    def turns(self):
        return [k * 360 / FRAMES for k in range(FRAMES + 1)]

    def window(self, start, end, on, off, fade=.35):
        """Seconds start to end at value on, the rest at off."""
        pts = [(0, on if start <= 0 else off)]
        if start > 0:
            pts += [(start, off), (start + fade, on)]
        pts += [(end, on)] + ([(end + fade, off), (TURN, off)] if end + fade < TURN else [(TURN, off)])
        return [p for i, p in enumerate(pts) if i == 0 or p[0] > pts[i - 1][0]]

    def dots(self):
        """Rings of evenly spaced points: moving each one by a single gap and starting over looks like endless turning."""
        out = []
        for lat in range(-15, 90, 5):
            n = max(4, round(72 * math.cos(math.radians(lat))))
            gap = 360 / n
            def frame(shift):
                d = ""
                for k in range(-n // 2, n // 2):
                    x, y, z = project(self.L, place(lat, k * gap), shift)
                    if project(self.L, place(lat, (k + .5) * gap), 0)[2] > 0:
                        d += f"M{num(x)} {num(y)}h0"
                return d
            out.append(f'<path d="{frame(0)}">{self.animate("d", [frame(gap * i / 3) for i in range(4)], round(TURN / n, 3))}</path>')
        return "".join(out)

    def link(self, a, b, lift, start, dur, color, base, width):
        """An arc that turns with the globe, and a signal that runs along it."""
        points = arc(place(*a), place(*b), lift)
        d, seen = [], []
        for turn in self.turns():
            p = [project(self.L, q, turn) for q in points]
            d.append("M{} {}C{} {} {} {} {} {}".format(*(num(v) for q in p for v in q[:2])))
            seen.append(min(facing(p[0][2]), facing(p[3][2])))
        shape = lambda extra, inner="": f'<path d="{d[self.still]}" {extra}>{self.animate("d", d, TURN)}{inner}</path>'
        run = [(0, 16), (start, 16), (start + dur, -100), (TURN, -100)] if start > 0 else [(0, 16), (dur, -100), (TURN, -100)]
        signal = shape(f'pathLength="100" stroke="{color}" stroke-width="{width}" stroke-dasharray="16 200" stroke-dashoffset="-42" stroke-linecap="round"', self.timed("stroke-dashoffset", run))
        return (f'<g opacity="{seen[self.still]:.2f}">{self.animate("opacity", [f"{v:.2f}" for v in seen], TURN)}'
                f'{shape(f"""stroke="{color}" stroke-width="1" opacity="{base}" """)}{signal if self.moving or start == self.first else ""}</g>')

    def point(self, spot, body):
        path = [project(self.L, place(*spot), t) for t in self.turns()]
        x, y, z = path[self.still]
        move = (f'<animateTransform attributeName="transform" type="translate" values="{";".join(f"{num(a)} {num(b)}" for a, b, _ in path)}" dur="{TURN}s" repeatCount="indefinite"/>' if self.moving else "")
        return (f'<g transform="translate({num(x)} {num(y)})" opacity="{facing(z):.2f}">{move}'
                f'{self.animate("opacity", [f"{facing(p[2]):.2f}" for p in path], TURN)}{body}</g>')

    def orbit(self, rx, ry, tilt, dur, begin):
        """A satellite: the far half of its path is drawn before the globe, the near half after it."""
        cx, cy, _ = self.L["globe"]
        halves = []
        for sweep, offset in ((1, 0), (0, dur / 2)):
            d = f"M{-rx if sweep else rx} 0A{rx} {ry} 0 0 1 {rx if sweep else -rx} 0"
            line = f'<path d="{d}" stroke="{ACCENT}" stroke-width="1" opacity=".22"/>'
            if self.moving:
                line += (f'<path d="{d}" pathLength="100" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" stroke-dasharray="9 300" stroke-dashoffset="9" opacity=".9">'
                         f'<animate attributeName="stroke-dashoffset" values="9;-100;-100" keyTimes="0;.545;1" dur="{dur}s" begin="{begin + offset - dur}s" repeatCount="indefinite"/></path>')
            halves.append(f'<g transform="translate({cx} {cy}) rotate({tilt})">{line}</g>')
        return halves

    def draw(self):
        L, rnd = self.L, random.Random(7)
        w, h, (cx, cy, r) = L["w"], L["h"], L["globe"]
        self.still = 2 * FRAMES // TURN  # the frame shown when nothing moves: the first field in focus
        self.first = 3
        gap = 360 / (2 * len(FIELDS))
        lats = [46, 33, 50, 36, 44, 30, 48, 34, 45, 38, 52, 32, 43, 37]
        spots = [(lats[i], -(i + .5) * gap) for i in range(len(lats))]
        orbits = [self.orbit(*o) for o in L["orbits"]]
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Viora, computer engineering student. {", ".join(FIELDS)}">',
             f'<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="10"/></clipPath><clipPath id="line"><rect x="0" y="{L["name"][1] - L["name"][2]}" width="{w}" height="{L["name"][2] * 1.25:.0f}"/></clipPath>'
             f'<radialGradient id="ball" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r}" fx="{cx - r * .45:.0f}" fy="{cy - r * .7:.0f}"><stop stop-color="#22395f"/><stop offset=".55" stop-color="#111d35"/><stop offset="1" stop-color="#0a1120"/></radialGradient>'
             f'<radialGradient id="dot" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r}" fx="{cx - r * .4:.0f}" fy="{cy - r * .6:.0f}"><stop stop-color="#b4d2ff"/><stop offset=".6" stop-color="{DOT}" stop-opacity=".9"/><stop offset="1" stop-color="{DOT}" stop-opacity=".2"/></radialGradient>'
             f'<radialGradient id="air" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r * 1.32:.0f}"><stop offset=".74" stop-color="#4f8fea" stop-opacity=".34"/><stop offset=".84" stop-color="#4f8fea" stop-opacity=".1"/><stop offset="1" stop-color="#4f8fea" stop-opacity="0"/></radialGradient>'
             f'<linearGradient id="rim" gradientUnits="userSpaceOnUse" x1="{cx - r}" y1="{cy - r}" x2="{cx + r * .5:.0f}" y2="{cy}"><stop stop-color="#dcebff"/><stop offset=".55" stop-color="{ACCENT}" stop-opacity=".5"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>'
             + (f'<animateTransform attributeName="gradientTransform" type="rotate" values="-14 {cx} {cy};62 {cx} {cy};-14 {cx} {cy}" dur="{TURN / 2:g}s" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1" repeatCount="indefinite"/>' if self.moving else "") + '</linearGradient>'
             f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{BACK}" stop-opacity="0"/><stop offset="1" stop-color="{BACK}"/></linearGradient>'
             f'<linearGradient id="sky" x1="0" y1="0" x2="1" y2="0"><stop stop-color="{BACK}"/><stop offset="1" stop-color="#0e1a30"/></linearGradient></defs>',
             f'<g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="url(#sky)"/>']
        for i in range(L["stars"]):
            x, y, a = rnd.randrange(w), rnd.randrange(h), rnd.uniform(.12, .5)
            o.append(f'<circle cx="{x}" cy="{y}" r="{rnd.choice([.6, .8, 1])}" fill="#cfe0ff" opacity="{a:.2f}">' + (self.animate("opacity", [f"{a:.2f}", "0.05", f"{a:.2f}"], round(rnd.uniform(4, 9), 1)) if i % 3 == 0 else "") + "</circle>")
        o += [f'<circle cx="{cx}" cy="{cy}" r="{r * 1.32:.0f}" fill="url(#air)"/>', *(a for a, _ in orbits),
              f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#ball)"/><g stroke="url(#dot)" stroke-width="{L["dot"]}" stroke-linecap="round">{self.dots()}</g>',
              f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke="url(#rim)" stroke-width="1.6"/>']
        for i in range(12):  # quiet background traffic
            a = (rnd.uniform(2, 62), i * 30 + rnd.uniform(-9, 9))
            b = (rnd.uniform(2, 62), a[1] + rnd.choice([-1, 1]) * rnd.uniform(28, 48))
            o.append(self.link(a, b, 1.22, rnd.uniform(1, TURN - 4), 2.4, DOT, .3, 1.4))
        for i, spot in enumerate(spots):
            after = spots[(i + 1) % len(spots)]
            o.append(self.link(spot, after, 1.2, i * STEP + STEP - 1, 1.2, ACCENT, .75, 2.6))
        for i, spot in enumerate(spots):
            name, start = FIELDS[i % len(FIELDS)], i * STEP
            lit = self.window(start, start + STEP - .35, 1, 0)
            first = 1 if i == 0 else 0
            size = L["tag"]
            wide = width(STRONG, name, size)
            pulse = "".join(f'<circle r="5" stroke="{INK}" stroke-width="1.2" opacity="0">' + self.animate("r", ["4", "20"], 2, f'begin="-{b}s"') + self.animate("opacity", [".8", "0"], 2, f'begin="-{b}s"') + "</circle>" for b in (0, 1)) if self.moving else ""
            o.append(self.point(spot, f'<circle r="2.6" fill="{ACCENT}"/><g opacity="{first}">{self.timed("opacity", lit)}{pulse}<circle r="4.2" fill="{INK}"/>'
                     f'<path d="M4 -5L16 -20H{26 + wide:.0f}" stroke="{INK}" stroke-width="1" opacity=".7"/><path d="{outline(STRONG, name, 20, -26, size)}" fill="{INK}" stroke="{BACK}" stroke-width="4" stroke-linejoin="round" paint-order="stroke"/></g>'))
        o += [b for _, b in orbits]
        o.append(f'<rect y="{L["fade"][0]}" width="{w}" height="{L["fade"][1] - L["fade"][0]}" fill="url(#fade)"/><rect y="{L["fade"][1]}" width="{w}" height="{h - L["fade"][1]}" fill="{BACK}"/>' if L["fade"] else "")
        # words
        x, y, size = L["name"]
        ease = 'calcMode="spline" keySplines=".2 .7 .2 1" fill="freeze"'
        rise = f'<animateTransform attributeName="transform" type="translate" values="0 {size};0 0" keyTimes="0;1" dur="1.1s" {ease}/>' if self.moving else ""
        show = lambda at: f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{at / (at + .8):.2f};1" dur="{at + .8}s" fill="freeze"/>' if self.moving else ""
        o.append(f'<g clip-path="url(#line)"><path d="{outline(DISPLAY, "Viora", x, y, size, -size * .02)}" fill="{INK}">{rise}</path></g>')
        x, y, size = L["role"]
        o.append(f'<path d="{outline(TEXT, "Computer engineering student", x, y, size)}" fill="#c3cde0">{show(.6)}</path>')
        bars, size = [], L["field"]
        for i, (name, (x, y)) in enumerate(zip(FIELDS, self.row())):
            on = [(0, INK if i == 0 else MUTED)]
            for lap in (0, 1):
                s = (lap * len(FIELDS) + i) * STEP
                on += ([(s, MUTED), (s + .4, INK)] if s else []) + [(s + STEP, INK), (s + STEP + .4, MUTED)]
            on = [p for p in on if p[0] < TURN] + [(TURN, INK if i == len(FIELDS) - 1 else MUTED)]
            o.append(f'<path d="{outline(TEXT, name, x, y, size)}" fill="{INK if i == 0 else MUTED}">{self.timed("fill", on)}</path>')
            bars.append((x, y + size * .62, width(TEXT, name, size)))
        # the marker slides to the field in focus
        stops = []
        for k in range(2 * len(FIELDS)):
            stops += [(k * STEP + (.5 if k else 0), bars[k % len(FIELDS)]), ((k + 1) * STEP, bars[k % len(FIELDS)])]
        stops[-1] = (TURN, stops[-1][1])
        glide = 'calcMode="spline" keySplines="' + ";".join([".5 0 .2 1"] * (len(stops) - 1)) + '"'
        x, y, wide = bars[0]
        o.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(wide)}" height="2" rx="1" fill="{ACCENT}">' + "".join(self.timed(a, [(t, num(b[n])) for t, b in stops], TURN, glide) for n, a in enumerate(("x", "y", "width"))) + "</rect>")
        o.append(f'</g><rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="9.500" stroke="#22304c"/></svg>')
        return "".join(o)

    def row(self):
        L, places = self.L, []
        for (x, y), names in zip(L["rows"], L["split"]):
            for name in names:
                places.append((x, y))
                x += width(TEXT, name, L["field"]) + L["space"]
        return places


WIDE = dict(w=1200, h=270, globe=(960, 316, 246), dot=2.3, stars=60, tag=18, fade=None,
            orbits=[(330, 74, -16, 15, 0), (300, 120, 24, 21, 6)],
            name=(56, 118, 88), role=(60, 156, 23), field=19, space=24, rows=[(60, 216)], split=[FIELDS])
NARROW = dict(w=640, h=270, globe=(470, 206, 158), dot=1.9, stars=36, tag=17, fade=(130, 192),
              orbits=[(205, 48, -16, 15, 0), (188, 78, 24, 21, 6)],
              name=(28, 82, 72), role=(31, 114, 21), field=22, space=24, rows=[(31, 194), (31, 236)], split=[FIELDS[:4], FIELDS[4:]])

if __name__ == "__main__":
    for size, layout in (("", WIDE), ("-small", NARROW)):
        for kind, moving in (("", True), ("-still", False)):
            svg = Scene(layout, moving).draw()
            (OUT / f"banner{size}{kind}.svg").write_text(svg, encoding="utf-8", newline="\n")
            print(f"banner{size}{kind}.svg", len(svg) // 1024, "KB")
