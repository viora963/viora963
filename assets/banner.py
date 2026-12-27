"""Draws the profile banner: python assets/banner.py (needs fonttools and the Segoe UI Variable font from Windows).

One cloud of 3D points rebuilds itself into a different object for each field. Every frame is worked out here
(shape, rotation, perspective, and what each object does) and stored as path data, which the browser then plays and smooths.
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
STEP, CHANGE = 5, 1.4  # seconds per field, of which the change of shape
TOTAL = STEP * len(FIELDS)
POINTS, BRIGHT = 330, 90  # points in the cloud, and how many of them are white
SWING = 34  # degrees each object turns to either side
BACK, INK, MUTED, ACCENT, THREAT = "#0a101d", "#f3f6fb", "#8d9ab1", "#7fb5ff", "#ff7d7d"
TAU = 2 * math.pi


def font(opsz, wght):
    f = TTFont("C:/Windows/Fonts/SegUIVar.ttf")
    for table in ("GPOS", "GSUB", "GDEF"):  # only the shapes are needed
        if table in f:
            del f[table]
    return instantiateVariableFont(f, {"opsz": opsz, "wght": wght})


DISPLAY, TEXT = font(36, 600), font(14, 400)


def num(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def width(f, s, size):
    cmap = f.getBestCmap()
    return sum(f["hmtx"][cmap[ord(c)]][0] for c in s) * size / f["head"].unitsPerEm


def outline(f, s, x, y, size, track=0):
    glyphs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=num)
    for c in s:
        glyphs[cmap[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += f["hmtx"][cmap[ord(c)]][0] * k + track
    return pen.getCommands()


# ---------- the seven objects: (ordinary points, bright points, lines), all inside a sphere of radius about 1 ----------
rnd = random.Random(1337)


def along(line, n, spread=0.):
    """n evenly spaced points on a line through 3D points, scattered by spread."""
    lengths = [math.dist(a, b) for a, b in zip(line, line[1:])]
    out = []
    for i in range(n):
        left = (i + .5) / n * sum(lengths)
        for (a, b), size in zip(zip(line, line[1:]), lengths):
            if left <= size:
                break
            left -= size
        out.append(tuple(p + (q - p) * min(1, left / size) + rnd.uniform(-spread, spread) for p, q in zip(a, b)))
    return out


def ball(n, r, c=(0, 0, 0)):
    out = []
    for i in range(n):
        y, a = 1 - 2 * (i + .5) / n, i * 2.399963
        s = math.sqrt(1 - y * y)
        out.append((c[0] + r * s * math.cos(a), c[1] + r * y, c[2] + r * s * math.sin(a)))
    return out


def tube(center, n, r):
    """Points on the skin of a tube that follows center(t), t from 0 to 1."""
    out = []
    for i in range(n):
        t, a = (i + .5) / n, i * 2.399963
        p, q = center(t), center(t + .002)
        size = math.hypot(q[0] - p[0], q[1] - p[1])
        nx, ny = -(q[1] - p[1]) / size, (q[0] - p[0]) / size
        out.append((p[0] + nx * r * math.cos(a), p[1] + ny * r * math.cos(a), p[2] + r * math.sin(a)))
    return out


def shield():
    half = lambda y: .8 if y > .1 else .8 * max(0, 1 - ((.1 - y) / 1.12) ** 2.1)
    side = [(half(y), y, 0) for y in [.72 - i * 1.74 / 26 for i in range(27)]]
    edge = [(0, .95, 0), (.4, .84, 0), *side, *[(-x, y, z) for x, y, z in side[::-1]], (-.4, .84, 0), (0, .95, 0)]
    body = []
    while len(body) < POINTS - BRIGHT - 110:
        x, y = rnd.uniform(-.8, .8), rnd.uniform(-1, .8)
        if abs(x) < half(y) * .94:
            body.append((x, y, .3 * (1 - (x / .8) ** 2) * (1 - y * y * .6)))
    check = [(-.34, -.02, .34), (-.08, -.28, .34), (.38, .32, .34)]
    return along(edge, 110) + body, along(check, BRIGHT, .035), [edge, check]


def cloud():
    parts = [(-.62, -.16, 0, .36), (-.12, .14, 0, .55), (.52, -.06, 0, .44)]
    floor = -.5
    inside = lambda p: any(math.dist(p, c[:3]) < c[3] - .01 for c in parts)
    skin = []
    for x, y, z, r in parts:
        skin += [p for p in ball(260, r, (x, y, z)) if p[1] > floor and not inside(p)]
    rnd.shuffle(skin)
    edge = []
    for i in range(73):
        a = i / 72 * TAU
        far = max(k / 200 * 1.4 for k in range(200) if inside((k / 200 * 1.4 * math.cos(a), -.2 + k / 200 * 1.4 * math.sin(a), 0)) and -.2 + k / 200 * 1.4 * math.sin(a) > floor)
        edge.append((far * math.cos(a), -.2 + far * math.sin(a), 0))
    base = [(rnd.uniform(-.85, .85), floor, rnd.uniform(-.25, .25)) for _ in range(40)]
    # three machines connected to it
    ends = [(-.62, -1), (0, -1), (.62, -1)]
    cables = [[(x * .5, floor, 0), (x * .5, -.72, 0), (x, -.72, 0), (x, y + .1, 0)] for x, y in ends]
    drops = [ball(12, .09, (x, y, 0)) for x, y in ends]
    lines = [edge] + cables
    return (base + skin)[:POINTS - BRIGHT], along(edge, BRIGHT - 36) + sum(drops, []), lines


def loop():
    def center(t):
        a = t * TAU
        d = 1 + math.sin(a) ** 2
        return 1.22 * math.cos(a) / d, 1.65 * math.sin(a) * math.cos(a) / d, .24 * math.sin(a)
    line = [center(i / 72) for i in range(73)]
    return tube(center, POINTS - BRIGHT, .15), along(line, BRIGHT), [line]


def pipeline():
    lines, body, bright = [], [], []
    for turn in (0, math.pi):
        center = lambda t, turn=turn: (.78 * math.cos(turn + .35 - t * 2.5), .78 * math.sin(turn + .35 - t * 2.5), 0)
        body += tube(center, (POINTS - BRIGHT) // 2, .11)
        a = turn + .35 - 2.5
        tip = lambda r, b: (r * math.cos(a + b), r * math.sin(a + b), 0)
        head = [tip(1.07, .02), tip(.78, -.42), tip(.49, .02), tip(1.07, .02)]
        lines += [[center(i / 30) for i in range(31)], head]
        for _ in range(BRIGHT // 2):
            u, v = sorted((rnd.random(), rnd.random()))
            bright.append(tuple(p * u + q * (v - u) + r * (1 - v) for p, q, r in zip(*head[:3])))
    return body, bright, lines


def brain():
    layers = [[(x, (i - (n - 1) / 2) * .43, .3 * math.sin(i * 2.1 + x * 4)) for i in range(n)] for x, n in ((-1.05, 3), (-.36, 5), (.34, 5), (1.02, 2))]
    nodes = [p for layer in layers for p in layer]
    lines = [[a, b] for one, two in zip(layers, layers[1:]) for a in one for b in two]
    each = (POINTS - BRIGHT) // len(nodes)
    return sum((ball(each, .1, p) for p in nodes), []), sum((ball(BRIGHT // len(nodes), .035, p) for p in nodes), []), lines


def terminal():
    x, y = 1.08, .74
    frame = [(-x, y, 0), (x, y, 0), (x, -y, 0), (-x, -y, 0), (-x, y, 0)]
    bar = [(-x, y - .24, 0), (x, y - .24, 0)]
    prompt, cursor = [(-.72, .2, .06), (-.4, -.06, .06), (-.72, -.32, .06)], [(-.24, -.34, .06), (.22, -.34, .06)]
    deep = [(a, b, -.16) for a, b, _ in frame]
    body = along(frame, 92) + along(deep, 70) + along(bar, 34)
    body += [(-x + .13 + i * .13 + dx, y - .12 + dy, .02) for i in range(3) for dx, dy in ((0, 0), (.03, 0), (0, .03), (-.03, 0), (0, -.03))]
    body += [(rnd.uniform(-x, x), rnd.uniform(-y, y - .24), -.16) for _ in range(POINTS - BRIGHT - len(body))]
    return body, along(prompt, 56, .025) + along(cursor, BRIGHT - 56, .02), [frame, bar, prompt, cursor]


def globe():
    hubs = [(20, -60), (48, -20), (5, -12), (35, 30), (-20, 24), (12, 62), (-35, -40), (60, 60), (-8, 100), (40, 120)]
    at = lambda lat, lon, r=.98: (r * math.cos(math.radians(lat)) * math.sin(math.radians(lon)), r * math.sin(math.radians(lat)), r * math.cos(math.radians(lat)) * math.cos(math.radians(lon)))
    lines = []
    for i, j in ((0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5), (6, 2), (3, 7), (5, 8), (7, 9), (6, 4)):
        a, b, line = at(*hubs[i]), at(*hubs[j]), []
        for k in range(13):
            p = [u + (v - u) * k / 12 for u, v in zip(a, b)]
            size = math.sqrt(sum(c * c for c in p))
            line.append(tuple(c / size * (.98 + .2 * math.sin(k / 12 * math.pi)) for c in p))
        lines.append(line)
    return ball(POINTS - BRIGHT, .98), sum((ball(BRIGHT // len(hubs), .045, at(*h)) for h in hubs), []), lines


OBJECTS = [shield(), cloud(), loop(), pipeline(), brain(), terminal(), globe()]


def fill(points, n):
    """Exactly n points, sorted from left to right so that a change of shape does not cross the whole picture."""
    points = list(points)
    points = (points * (n // len(points) + 1))[:n] if len(points) < n else points[:n]
    points.sort()
    return [p for i in range(0, n, 15) for p in sorted(points[i:i + 15], key=lambda p: p[1])]


PLAIN, WHITE = [fill(o[0], POINTS - BRIGHT) for o in OBJECTS], [fill(o[1], BRIGHT) for o in OBJECTS]


def turned(p, angle):
    a, tilt = math.radians(angle), math.radians(9)
    x, y, z = p[0] * math.cos(a) + p[2] * math.sin(a), p[1], p[2] * math.cos(a) - p[0] * math.sin(a)
    return x, y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)


def swing(second):
    """The angle of an object, `second` seconds after its field came into focus (it lives on during the next change)."""
    return -SWING + 2 * SWING * second / (STEP + CHANGE)


def pose(k, p, since):
    """Where a point of object k is, `since` seconds after its field came into focus."""
    if FIELDS[k] == "CI/CD":  # the pipeline keeps running
        a = -since * .8
        p = p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a), p[2]
    return turned(p, -60 + 32 * since if FIELDS[k] == "Networks" else swing(since))


def ease(t):
    t = max(0, min(1, t))
    return t * t * t * (t * (6 * t - 15) + 10)


# more frames while the shape changes, fewer while it only turns
OFFSETS = [CHANGE * i / 14 for i in range(14)] + [CHANGE + (STEP - CHANGE) * i / 7 for i in range(7)]
TIMES = [k * STEP + t for k in range(len(FIELDS)) for t in OFFSETS] + [TOTAL]
STILL = OFFSETS.index(CHANGE) + 3


class Banner:
    def __init__(self, L, moving):
        self.L, self.moving = L, moving

    def animate(self, attribute, pairs, dur=TOTAL, extra=""):
        if not self.moving:
            return ""
        times = ";".join(f"{t / dur:.4f}".rstrip("0").rstrip(".") or "0" for t, _ in pairs)
        return f'<animate attributeName="{attribute}" values="{";".join(str(v) for _, v in pairs)}" keyTimes="{times}" dur="{dur}s" repeatCount="indefinite" {extra}/>'

    def project(self, p):
        cx, cy, r = self.L["object"]
        k = 4.4 / (4.4 - p[2])
        return cx + p[0] * r * k, cy - p[1] * r * k, p[2]

    def cloud(self, sets, color, small, large):
        """The points as one path per frame: small squares, larger when they are nearer. Units are half pixels."""
        noise = random.Random(5)
        quirks = [(noise.uniform(0, .38), [noise.gauss(0, .5) for _ in range(3)]) for _ in sets[0]]
        def frame(time):
            k = min(int(time // STEP), len(FIELDS) - 1) if time < TOTAL else 0
            since = time - k * STEP if time < TOTAL else 0
            old, new = sets[k - 1], sets[k]
            d, px, py = "", 0, 0
            for a, b, (late, push) in zip(old, new, quirks):
                e = ease((since / CHANGE - late) / .62)
                spin = TAU * ease(since / CHANGE)  # one full turn of the vortex
                p = [u + (v - u) * e + w * math.sin(e * math.pi) for u, v, w in zip(pose(k - 1, a, STEP + since), pose(k, b, since), push)]
                p = [p[0] * math.cos(spin) + p[2] * math.sin(spin), p[1], p[2] * math.cos(spin) - p[0] * math.sin(spin)]
                x, y, z = self.project(p)
                s = max(1, round(small + (large - small) * (z + 1) / 2))
                x, y = round(2 * x - s / 2), round(2 * y - s / 2)
                d += f"m{x - px} {y - py}h{s}v{s}h-{s}".replace(" -", "-")
                px, py = x, y + s
            return "M0 0" + d
        return (f'<path transform="scale(.5)" d="{frame(TIMES[STILL])}" fill="{color}">'
                + self.animate("d", [(t, frame(t)) for t in TIMES]) + "</path>")

    def lines(self, k):
        """The object's outline: it appears once the points have arrived, and signals run along it."""
        def frame(since):
            return "".join("M" + "L".join(f"{num(x)} {num(y)}" for x, y, _ in (self.project(pose(k, p, since)) for p in line)) for line in OBJECTS[k][2])
        start = k * STEP
        moments = [CHANGE * .9 + (STEP - CHANGE * .9) * i / 9 for i in range(10)]
        pairs = [(start + m, frame(m)) for m in moments]
        pairs = [(0, pairs[0][1]), *pairs] + ([(TOTAL, pairs[-1][1])] if pairs[-1][0] < TOTAL else [])
        on = [(0, 0), (start + CHANGE * .95, 0), (start + CHANGE + .45, 1), (start + STEP - .35, 1), (start + STEP - .05, 0)]
        on += [(TOTAL, 0)]
        move, base = self.animate("d", pairs), frame(OFFSETS[STILL])
        many = len(OBJECTS[k][2]) > 20
        flow = f'<animate attributeName="stroke-dashoffset" values="{96 if many else 64};0" dur="{2.4 if many else 1.5}s" repeatCount="indefinite"/>' if self.moving else ""
        return (f'<g opacity="{1 if k == 0 and not self.moving else 0}">{self.animate("opacity", on)}'
                f'<path d="{base}" stroke="{ACCENT}" stroke-width="{.8 if many else 1.4}" opacity="{.45 if many else .7}">{move}</path>'
                f'<path d="{base}" stroke="{INK}" stroke-width="{1.2 if many else 2}" stroke-linecap="round" stroke-dasharray="{"6 90" if many else "10 54"}" opacity=".9">{move}{flow}</path>{self.action(k) if self.moving else ""}</g>')

    # ---------- what each object does while it is shown ----------
    def track(self, k, shape, begin, end, frames, style, upright=False):
        """A path whose 3D points are shape(progress), shown from second `begin` to `end` of the field's turn.
        `upright` keeps it from running round with the CI/CD arrows."""
        def flat(u):
            since = begin + (end - begin) * u
            return "M" + "L".join(f"{num(x)} {num(y)}" for x, y, _ in (self.project(turned(p, swing(since)) if upright else pose(k, p, since)) for p in shape(u)))
        at = k * STEP
        pairs = [(at + begin + (end - begin) * i / frames, flat(i / frames)) for i in range(frames + 1)]
        pairs = [(0, pairs[0][1]), *pairs, (TOTAL, pairs[-1][1])]
        see = [(0, 0), (at + begin, 0), (at + begin + .08, 1), (at + end - .08, 1), (at + end, 0), (TOTAL, 0)]
        return f'<path opacity="0" d="{flat(0)}" stroke-linecap="round" stroke-linejoin="round" {style}>{self.animate("d", pairs)}{self.animate("opacity", see)}</path>'

    def runner(self, k, line, begin, end, color, tail=.12, size=3, frames=16):
        """A light with a tail that runs along a 3D line."""
        lengths = [0]
        for a, b in zip(line, line[1:]):
            lengths.append(lengths[-1] + math.dist(a, b))
        def spot(u):
            want = max(0, min(1, u)) * lengths[-1]
            for i, (a, b) in enumerate(zip(line, line[1:])):
                if want <= lengths[i + 1] or i == len(line) - 2:
                    t = (want - lengths[i]) / ((lengths[i + 1] - lengths[i]) or 1)
                    return tuple(p + (q - p) * t for p, q in zip(a, b))
        comet = lambda length: lambda u: [spot(u * (1 + tail) - length * j / 5) for j in range(6)]
        return (self.track(k, comet(tail), begin, end, frames, f'stroke="{color}" stroke-width="{size * .55:.2f}" stroke-opacity=".55"')
                + self.track(k, comet(tail * .35), begin, end, frames, f'stroke="{color}" stroke-width="{size}"'))

    def flash(self, k, p, second, color, size, slow=.7):
        """A ring that spreads from a 3D point."""
        x, y, _ = self.project(pose(k, p, second))
        at = k * STEP + second
        size *= self.L["object"][2] / 98
        return (f'<circle cx="{num(x)}" cy="{num(y)}" r="2" stroke="{color}" stroke-width="1.6" opacity="0">'
                + self.animate("r", [(0, 2), (at, 2), (at + slow, num(size)), (TOTAL, num(size))])
                + self.animate("opacity", [(0, 0), (at - .01, 0), (at, 1), (at + slow, 0), (TOTAL, 0)]) + "</circle>")

    def action(self, k):
        name, lines = FIELDS[k], OBJECTS[k][2]
        if name == "Cybersecurity":
            edge = lines[0]
            def half(y):
                return max([abs(a[0] + (b[0] - a[0]) * (y - a[1]) / ((b[1] - a[1]) or 1)) for a, b in zip(edge, edge[1:]) if min(a[1], b[1]) <= y <= max(a[1], b[1])] or [0])
            def scan(u):
                y = .82 - 1.7 * (1 - abs(2 * u - 1))
                return [(half(y) * x, y, .3 * (1 - x * x)) for x in (-1, -.6, -.2, .2, .6, 1)]
            out = self.track(k, scan, 1.6, 4.7, 20, f'stroke="{INK}" stroke-width="1.6"')
            for (x, y), (fx, fy), t in (((.8, .4), (2.3, 1.05), 1.7), ((-.78, -.1), (-2.4, -.5), 2.6), ((.6, -.52), (2.2, -.75), 3.5)):
                out += self.runner(k, [(fx, fy, .3), (x, y, 0)], t, t + .6, THREAT, .3, 3, 8) + self.flash(k, (x, y, 0), t + .56, THREAT, 15) + self.flash(k, (x, y, 0), t + .6, INK, 34, .9)
            return out
        if name == "Cloud":
            return "".join(self.runner(k, cable if up else cable[::-1], t, t + .9, INK, .3, 3, 9)
                           for i, cable in enumerate(lines[1:]) for up, t in ((0, 1.7 + i * .3), (1, 2.7 + i * .3), (0, 3.7 + i * .15)))
        if name == "DevOps":
            line = lines[0]
            again = line + line[1:]
            return self.runner(k, again, 1.6, 4.8, INK, .1, 4, 36) + self.runner(k, line[36:] + line[1:] + line[1:37], 1.6, 4.8, ACCENT, .1, 4, 36)
        if name == "CI/CD":  # four stages pass one after another
            stages = [(.78 * math.cos(a), .78 * math.sin(a), 0) for a in (2.6, 1.2, -.5, -1.9)]
            out = "".join(self.flash(k, p, 1.7 + i * .7, INK, 26, .8) for i, p in enumerate(stages))
            out += self.track(k, lambda u: [(lambda a: (.42 * math.cos(a), .42 * math.sin(a), 0))(1.57 - TAU * min(1, u * 1.42) * j / 24) for j in range(25)], 1.7, 4.95, 20, f'stroke="{ACCENT}" stroke-width="2"', True)
            check = [(-.18, .0, 0), (-.05, -.15, 0), (.2, .17, 0)]
            def tick(u):
                u = min(1, u * 3)
                one, two = min(1, u * 2.5), max(0, (u - .4) / .6)
                mid = tuple(p + (q - p) * one for p, q in zip(check[0], check[1]))
                return [check[0], mid, tuple(p + (q - p) * two for p, q in zip(mid, check[2]))]
            return out + self.track(k, tick, 3.9, 4.95, 9, f'stroke="{INK}" stroke-width="3"', True)
        if name == "AI":  # the signal crosses the network one layer at a time
            out, first = "", {}
            for a, b in lines:
                first.setdefault(a[0], []).append((a, b))
            for lap in (0, 1):
                for i, group in enumerate(first.values()):
                    t = 1.6 + lap * 1.6 + i * .45
                    for a, b in random.Random(i + lap * 9).sample(group, 6):
                        out += self.track(k, lambda u, a=a, b=b: [tuple(p + (q - p) * v for p, q in zip(a, b)) for v in (max(0, u * 1.3 - .3), min(1, u * 1.3))], t, t + .5, 5, f'stroke="{INK}" stroke-width="2"')
                    for p in {b for _, b in group}:
                        out += self.flash(k, p, t + .45, ACCENT if i < 2 else INK, 15, .6)
            return out
        if name == "Linux":  # output appears line by line
            out = ""
            for i, words in enumerate((((-.18, .1), (.16, .62)), ((-.18, .28), (.34, .5), (.56, .9)), ((-.18, .02), (.08, .44)), ((-.18, .4), (.46, .8)))):
                t = 1.6 + i * .62
                for j, (a, b) in enumerate(words):
                    y, begin = .33 - i * .15, t + j * .18
                    out += self.track(k, lambda u, a=a, b=b, y=y, n=(4.95 - begin): [(a, y, .06), (a + (b - a) * min(1, u * n / .3), y, .06)], begin, 4.95, 16, f'stroke="{INK if j == 0 else ACCENT}" stroke-width="2.4"')
            return out
        out = ""  # Networks: traffic on every route
        for i, line in enumerate(lines):
            t = 1.6 + (i * .37) % 2.2
            out += self.runner(k, line if i % 2 else line[::-1], t, t + 1, INK, .35, 2.8, 8) + self.flash(k, (line if i % 2 else line[::-1])[-1], t + .92, ACCENT, 14)
        return out

    def draw(self):
        L, dice = self.L, random.Random(7)
        w, h, (cx, cy, r) = L["w"], L["h"], L["object"]
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Viora, computer engineering student. {", ".join(FIELDS)}">',
             f'<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="10"/></clipPath><clipPath id="line"><rect y="{L["name"][1] - L["name"][2]}" width="{w}" height="{L["name"][2] * 1.25:.0f}"/></clipPath>'
             f'<radialGradient id="glow"><stop stop-color="#3f7fe0" stop-opacity=".34"/><stop offset=".5" stop-color="#2f62b8" stop-opacity=".13"/><stop offset="1" stop-color="#2f62b8" stop-opacity="0"/></radialGradient>'
             f'<linearGradient id="sky" x1="0" y1="0" x2="1" y2="0"><stop stop-color="{BACK}"/><stop offset="1" stop-color="#0e1a30"/></linearGradient>']
        if L["horizon"]:
            hx, hy, hr = L["horizon"]
            o.append(f'<radialGradient id="air" gradientUnits="userSpaceOnUse" cx="{hx}" cy="{hy}" r="{hr + 60}"><stop offset="{hr / (hr + 60):.4f}" stop-color="#5b9cf5" stop-opacity=".4"/><stop offset="{(hr + 18) / (hr + 60):.4f}" stop-color="#4f8fea" stop-opacity=".12"/><stop offset="1" stop-color="#4f8fea" stop-opacity="0"/></radialGradient>'
                     f'<linearGradient id="rim" gradientUnits="userSpaceOnUse" x1="{hx - 330}" y1="0" x2="{hx + 330}" y2="0"><stop stop-color="{ACCENT}" stop-opacity="0"/><stop offset=".5" stop-color="#e4efff"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>'
                     + (f'<animateTransform attributeName="gradientTransform" type="translate" values="-150 0;150 0;-150 0" dur="{STEP * 4}s" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1" repeatCount="indefinite"/>' if self.moving else "") + "</linearGradient>")
        o.append(f'</defs><g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="url(#sky)"/>')
        for i in range(L["stars"]):
            x, y, a = dice.randrange(w), dice.randrange(h), dice.uniform(.12, .5)
            dur = round(dice.uniform(4, 9), 1)
            o.append(f'<circle cx="{x}" cy="{y}" r="{dice.choice([.6, .8, 1])}" fill="#cfe0ff" opacity="{a:.2f}">' + (self.animate("opacity", [(0, f"{a:.2f}"), (dur / 2, .05), (dur, f"{a:.2f}")], dur) if i % 3 == 0 else "") + "</circle>")
        if L["horizon"]:
            o.append(f'<circle cx="{hx}" cy="{hy}" r="{hr + 60}" fill="url(#air)"/><circle cx="{hx}" cy="{hy}" r="{hr}" fill="#0a1222" stroke="url(#rim)" stroke-width="1.6"/>')
        # the glow swells each time the cloud rebuilds itself
        beat = [(0, r * 1.5), (CHANGE * .6, r * 2.1), (CHANGE * 1.6, r * 1.65), (STEP, r * 1.5)]
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r * 1.65:.0f}" fill="url(#glow)">{self.animate("r", [(t, round(v)) for t, v in beat], STEP)}</circle>')
        if self.moving:
            o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{r * .4:.0f}" ry="{r * .4:.0f}" stroke="{ACCENT}" opacity="0">' + self.animate("rx", [(0, round(r * .4)), (CHANGE * 1.3, round(r * 2.4)), (STEP, round(r * 2.4))], STEP)
                     + self.animate("ry", [(0, round(r * .4)), (CHANGE * 1.3, round(r * 2.4)), (STEP, round(r * 2.4))], STEP) + self.animate("opacity", [(0, 0), (.25, .5), (CHANGE * 1.3, 0), (STEP, 0)], STEP) + "</ellipse>")
        if self.moving:
            rays = "".join(f"M{num(cx + math.cos(a) * r * q)} {num(cy + math.sin(a) * r * q)}L{num(cx + math.cos(a) * r * 4)} {num(cy + math.sin(a) * r * 4)}"
                           for a, q in ((i / 40 * TAU + dice.uniform(-.06, .06), dice.uniform(1, 1.5)) for i in range(40)))
            o.append(f'<path d="{rays}" stroke="#cfe2ff" stroke-width="1" stroke-linecap="round" stroke-dasharray="26 900" stroke-dashoffset="26" opacity=".4">{self.animate("stroke-dashoffset", [(0, 26), (.15, 26), (CHANGE * 1.1, -320), (STEP, -320)], STEP)}</path>')
        o.append(self.cloud(PLAIN, ACCENT, *L["dots"]))
        o += [self.lines(k) for k in (range(len(FIELDS)) if self.moving else [0])]
        o.append(self.cloud(WHITE, INK, *L["dots"]))
        # words
        x, y, size = L["name"]
        once = 'calcMode="spline" keySplines=".2 .7 .2 1" fill="freeze"'
        rise = f'<animateTransform attributeName="transform" type="translate" values="0 {size};0 0" keyTimes="0;1" dur="1.1s" {once}/>' if self.moving else ""
        o.append(f'<g clip-path="url(#line)"><path d="{outline(DISPLAY, "Viora", x, y, size, -size * .02)}" fill="{INK}">{rise}</path></g>')
        x, y, size = L["role"]
        show = '<animate attributeName="opacity" values="0;0;1" keyTimes="0;.45;1" dur="1.4s" fill="freeze"/>' if self.moving else ""
        o.append(f'<path d="{outline(TEXT, "Computer engineering student", x, y, size)}" fill="#c3cde0">{show}</path>')
        size, last = L["field"], len(FIELDS) - 1
        for i, (name, (x, y)) in enumerate(zip(FIELDS, self.row())):
            s, e, wide = i * STEP, (i + 1) * STEP, width(TEXT, name, size)
            on = [(0, INK if i == 0 else MUTED)] + ([(s, MUTED), (s + .4, INK)] if i else []) + ([(e, INK), (e + .4, MUTED), (TOTAL, MUTED)] if i < last else [(TOTAL, INK)])
            o.append(f'<path d="{outline(TEXT, name, x, y, size)}" fill="{INK if i == 0 else MUTED}">{self.animate("fill", on)}</path>')
            # a line under the name fills up while its object is shown
            grow = [(0, 0)] + ([(s, 0)] if i else []) + [(e, num(wide))] + ([(e + .01, num(wide)), (TOTAL, num(wide))] if i < last else [])
            see = ([(0, 1)] if i == 0 else [(0, 0), (s, 0), (s + .05, 1)]) + ([(e, 1), (e + .4, 0), (TOTAL, 0)] if i < last else [(TOTAL, 1)])
            o.append(f'<g opacity="{1 if i == 0 else 0}">{self.animate("opacity", see)}<rect x="{num(x)}" y="{num(y + size * .62)}" width="{num(wide)}" height="2" rx="1" fill="#2a3a59"/>'
                     f'<rect x="{num(x)}" y="{num(y + size * .62)}" width="{num(wide)}" height="2" rx="1" fill="{ACCENT}">{self.animate("width", grow)}</rect></g>')
        o.append(f'</g><rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="9.500" stroke="#22304c"/></svg>')
        return "".join(o)

    def row(self):
        L, places = self.L, []
        for (x, y), names in zip(L["rows"], L["split"]):
            for name in names:
                places.append((x, y))
                x += width(TEXT, name, L["field"]) + L["space"]
        return places


WIDE = dict(w=1200, h=270, object=(940, 121, 98), dots=(2.6, 6.8), stars=60, horizon=(940, 1150, 908),
            name=(56, 118, 88), role=(60, 156, 23), field=19, space=24, rows=[(60, 216)], split=[FIELDS])
NARROW = dict(w=640, h=270, object=(492, 92, 68), dots=(2, 5.2), stars=36, horizon=None,
              name=(28, 82, 72), role=(31, 114, 21), field=22, space=24, rows=[(31, 194), (31, 236)], split=[FIELDS[:4], FIELDS[4:]])

if __name__ == "__main__":
    for size, layout in (("", WIDE), ("-small", NARROW)):
        for kind, moving in (("", True), ("-still", False)):
            svg = Banner(layout, moving).draw()
            (OUT / f"banner{size}{kind}.svg").write_text(svg, encoding="utf-8", newline="\n")
            print(f"banner{size}{kind}.svg", len(svg) // 1024, "KB")
