"""Draws the profile banner: python assets/banner.py
Needs fonttools, numpy, pillow and the Sitka fonts from Windows."""
import base64
import io
import math
import random
import sys
from pathlib import Path

import numpy as np
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image

FONTS, OUT = Path("C:/Windows/Fonts"), Path(__file__).parent
LOOP, TRAVEL = 12, 6.6  # seconds: the whole story, and the light's trip from the laptop past every planet
INK, SOFT, SKY, STAR = "#f4f6ff", "#b9c6ee", "#060919", "#c08cff"


TAIL = [(120, 2, .45), (70, 3.4, .5), (32, 5, .75)]  # the tail of the light: length, width, opacity


# ---------- words, as outlines so that they look the same everywhere ----------
def load(name, opsz, wght):
    return instantiateVariableFont(TTFont(FONTS / name), {"opsz": opsz, "wght": wght})


DISPLAY, ROMAN = load("SitkaVF-Italic.ttf", 27.5, 400), load("SitkaVF.ttf", 14, 450)


def width(font, s, size):
    cmap = font.getBestCmap()
    return sum(font["hmtx"][cmap[ord(c)]][0] for c in s) * size / font["head"].unitsPerEm


def outline(font, s, x, y, size, middle=False):
    glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    if middle:
        x -= width(font, s, size) / 2
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for c in s:
        glyphs[cmap[ord(c)]].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += font["hmtx"][cmap[ord(c)]][0] * k
    return pen.getCommands()


def label(s, y, size, fill=INK):
    return f'<path class="b" fill="{fill}" d="{outline(ROMAN, s, 0, y, size, True)}"/>'


# ---------- painted textures ----------
def noise(x, y, period, seed):
    """Smooth random values; x repeats every `period` cells."""
    table = np.random.default_rng(seed).random((512, period))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    at = lambda i, j: table[(yi + j) % 512, (xi + i) % period]
    return (at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fy) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fy


def fbm(x, y, period, seed, octaves=5):
    total = sum(noise(x * 2**o, y * 2**o, period * 2**o, seed + o) * .5**o for o in range(octaves))
    return total / sum(.5**o for o in range(octaves))


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def ramp(v, *stops):
    at, colors = [s[0] for s in stops], [rgb(s[1]) for s in stops]
    return np.stack([np.interp(v, at, [c[i] for c in colors]) for i in range(3)], -1)


def smooth(a, b, v):
    v = np.clip((v - a) / (b - a), 0, 1)
    return v * v * (3 - 2 * v)


def embed(pixels, quality):
    data = io.BytesIO()
    Image.fromarray((np.clip(pixels, 0, 1) * 255).astype("uint8")).save(data, "JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(data.getvalue()).decode()


def surface(kind):
    w, h = 256, 128
    u, v = np.meshgrid(np.arange(w) / w * 4, np.arange(h) / h * 2)
    warp = fbm(u, v * 2, 4, 5)
    n = fbm(u, v * 2 + warp, 4, 40)
    if kind == "Cloud":
        return ramp(fbm(u, v * 5 + warp * 2.2, 4, 7), (.3, "#1d5fc4"), (.47, "#5fb0f5"), (.6, "#ffffff"), (.8, "#cfe6ff"))
    if kind == "DevOps":
        return ramp(n, (.3, "#04424f"), (.48, "#0f8f8f"), (.52, "#5fe0c0"), (.7, "#d8fff0"))
    if kind == "CI/CD":
        return ramp((np.sin((v + warp * .35) * 15) * .5 + .5) * .75 + n * .25, (.1, "#8a2a4a"), (.4, "#e8663c"), (.7, "#ffb45e"), (1, "#fff0c8"))
    if kind == "AI":
        base = ramp(n, (.3, "#2a0f6b"), (.55, "#8a2fd6"), (.75, "#ff6bd0"))
        veins = 1 - smooth(0, .05, np.abs(fbm(u * 2, v * 2, 8, 90, 3) - .5))
        return base + veins[..., None] * rgb("#ffb8f0") * .7
    if kind == "Linux":
        base = ramp(n, (.3, "#1a2030"), (.5, "#59657f"), (.56, "#e8eefc"), (.8, "#ffffff"))
        gold = smooth(.72, .98, np.abs(v - 1))[..., None]
        return base * (1 - gold) + rgb("#ffc933") * gold
    if kind == "Networks":
        base = ramp(n, (.3, "#061a4a"), (.7, "#1450a8"))
        grid = np.maximum(1 - smooth(0, .1, np.abs((u * 3) % 1 - .5) * 1), 1 - smooth(0, .1, np.abs((v * 3) % 1 - .5)))
        return base + grid[..., None] * rgb("#4fe0ff") * .8
    return ramp(fbm(u * 2, v * 4 + warp * 2, 8, 60), (.3, "#5a1fd0"), (.5, "#a45cff"), (.62, "#ecc8ff"), (.75, "#ffffff"))


def backdrop(L):
    """A nebula, distant stars, and the edge of a planet with city lights."""
    w, h = L["w"], L["h"]
    x, y = np.meshgrid(np.arange(w) / 260., np.arange(h) / 260.)
    qx, qy = fbm(x, y, 64, 11), fbm(x + 5, y + 9, 64, 23)
    n = fbm(x + qx * 2.6, y + qy * 2.6, 64, 31, 7)
    fine = fbm(x * 2 + qy * 4, y * 2 + qx * 4, 128, 71, 6)
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    ax, ay, bx, by = L["band"]
    side = ((X - ax) * (by - ay) - (Y - ay) * (bx - ax)) / math.dist((ax, ay), (bx, by))
    along = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / math.dist((ax, ay), (bx, by))**2, 0, 1)
    band = np.exp(-(side / L["spread"] + (n - .5) * 2.2)**2 * 1.6)
    glow = band * smooth(.28, .75, n) * 1.15
    tint = ramp(along, (0, "#2f8fe8"), (.4, "#4a52e0"), (.7, "#8a38c8"), (1, "#c23a90"))
    img = rgb(SKY) + tint * glow[..., None] * .7 + rgb("#bfe0ff") * (band**2 * smooth(.56, .8, fine))[..., None] * .3
    img *= (1 - .6 * band * smooth(.52, .72, fbm(x * 1.4 + qx * 3, y * 1.4 + qy * 3, 128, 47, 6)))[..., None]
    rng = np.random.default_rng(1337)
    for _ in range(w * h // 1500):
        sx, sy, b = rng.integers(1, w - 1), rng.integers(1, h - 1), rng.random()**3
        img[sy, sx] += .25 + b * .75
        img[sy, sx - 1:sx + 2] += b * .25
        img[sy - 1:sy + 2, sx] += b * .25
    cx, cy, r = L["horizon"]
    d = np.hypot(X - cx, Y - cy)
    lit = np.clip(.35 + (X - cx) / r * 1.3, .12, 1)
    air = np.where(d > r, np.exp(-(d - r) / 16) * .9 + np.exp(-(d - r) / 55) * .35, 0) * lit
    ground = d <= r
    depth = np.clip((r - d) / r, 0, 1)
    px, py = (X - cx) / (r * .16), (Y - cy) / (r * .16) / (np.sqrt(np.clip(1 - (d / r)**2, .02, 1)) + .45)
    land = fbm(px + 60, py + 90, 256, 81, 6)
    earth = ramp(land, (.35, "#050d2a"), (.5, "#0b1f4d"), (.62, "#14306a"))
    lights = smooth(.5, .62, land) * smooth(.68, .85, noise(px * 9 + 90, py * 9 + 90, 4096, 99))
    earth = earth + lights[..., None] * rgb("#ffc27a") * .95
    earth += rgb("#58b4ff") * (np.exp(-depth * r / 14) * lit * .85)[..., None]
    img = np.where(ground[..., None], earth, img + rgb("#4aa4ff") * air[..., None])
    return embed(img, 74)


# ---------- what makes each planet its own ----------
def extras(name, r):
    if name == "Cloud":
        e = f'rx="{r*1.75:.1f}" ry="{r*.42:.1f}" fill="none" stroke="#d6ebff"'
        front = f'M{-r*1.75:.1f} 0A{r*1.75:.1f} {r*.42:.1f} 0 0 0 {r*1.75:.1f} 0'
        return (f'<g transform="rotate(-16)"><ellipse {e} stroke-width="{r*.2:.1f}" opacity=".55"/></g>',
                f'<g transform="rotate(-16)" fill="none" stroke="#e6f3ff"><path d="{front}" stroke-width="{r*.2:.1f}" opacity=".85"/><path class="z" d="{front}" stroke="#fff" stroke-width="{r*.2:.1f}" stroke-dasharray="4 14"/></g>')
    if name == "DevOps":  # an endless loop
        k = r * 1.75
        way = f"M0 0C{k*.5:.1f} {-k*.75:.1f} {k:.1f} {-k*.6:.1f} {k:.1f} 0C{k:.1f} {k*.6:.1f} {k*.5:.1f} {k*.75:.1f} 0 0C{-k*.5:.1f} {-k*.75:.1f} {-k:.1f} {-k*.6:.1f} {-k:.1f} 0C{-k:.1f} {k*.6:.1f} {-k*.5:.1f} {k*.75:.1f} 0 0"
        dots = "".join(f'<circle class="q" style="offset-path:path(\'{way}\');animation-delay:-{d}s" r="3.4" fill="#eafff8"/>' for d in (0, 3))
        return "", f'<path d="{way}" fill="none" stroke="#5fe0c0" stroke-width="1.8" opacity=".7"/>{dots}'
    if name == "CI/CD":  # a pipeline that keeps turning
        a = r * 1.42
        arc = f'<path d="M{-a:.1f} 0A{a:.1f} {a:.1f} 0 0 1 {a*.77:.1f} {-a*.64:.1f}" fill="none" stroke="#ffb45e" stroke-width="3.2" stroke-linecap="round"/><path d="M{a*.77-9:.1f} {-a*.64-1:.1f}L{a*.77+3:.1f} {-a*.64+3:.1f}L{a*.77+3:.1f} {-a*.64-10:.1f}Z" fill="#ffb45e"/>'
        return "", f'<g class="c">{arc}<g transform="rotate(180)">{arc}</g></g>'
    if name == "AI":  # a small neural network
        p = [(math.cos(math.radians(a)) * r * q, math.sin(math.radians(a)) * r * q) for a, q in ((10, 1.5), (70, 1.3), (135, 1.55), (190, 1.35), (250, 1.5), (310, 1.4))]
        web = "".join(f"M{p[i][0]:.1f} {p[i][1]:.1f}L{p[j][0]:.1f} {p[j][1]:.1f}" for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (0, 2), (3, 5)))
        dots = "".join(f'<circle class="y" style="animation-delay:-{i*.5}s" cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="#ffc4f2"/>' for i, (x, y) in enumerate(p))
        return f'<g class="c" style="animation-duration:34s"><path d="{web}" stroke="#ff8fdc" stroke-width="1.2" fill="none" opacity=".7"/>{dots}</g>', ""
    if name == "Networks":  # packets on crossing routes
        way = f"M{-r*1.6:.1f} 0A{r*1.6:.1f} {r*.5:.1f} 0 0 0 {r*1.6:.1f} 0A{r*1.6:.1f} {r*.5:.1f} 0 0 0 {-r*1.6:.1f} 0"
        both = [f'<g transform="rotate({t})"><path d="{way}" fill="none" stroke="#4fe0ff" stroke-width="1.4" opacity=".6"/><circle class="q" style="offset-path:path(\'{way}\');animation-delay:-{d}s" r="3.2" fill="#d6fbff"/></g>' for t, d in ((35, 0), (-35, 2))]
        return "", "".join(both)
    if name == "Linux":  # a prompt, waiting for you
        x, y = r * .75, -r * 1.3
        return "", f'<g fill="none" stroke="#ffc933" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M{x:.1f} {y:.1f}l7 5.500l-7 5.500"/><path class="u" d="M{x+11:.1f} {y+11.500:.1f}h9"/></g>'
    return "", ""


ACCENT = {"Cloud": "#8fcbff", "DevOps": "#5fe0c0", "CI/CD": "#ff9a50", "AI": "#e070ff", "Linux": "#e8eefc", "Networks": "#4fc8ff"}


def burst(at, r, color):
    return "".join(f'<circle class="bst" style="animation-delay:{at + d:.2f}s" r="{r}" stroke="{color}"/>' for d in (0, .22))


def journey(L):
    """The light's route, and the second at which it reaches each stop."""
    stops = [p[1:] for p in L["planets"]]
    stops.insert(len(stops) // 2, L["star"])
    ax, ay, k = L["astronaut"]
    route = [(round(ax + 120 * k), round(ay - 25 * k)), *(stops[::-1] if L["reverse"] else stops)]
    d, far = f"M{route[0][0]} {route[0][1]}", [0]
    for a, b in zip(route, route[1:]):
        m = (a[0] + b[0]) / 2
        d += f"C{m:.0f} {a[1]} {m:.0f} {b[1]} {b[0]} {b[1]}"
        curve = [((1-u)**3*a[0] + 3*(1-u)**2*u*m + 3*(1-u)*u*u*m + u**3*b[0], (1-u)**3*a[1] + 3*(1-u)**2*u*a[1] + 3*(1-u)*u*u*b[1] + u**3*b[1]) for u in (n / 40 for n in range(41))]
        far.append(far[-1] + sum(math.dist(p, q) for p, q in zip(curve, curve[1:])))
    return d, {stop: f / far[-1] * TRAVEL for stop, f in zip(route, far)}


def planet(L, name, x, y, texture, i, at):
    r, size = L["planet_r"], L["size"]
    side = 1 if x < L["star"][0] else -1  # the sunlight comes from the star
    color, back, front = ACCENT[name], *extras(name, r)
    return (f'<g transform="translate({x} {y})"><g class="g" style="animation-delay:-{i * 1.3:.1f}s">{burst(at, r, color)}<g class="pop" style="animation-delay:{at:.2f}s"><circle r="{r*2.3:.0f}" fill="url(#h{i})"/>{back}'
            f'<g transform="scale({r})"><g clip-path="url(#ball)"><circle r="1" fill="{color}"/>'
            f'<g class="v" style="animation-duration:{14 + i * 2}s"><image href="{texture}" x="-1" y="-1" width="4" height="2" preserveAspectRatio="none"/>'
            f'<image href="{texture}" x="3" y="-1" width="4" height="2" preserveAspectRatio="none"/></g>'
            f'<circle cx="{side * .75}" cy="-.45" r="3" fill="url(#night)"/></g><circle r="1" fill="none" stroke="{color}" stroke-width=".06" opacity=".7"/></g>'
            f'{front}</g>{label(name, r + size * 1.45, size)}</g></g>')


def sun(L, texture, at):
    x, y, r = *L["star"], L["star_r"]
    rays = lambda n, a, b: "M" + "L".join(f"{math.cos(k*math.pi/n)*(b if k%2 else a):.1f} {math.sin(k*math.pi/n)*(b if k%2 else a):.1f}" for k in range(2 * n)) + "Z"
    hexagon = lambda q: "M" + "L".join(f"{math.cos(math.radians(a))*q:.1f} {math.sin(math.radians(a))*q:.1f}" for a in range(30, 390, 60)) + "Z"
    k = r / 44
    shield = f'M0 {-25*k:.1f}L{21*k:.1f} {-17*k:.1f}V{2*k:.1f}C{21*k:.1f} {15*k:.1f} {10*k:.1f} {23*k:.1f} 0 {28*k:.1f}C{-10*k:.1f} {23*k:.1f} {-21*k:.1f} {15*k:.1f} {-21*k:.1f} {2*k:.1f}V{-17*k:.1f}Z'
    hits = ""
    for i, a in enumerate((-38, 205, 140)):  # attacks that burn out on the shield
        hits += (f'<g transform="rotate({a})"><path class="i" style="animation-delay:{i*4}s" d="M{r*1.62:.0f} 0h22" stroke="url(#fire)" stroke-width="4" stroke-linecap="round"/>'
                 f'<path class="j" style="animation-delay:{i*4}s" d="M{r*1.3:.1f} {-r*.62:.1f}A{r*1.45:.1f} {r*1.45:.1f} 0 0 1 {r*1.3:.1f} {r*.62:.1f}" fill="none" stroke="#fff" stroke-width="4.500" stroke-linecap="round"/></g>')
    return (f'<g transform="translate({x} {y})"><circle class="fl" style="animation-delay:{at:.2f}s" r="{r*4.6:.0f}" fill="url(#corona)"/>{burst(at, r*1.3, "#fff")}<circle class="x" r="{r*4.2:.0f}" fill="url(#corona)"/>'
            f'<path class="c" style="animation-duration:60s" d="{rays(12, r*1.05, r*1.75)}" fill="{STAR}" opacity=".28"/>'
            f'<path class="c" style="animation-duration:44s;animation-direction:reverse" d="{rays(9, r, r*1.5)}" fill="#ffd6ff" opacity=".3"/>'
            + "".join(f'<circle class="r" style="animation-delay:{d}s" r="{r*2.6:.0f}"/>' for d in (0, 3)) +
            f'<path class="y" d="{hexagon(r*1.45)}" fill="none" stroke="#e6ccff" stroke-width="1.8"/>'
            f'<g class="pop" style="animation-delay:{at:.2f}s"><g transform="scale({r})"><g clip-path="url(#ball)"><circle r="1" fill="#a45cff"/><g class="v" style="animation-duration:22s"><image href="{texture}" x="-1" y="-1" width="4" height="2" preserveAspectRatio="none"/><image href="{texture}" x="3" y="-1" width="4" height="2" preserveAspectRatio="none"/></g><circle r="1" fill="url(#limb)"/></g></g>'
            f'<path d="{shield}" fill="#1a0b45" fill-opacity=".82" stroke="#fff" stroke-width="{2.6*k:.1f}" stroke-linejoin="round"/>'
            f'<path d="M0 {-9*k:.1f}a{6*k:.1f} {6*k:.1f} 0 0 1 {3*k:.1f} {11.2*k:.1f}L{5*k:.1f} {13*k:.1f}H{-5*k:.1f}L{-3*k:.1f} {2.2*k:.1f}A{6*k:.1f} {6*k:.1f} 0 0 1 0 {-9*k:.1f}Z" fill="#fff"/></g>'
            f'{hits}{label("Cybersecurity", r + L["size"] * 1.65, L["size"] * 1.1)}</g>')


def astronaut(x, y, scale):
    edge = "#232c63"
    def limb(d, w, end, boot=False):
        return (f'<path d="{d}" stroke="{edge}" stroke-width="{w+5}"/><path d="{d}" stroke="url(#suit)" stroke-width="{w}"/>' +
                (f'<path d="M{end[0]-13} {end[1]-12}h24v9q17 2 17 15h-41z" fill="#8f7bea" stroke="{edge}" stroke-width="2.500"/><path d="M{end[0]-13} {end[1]+12}h41" stroke="{edge}" stroke-width="6"/>' if boot else
                   f'<circle cx="{end[0]}" cy="{end[1]}" r="{w*.6:.1f}" fill="#8f7bea" stroke="{edge}" stroke-width="2.500"/>'))
    code = "".join(f'<path class="y" style="animation-delay:-{i*.7}s" d="M{99+dx} {-36+i*9-dx*.25:.1f}l{n} {-n*.25:.1f}" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
                   for i, (dx, n, c) in enumerate(((0, 20, "#8fe6ff"), (6, 26, "#c08cff"), (6, 16, "#5fe0c0"), (0, 30, "#ffb45e"))))
    return (f'<g transform="translate({x} {y}) scale({scale})"><g class="f"><g class="sp">'
            + "".join(f'<circle class="pf" style="animation-delay:-{i * .5}s" cx="{-40 + i * 7}" cy="50" r="7" fill="#bfe0ff"/>' for i in range(3)) +
            f'<circle cx="110" cy="-20" r="85" fill="url(#screen)"/>'
            f'<rect x="-52" y="-38" width="46" height="84" rx="14" fill="#a9b4e2" stroke="{edge}" stroke-width="2.500"/><path d="M-44 -14h18M-44 0h18" stroke="{edge}" stroke-width="2.500" stroke-linecap="round"/><circle class="y" cx="-35" cy="22" r="4" fill="#ff6b8a"/>'
            f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">{limb("M-10 40L16 76L-12 104", 24, (-13, 108), True)}{limb("M14 40L50 58L50 96", 24, (50, 100), True)}'
            f'<g class="w" style="transform-origin:-22px -20px">{limb("M-22 -20L-54 -38L-62 -76", 20, (-63, -80))}</g></g>'
            f'<rect x="-32" y="-38" width="64" height="86" rx="25" fill="url(#suit)" stroke="{edge}" stroke-width="2.500"/>'
            f'<path d="M-31 26Q0 38 31 26" fill="none" stroke="#8f7bea" stroke-width="5"/>'
            f'<rect x="-20" y="-8" width="30" height="25" rx="6" fill="#141b4d"/><path fill="#fff" d="{outline(DISPLAY, "V", -5, 13, 27, True)}"/>'
            f'<circle cx="4" cy="-74" r="43" fill="url(#suit)" stroke="{edge}" stroke-width="2.500"/><rect x="-22" y="-100" width="66" height="50" rx="24" fill="url(#visor)" stroke="{edge}" stroke-width="2.500"/>'
            f'<g fill="none"><ellipse cx="18" cy="-73" rx="19" ry="8" stroke="#9fd4ff" opacity=".6" transform="rotate(-12 18 -73)"/></g><circle class="y" cx="18" cy="-73" r="4.500" fill="#f0d6ff"/>'
            f'<g transform="translate(18 -73) rotate(-12)"><circle class="q" style="offset-path:path(\'M-19 0A19 8 0 0 0 19 0A19 8 0 0 0 -19 0\');animation-duration:9s" r="2.600" fill="#8fe6ff"/></g>'
            f'<path d="M-12 -84Q-8 -94 4 -94" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".85"/>'
            f'<path d="M58 26L98 12L148 -2L112 16Z" fill="#7d88bd" stroke="{edge}" stroke-width="2.500" stroke-linejoin="round"/><path d="M92 -48L142 -61L148 -2L98 12Z" fill="#0c1236" stroke="#aab6e8" stroke-width="3" stroke-linejoin="round"/>{code}'
            f'<g fill="none" stroke-linecap="round" stroke-linejoin="round" class="k">{limb("M20 -18L38 14L72 14", 20, (76, 14))}</g></g></g></g>')


def draw(L, textures):
    w, h, rnd = L["w"], L["h"], random.Random(42)
    name = outline(DISPLAY, "Viora", *L["name"])
    way, reach = journey(L)
    done = TRAVEL / LOOP * 100
    nx, ny, ns = L["name"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="Viora. A waving astronaut with a laptop, next to a row of small planets: AI, Cloud, DevOps, Cybersecurity, CI/CD, Linux and Networks">',
         f'<style>.b{{paint-order:stroke;stroke:{SKY};stroke-opacity:.6;stroke-width:5;stroke-linejoin:round}}.g{{animation:g 4s ease-in-out infinite alternate}}@keyframes g{{from{{transform:translateY(-4px)}}to{{transform:translateY(4px)}}}}',
         '.v{animation:v 20s linear infinite}@keyframes v{to{transform:translateX(-4px)}}'
         '.c{animation:c 7s linear infinite}@keyframes c{to{transform:rotate(360deg)}}'
         '.q{offset-rotate:0deg;animation:q 6s linear infinite}@keyframes q{from{offset-distance:0%}to{offset-distance:100%}}'
         '.y{animation:y 1.8s ease-in-out infinite alternate}@keyframes y{from{opacity:.35}to{opacity:1}}'
         '.u{animation:u 1.1s steps(1) infinite}@keyframes u{50%{opacity:0}}'
         '.z{animation:z 2s linear infinite}@keyframes z{to{stroke-dashoffset:-18}}'
         '.x{animation:x 4s ease-in-out infinite alternate}@keyframes x{from{transform:scale(.9)}to{transform:scale(1.08)}}'
         f'.r{{fill:none;stroke:{STAR};stroke-width:1.6;opacity:0;animation:r 6s ease-out infinite}}@keyframes r{{0%{{transform:scale(.4);opacity:.8}}80%,100%{{transform:scale(1);opacity:0}}}}'
         '.i{opacity:0;animation:i 12s ease-in infinite}@keyframes i{0%{transform:translateX(70px);opacity:0}2%{opacity:1}8%{transform:translateX(0);opacity:1}8.5%,100%{transform:translateX(0);opacity:0}}'
         '.j{opacity:0;animation:j 12s ease-out infinite}@keyframes j{0%,7.9%{opacity:0}8.3%{opacity:1}14%,100%{opacity:0}}'
         f'.pop{{animation:pop {LOOP}s ease-out infinite}}@keyframes pop{{0%,9%{{transform:scale(1)}}1.5%{{transform:scale(1.26)}}4%{{transform:scale(.95)}}6%{{transform:scale(1.06)}}}}'
         f'.bst{{fill:none;stroke-width:2.5;opacity:0;animation:bst {LOOP}s ease-out infinite}}@keyframes bst{{0%{{transform:scale(.8);opacity:1}}9%,100%{{transform:scale(2.5);opacity:0}}}}'
         f'.fl{{opacity:0;animation:fl {LOOP}s ease-out infinite}}@keyframes fl{{0%{{transform:scale(.6);opacity:0}}1.5%{{transform:scale(1.15);opacity:1}}14%,100%{{transform:scale(1.3);opacity:0}}}}'
         f'.go{{offset-rotate:0deg;opacity:0;animation:go {LOOP}s linear infinite}}@keyframes go{{0%{{offset-distance:0%;opacity:1}}{done}%{{offset-distance:100%;opacity:1}}{done + 1}%,100%{{offset-distance:100%;opacity:0}}}}'
         f'.tr{{fill:none;stroke:#bfe6ff;stroke-linecap:round;animation:{LOOP}s linear infinite}}'
         + "".join(f'@keyframes t{n}{{0%{{stroke-dashoffset:{n}}}{done + n / 1000 * done}%,100%{{stroke-dashoffset:-1000}}}}' for n, _, _ in TAIL) +
         f'.wire{{fill:none;stroke:{STAR};stroke-width:2.2;stroke-linecap:round;stroke-dasharray:1000 3000;opacity:0;animation:wire {LOOP}s linear infinite}}@keyframes wire{{0%{{stroke-dashoffset:1000;opacity:.8}}{done}%,72%{{stroke-dashoffset:0;opacity:.8}}84%,100%{{stroke-dashoffset:0;opacity:0}}}}'
         f'.rk{{offset-distance:0%;animation:rk 18s ease-in-out 4s infinite}}@keyframes rk{{0%{{offset-distance:0%}}45%,100%{{offset-distance:100%}}}}'
         '.fire{animation:fire .16s linear infinite alternate;transform-origin:-11px 0}@keyframes fire{from{transform:scaleX(.6)}to{transform:scaleX(1.15)}}'
         f'.sp{{transform-origin:20px -10px;animation:sp {LOOP}s cubic-bezier(.5,0,.3,1) infinite}}@keyframes sp{{0%,70%{{transform:rotate(0)}}86%,100%{{transform:rotate(360deg)}}}}'
         '.pf{opacity:0;animation:pf 1.5s ease-out infinite}@keyframes pf{0%{transform:translate(0,0) scale(.4);opacity:.8}100%{transform:translate(-16px,48px) scale(1.7);opacity:0}}'
         f'.s1{{animation:s1 48s linear infinite}}.s2{{animation:s1 26s linear infinite}}@keyframes s1{{to{{transform:translateX(-{w}px)}}}}'
         '.ed{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-dasharray:70 430;animation:ed 7s linear infinite}@keyframes ed{to{stroke-dashoffset:-1000}}'
         '.au{fill:none;stroke:#7fd0ff;animation:au 5s ease-in-out infinite alternate}@keyframes au{from{opacity:.05;stroke-width:4}to{opacity:.2;stroke-width:12}}'
         '.f{animation:f 9s ease-in-out infinite alternate}@keyframes f{from{transform:translate(-8px,10px) rotate(-9deg)}to{transform:translate(12px,-14px) rotate(6deg)}}'
         '.w{animation:w .9s ease-in-out infinite alternate}@keyframes w{from{transform:rotate(-10deg)}to{transform:rotate(16deg)}}'
         '.k{animation:k .35s ease-in-out infinite alternate}@keyframes k{to{transform:translateY(2.5px)}}'
         '.m{opacity:0;animation:m 14s linear infinite}@keyframes m{0%{transform:translate(0,0);opacity:0}1%{opacity:1}6%{transform:translate(-160px,80px);opacity:0}100%{opacity:0}}'
         f'.l{{opacity:.95;transform:translateX({-ns*1.2:.0f}px);animation:l 9s ease-in-out infinite}}@keyframes l{{0%,45%{{transform:translateX({-ns*1.2:.0f}px)}}85%,100%{{transform:translateX({ns*2.8:.0f}px)}}}}'
         '@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>',
         f'<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="16"/></clipPath><clipPath id="ball"><circle r="1"/></clipPath><clipPath id="viora"><path d="{name}"/></clipPath>',
         '<radialGradient id="night"><stop offset=".25" stop-color="#02040f" stop-opacity="0"/><stop offset=".62" stop-color="#02040f" stop-opacity=".9"/></radialGradient>'
         '<radialGradient id="limb"><stop offset=".55" stop-color="#5a1fd0" stop-opacity="0"/><stop offset="1" stop-color="#3a0f9a" stop-opacity=".75"/></radialGradient>'
         f'<radialGradient id="corona"><stop stop-color="#f0d6ff" stop-opacity=".95"/><stop offset=".25" stop-color="{STAR}" stop-opacity=".55"/><stop offset=".55" stop-color="#7a3ae0" stop-opacity=".18"/><stop offset="1" stop-color="#7a3ae0" stop-opacity="0"/></radialGradient>'
         '<radialGradient id="spark"><stop stop-color="#fff"/><stop offset=".3" stop-color="#bfe6ff" stop-opacity=".7"/><stop offset="1" stop-color="#8fd4ff" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="flame"><stop stop-color="#ff5a6e" stop-opacity="0"/><stop offset=".6" stop-color="#ffb45e"/><stop offset="1" stop-color="#fff"/></linearGradient>'
         f'<linearGradient id="edge" gradientUnits="userSpaceOnUse" x1="{nx}" y1="0" x2="{nx + ns * 2}" y2="0"><stop stop-color="#5ad0ff"/><stop offset=".5" stop-color="#b07cff"/><stop offset="1" stop-color="#ff7ad0"/></linearGradient>'
         '<radialGradient id="screen"><stop stop-color="#8fd4ff" stop-opacity=".5"/><stop offset="1" stop-color="#6a7cff" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="fire"><stop stop-color="#fff"/><stop offset=".3" stop-color="#ff5a6e"/><stop offset="1" stop-color="#ff5a6e" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="meteor"><stop stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="suit" gradientUnits="userSpaceOnUse" x1="50" y1="-90" x2="-60" y2="90"><stop stop-color="#fff"/><stop offset=".5" stop-color="#e3e9ff"/><stop offset="1" stop-color="#9aa6dc"/></linearGradient>'
         '<linearGradient id="visor" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#0c1240"/><stop offset=".55" stop-color="#43279c"/><stop offset="1" stop-color="#5ab0ff"/></linearGradient>'
         f'<linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="{nx}" y1="{ny-ns*.7:.0f}" x2="{nx}" y2="{ny}"><stop stop-color="#fff"/><stop offset="1" stop-color="#c9cdff"/></linearGradient>'
         '<linearGradient id="shine"><stop stop-color="#8fd4ff" stop-opacity="0"/><stop offset=".5" stop-color="#b07cff"/><stop offset="1" stop-color="#8fd4ff" stop-opacity="0"/></linearGradient>',
         *(f'<radialGradient id="h{i}"><stop offset=".3" stop-color="{c}" stop-opacity=".45"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, c in enumerate(ACCENT.values())),
         f'</defs><g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="{SKY}"/><image href="{backdrop(L)}" width="{w}" height="{h}"/><circle class="au" cx="{L["horizon"][0]}" cy="{L["horizon"][1]}" r="{L["horizon"][2] + 2}"/>']
    for layer, count, size in (("s1", 46, 1.5), ("s2", 20, 2.3)):
        dots = "".join(f"M{x} {y}h0M{x + w} {y}h0" for x, y in ((rnd.randrange(w), rnd.randrange(6, h - 6)) for _ in range(count)))
        o.append(f'<path class="{layer}" d="{dots}" stroke="#dfe8ff" stroke-width="{size}" stroke-linecap="round" opacity=".75"/>')
    o.append('<g fill="#fff">')
    for _ in range(16):
        x, y = rnd.uniform(10, w - 10), rnd.uniform(8, h - 50)
        q = rnd.choice([2.5, 3.5, 5])
        if nx - 10 < x < nx + ns * 2.8 and ny - ns < y < L['lines'][1][1] + 12:
            continue
        o.append(f'<path class="y" style="animation-delay:-{rnd.uniform(0, 3.6):.1f}s;animation-duration:{rnd.uniform(1.4, 3.6):.1f}s" d="M{x:.0f} {y-q:.1f}l{q*.22:.1f} {q*.78:.1f}l{q*.78:.1f} {q*.22:.1f}l{-q*.78:.1f} {q*.22:.1f}l{-q*.22:.1f} {q*.78:.1f}l{-q*.22:.1f} {-q*.78:.1f}l{-q*.78:.1f} {-q*.22:.1f}l{q*.78:.1f} {-q*.22:.1f}z"/>')
    o.append(f'</g><path d="{way}" fill="none" stroke="#a9bcff" stroke-width="1.6" stroke-dasharray="2 7" stroke-linecap="round" opacity=".6"/>'
             f'<path class="wire" pathLength="1000" d="{way}"/>'
             + "".join(f'<path class="tr" pathLength="1000" d="{way}" style="stroke-dasharray:{n} 3000;stroke-width:{t};opacity:{p};animation-name:t{n}"/>' for n, t, p in TAIL)
             + f'<g class="go" style="offset-path:path(\'{way}\')"><circle r="15" fill="url(#spark)"/><circle r="3.400" fill="#fff"/></g>'
             + f'<g class="rk" style="offset-path:path(\'{L["rocket"]}\')"><path class="fire" d="M-11 -3.500L-30 0L-11 3.500Z" fill="url(#flame)"/><path d="M-6 -5L-14 -10L-11 0L-14 10L-6 5Z" fill="#8f7bea"/>'
             '<path d="M-11 -5H4Q14 -4 18 0Q14 4 4 5H-11Z" fill="#f4f6ff" stroke="#232c63" stroke-width="1"/><circle cx="5" r="2.500" fill="#4fc8ff" stroke="#232c63"/></g>')
    for i, (x, y) in enumerate(L["meteors"]):
        o.append(f'<path class="m" style="animation-delay:{i*4.6+1:.1f}s" d="M{x} {y}l60 -30" stroke="url(#meteor)" stroke-width="3" stroke-linecap="round"/>')
    o.append(sun(L, textures["star"], reach[L["star"]]))
    for i, (body, x, y) in enumerate(L["planets"]):
        o.append(planet(L, body, x, y, textures[body], list(ACCENT).index(body), reach[(x, y)]))
    o.append(f'<path d="{name}" fill="url(#ink)"/><g clip-path="url(#viora)"><rect class="l" x="{nx}" y="{ny-ns}" width="{ns*1.1:.0f}" height="{ns*1.3:.0f}" fill="url(#shine)"/></g><path class="ed" pathLength="1000" stroke="url(#edge)" d="{name}"/>')
    for (x, y), s in zip(L["lines"], ("Computer engineering student.", "Free to explore everything.")):
        o.append(f'<path class="b" fill="{SOFT}" d="{outline(ROMAN, s, x, y, L["line"])}"/>')
    o.append(astronaut(*L["astronaut"]))
    o.append(f'</g><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="15" fill="none" stroke="#2c3670" stroke-width="2"/></svg>')
    return "".join(o)


WIDE = dict(reverse=False, rocket="M500 310C580 222 760 236 900 238S1150 236 1270 175",
            w=1200, h=270, star=(862, 122), star_r=31, planet_r=21, size=20, line=22,
            planets=[("AI", 580, 104), ("Cloud", 668, 144), ("DevOps", 760, 100), ("CI/CD", 966, 100), ("Linux", 1050, 144), ("Networks", 1132, 100)],
            name=(44, 132, 122), lines=[(50, 176), (50, 206)], astronaut=(432, 146, .66),
            horizon=(400, 1070, 838), band=(300, 330, 1200, 10), spread=120, meteors=[(560, 40), (1150, 60), (380, 50)])
SMALL = dict(reverse=True, rocket="M290 -40C320 70 340 150 410 136S590 150 690 60",
             w=640, h=300, star=(322, 204), star_r=28, planet_r=18, size=19, line=20,
             planets=[("AI", 46, 196), ("Cloud", 126, 222), ("DevOps", 212, 192), ("CI/CD", 430, 192), ("Linux", 510, 222), ("Networks", 588, 192)],
             name=(24, 88, 88), lines=[(28, 118), (28, 143)], astronaut=(476, 78, .5),
             horizon=(320, 3000, 600), band=(20, 330, 640, 10), spread=120, meteors=[(330, 40), (600, 60), (300, 130)])

if __name__ == "__main__":
    textures = {k: embed(surface(k), 72) for k in [*ACCENT, "star"]}
    for suffix, layout in (("", WIDE), ("-small", SMALL)):
        if sys.argv[1:] and suffix.strip("-") not in sys.argv[1:]:
            continue
        svg = draw(layout, textures)
        (OUT / f"banner{suffix}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(suffix or "desktop", len(svg) // 1024, "KB")
