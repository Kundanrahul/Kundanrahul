#!/usr/bin/env python3
"""
build_assets.py - generates the animated SVG assets and README.md for the 0xrox GitHub profile.

    pip install fonttools brotli
    python3 tools/build_assets.py

Edit tools/profile.json (findings, stats, typing lines), re-run, then commit README.md and assets/.

Every SVG embeds only the glyphs it uses (subset WOFF2), so the custom typography renders
on GitHub without any external requests. Animations are pure CSS/SMIL (no scripts), which
GitHub allows inside <img> SVGs, and they switch off for users who prefer reduced motion.

Credits: JetBrains Mono and Space Grotesk (SIL OFL 1.1), Lucide icons (ISC),
Simple Icons brand marks (CC0).
"""
import base64
import html
import io
import json
import math
import os
import re
from collections import OrderedDict, defaultdict

from fontTools import subset as ftsubset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")

# ── palette (matches 0xrox.xyz) ──────────────────────────────────────────────
C = {
    "bg0": "#121418", "bg1": "#0B0C0F", "line": "#22272E", "chip": "#111418", "chipLine": "#262B32",
    "text": "#F0F1F3", "text2": "#D5DAE0", "body": "#A9B1BC", "muted": "#8A929C", "dim": "#5E6670",
    "accent": "#55B9D5", "accent2": "#76D1E8", "high": "#FF637E", "medium": "#FFB900",
}
SEV = {"HIGH": C["high"], "MEDIUM": C["medium"]}

FONT_FILES = {
    "jb800": "jetbrains-mono-latin-800-normal.woff2",
    "jb700": "jetbrains-mono-latin-700-normal.woff2",
    "jb600": "jetbrains-mono-latin-600-normal.woff2",
    "jb500": "jetbrains-mono-latin-500-normal.woff2",
    "sg700": "space-grotesk-latin-700-normal.woff2",
    "sg600": "space-grotesk-latin-600-normal.woff2",
    "sg500": "space-grotesk-latin-500-normal.woff2",
    "sg400": "space-grotesk-latin-400-normal.woff2",
}
FALLBACK = {
    "jb": "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace",
    "sg": "system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif",
}


def f2(v):
    """Compact number formatting for SVG attributes."""
    if isinstance(v, int):
        return str(v)
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def esc(s):
    return html.escape(str(s), quote=True)


# ── fonts ────────────────────────────────────────────────────────────────────
_fonts = {}


def font(alias):
    if alias not in _fonts:
        _fonts[alias] = TTFont(os.path.join(HERE, "fonts", FONT_FILES[alias]))
    return _fonts[alias]


def text_width(s, alias, size, ls=0.0):
    f = font(alias)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    w = 0
    for ch in s:
        g = cmap.get(ord(ch))
        if g is None:
            raise ValueError(f"glyph {ch!r} is missing from {alias}")
        w += hmtx[g][0]
    return w * size / upm + ls * len(s)


_subsets = {}


def font_face(alias, chars):
    text = "".join(sorted(set(chars) | {" "}))
    key = (alias, text)
    if key not in _subsets:
        f = TTFont(os.path.join(HERE, "fonts", FONT_FILES[alias]))
        opts = ftsubset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern"]
        opts.name_IDs = ["*"]          # keep copyright + licence strings
        opts.hinting = False
        opts.notdef_outline = True
        sub = ftsubset.Subsetter(opts)
        sub.populate(text=text)
        sub.subset(f)
        f.flavor = "woff2"
        buf = io.BytesIO()
        f.save(buf)
        _subsets[key] = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:'{alias}';src:url(data:font/woff2;base64,{_subsets[key]}) format('woff2')}}"


# ── icons ────────────────────────────────────────────────────────────────────
_icons = {}
BRAND = json.load(open(os.path.join(HERE, "brand_paths.json")))


def icon(name, x, y, size, color, sw=2.0):
    if name not in _icons:
        src = open(os.path.join(HERE, "icons", name + ".svg")).read()
        inner = re.search(r"<svg[^>]*>(.*)</svg>", src, re.S).group(1)
        _icons[name] = re.sub(r"\s+", " ", inner).strip()
    k = size / 24
    return (f'<g transform="translate({f2(x)} {f2(y)}) scale({f2(k)})" fill="none" stroke="{color}" '
            f'stroke-width="{f2(sw)}" stroke-linecap="round" stroke-linejoin="round">{_icons[name]}</g>')


def brand(name, x, y, size, color):
    return f'<path transform="translate({f2(x)} {f2(y)}) scale({f2(size / 24)})" d="{BRAND[name]}" fill="{color}"/>'


# ── svg document ─────────────────────────────────────────────────────────────
class SVG:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.defs, self.body, self.css = [], [], []
        self.used = defaultdict(set)
        self._n = 0

    def id(self, prefix):
        self._n += 1
        return f"{prefix}{self._n}"

    @staticmethod
    def fam(alias):
        return f"'{alias}',{FALLBACK[alias[:2]]}"

    def text(self, x, y, s, alias, size, fill, anchor=None, ls=0, opacity=None, attrs="", inner=""):
        self.used[alias].update(s)
        extra = ""
        if anchor:
            extra += f' text-anchor="{anchor}"'
        if ls:
            extra += f' letter-spacing="{f2(ls)}"'
        if opacity is not None:
            extra += f' opacity="{f2(opacity)}"'
        if attrs:
            extra += " " + attrs
        return (f'<text x="{f2(x)}" y="{f2(y)}" font-family="{self.fam(alias)}" font-size="{f2(size)}" '
                f'fill="{fill}"{extra}>{inner}{esc(s)}</text>')

    def runs(self, x, y, parts, anchor=None, attrs=""):
        """One line made of differently styled runs: parts = [(text, font, size, fill, letter_spacing)]."""
        spans = []
        for s, alias, size, fill, ls in parts:
            self.used[alias].update(s)
            lsa = f' letter-spacing="{f2(ls)}"' if ls else ""
            spans.append(f'<tspan font-family="{self.fam(alias)}" font-size="{f2(size)}" fill="{fill}"{lsa}>{esc(s)}</tspan>')
        a = f' text-anchor="{anchor}"' if anchor else ""
        extra = (" " + attrs) if attrs else ""
        return f'<text x="{f2(x)}" y="{f2(y)}"{a} xml:space="preserve" style="white-space:pre"{extra}>{"".join(spans)}</text>'

    def render(self):
        faces = "".join(font_face(a, chars) for a, chars in sorted(self.used.items()))
        css = faces + "".join(self.css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" fill="none" role="img" aria-label="{esc(self.label)}">'
                f'<title>{esc(self.label)}</title><defs><style>{css}</style>{"".join(self.defs)}</defs>'
                f'{"".join(self.body)}</svg>')

    def save(self, rel):
        path = os.path.join(ASSETS, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.render())
        return rel


# ── shared building blocks ───────────────────────────────────────────────────
def card_start(s, rx=20, glows=()):
    W, H = s.w, s.h
    bg, cp = s.id("bg"), s.id("clip")
    s.defs.append(f'<linearGradient id="{bg}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["bg0"]}"/>'
                  f'<stop offset="1" stop-color="{C["bg1"]}"/></linearGradient>')
    s.defs.append(f'<clipPath id="{cp}"><rect width="{W}" height="{H}" rx="{rx}"/></clipPath>')
    s.body.append(f'<rect width="{W}" height="{H}" rx="{rx}" fill="url(#{bg})"/>')
    s.body.append(f'<g clip-path="url(#{cp})">')
    for gx, gy, r, col, op in glows:
        g = s.id("glow")
        s.defs.append(f'<radialGradient id="{g}" cx="{f2(gx)}" cy="{f2(gy)}" r="{f2(r)}" gradientUnits="userSpaceOnUse">'
                      f'<stop offset="0" stop-color="{col}" stop-opacity="{f2(op)}"/>'
                      f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
        s.body.append(f'<rect width="{W}" height="{H}" fill="url(#{g})"/>')


def card_end(s, rx=20, highlight=True):
    W, H = s.w, s.h
    s.body.append("</g>")
    s.body.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{f2(rx - .5)}" stroke="{C["line"]}"/>')
    if highlight:
        g = s.id("hl")
        s.defs.append(f'<linearGradient id="{g}" x1="0" x2="1" y1="0" y2="0">'
                      f'<stop offset="0" stop-color="{C["accent"]}" stop-opacity="0"/>'
                      f'<stop offset=".5" stop-color="{C["accent"]}" stop-opacity=".75"/>'
                      f'<stop offset="1" stop-color="{C["accent"]}" stop-opacity="0"/></linearGradient>')
        s.body.append(f'<rect x="{f2(W * .2)}" y=".5" width="{f2(W * .6)}" height="1" fill="url(#{g})"/>')


def glint_line(s, x, y, w, dur=6, delay=0):
    """Hairline divider with a light glint travelling along it."""
    g, cp = s.id("gl"), s.id("glc")
    s.defs.append(f'<linearGradient id="{g}"><stop offset="0" stop-color="{C["accent"]}" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="{C["accent2"]}" stop-opacity=".95"/>'
                  f'<stop offset="1" stop-color="{C["accent"]}" stop-opacity="0"/></linearGradient>')
    s.defs.append(f'<clipPath id="{cp}"><rect x="{f2(x)}" y="{f2(y - 1)}" width="{f2(w)}" height="3"/></clipPath>')
    s.body.append(f'<rect x="{f2(x)}" y="{f2(y)}" width="{f2(w)}" height="1" fill="{C["line"]}"/>')
    s.body.append(f'<g clip-path="url(#{cp})"><rect y="{f2(y)}" width="180" height="1" fill="url(#{g})">'
                  f'<animate attributeName="x" values="{f2(x - 180)};{f2(x + w)};{f2(x + w)}" keyTimes="0;.55;1" '
                  f'dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/></rect></g>')


def section_header(s, x, y, idx, kicker, title, sub=None, divider=True):
    s.body.append(s.text(x, y, f"{idx} — {kicker}", "jb600", 13, C["accent"], ls=2.6))
    s.body.append(s.text(x - 1, y + 42, title, "sg700", 32, C["text"], ls=-.4))
    if sub:
        s.body.append(s.text(x, y + 70, sub, "sg400", 16.5, C["muted"]))
    if divider:
        glint_line(s, x, y + 94, s.w - 2 * x)


def pulse_dot(s, x, y, color, r=3.6, period=2.2, delay=0.0, ring=11):
    s.body.append(f'<circle cx="{f2(x)}" cy="{f2(y)}" r="{f2(r)}" fill="{color}"/>')
    s.body.append(f'<circle cx="{f2(x)}" cy="{f2(y)}" r="{f2(r)}" stroke="{color}" stroke-width="1.4">'
                  f'<animate attributeName="r" values="{f2(r)};{f2(ring)}" dur="{period}s" begin="{delay}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="opacity" values=".85;0" dur="{period}s" begin="{delay}s" repeatCount="indefinite"/></circle>')


def wrap(text, alias, size, maxw, max_lines=3):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = f"{cur} {w}".strip()
        if text_width(t, alias, size) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while text_width(lines[-1] + "…", alias, size) > maxw:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "…"
    return lines


def phase_keys(k, pts, eps=0.002):
    """keyTimes/values for a looping signal that spikes when the radar sweep reaches phase k.
    pts = [(phase, value), ...] describes the signal after the hit (phase 0 = hit)."""
    def f(p):
        for (p0, v0), (p1, v1) in zip(pts, pts[1:]):
            if p0 <= p <= p1:
                return v1 if p1 == p0 else v0 + (v1 - v0) * (p - p0) / (p1 - p0)
        return pts[-1][1]
    k %= 1.0
    us = {0.0, 1.0, k, (k - eps) % 1.0}
    us |= {(k + p) % 1.0 for p, _ in pts if p < 1}
    rows = OrderedDict()
    for u in sorted(us):
        p = 0.0 if abs(u - k) < 1e-9 else (u - k) % 1.0
        rows[round(u, 4)] = f(p)
    return ";".join(f2(u) for u in rows), ";".join(f2(v) for v in rows.values())


def typing_timeline(lines, cw, t_type=.055, t_del=.02, hold=2.6, gap=.5, lead=.4):
    per_line, t = [], lead
    for ln in lines:
        n, ev = len(ln), [(0.0, 0.0)]
        ev += [(t + j * t_type, j * cw) for j in range(1, n + 1)]
        t_hold = t + n * t_type + hold
        ev += [(t_hold + j * t_del, (n - j) * cw) for j in range(1, n + 1)]
        t = t_hold + n * t_del + gap
        per_line.append(ev)
    total = t

    def keys(ev):
        rows = OrderedDict()
        for tt, w in sorted(ev):
            rows[round(tt / total, 5)] = w
        return ";".join(f2(u) for u in rows), ";".join(f2(w) for w in rows.values())

    cursor = [(0.0, 0.0)] + [e for ev in per_line for e in ev[1:]]
    return total, [keys(ev) for ev in per_line], keys(cursor)


def stats_of(D):
    F = D["findings"]
    high = sum(f["severity"] == "HIGH" for f in F)
    med = sum(f["severity"] == "MEDIUM" for f in F)
    protos = OrderedDict()
    for f in F:
        sev = protos.get(f["protocol"])
        protos[f["protocol"]] = "HIGH" if "HIGH" in (sev, f["severity"]) else "MEDIUM"
    return {"high": high, "medium": med, "total": len(F), "protocols": protos}


def sweep_png(R, scale, span, color, peak=.42):
    """RGBA PNG of a radar sweep: alpha fades from the leading edge (angle 0) backwards over `span` degrees."""
    import struct
    import zlib
    n = int(2 * R * scale)
    r0, g0, b0 = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    rows = bytearray()
    for y in range(n):
        rows.append(1)                      # PNG filter type 1 (Sub)
        prev = (0, 0, 0, 0)
        for x in range(n):
            dx, dy = (x + .5) / scale - R, (y + .5) / scale - R
            r = math.hypot(dx, dy)
            behind = (-math.degrees(math.atan2(dy, dx))) % 360
            a = 0.0
            if behind <= span and r <= R + 1:
                a = peak * (1 - behind / span) ** 2.3 * (.45 + .55 * min(1, r / R))
                a *= max(0.0, min(1.0, (R - r) * scale + .5))   # anti-aliased rim
            px = (r0, g0, b0, int(round(a * 255)))
            rows += bytes((px[i] - prev[i]) & 255 for i in range(4))
            prev = px

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))
    return base64.b64encode(png).decode()


# ── 1. banner ────────────────────────────────────────────────────────────────
RADAR_SLOTS = [(75, 70), (140, 118), (20, 128), (300, 110), (230, 95), (345, 60), (190, 135),
               (260, 140), (110, 148), (40, 88), (165, 72), (320, 146)]
BYTECODE = ("6080604052348015600f57600080fd5b506004361061008e5760003560e01c8063095ea7b31461009357806318160ddd146100b6"
            "57806323b872dd146100c857806370a08231146100db578063a9059cbb146100ee578063dd62ed3e146101015760"
            "5b600080fd5b6100a66100a136600461033b565b610114565b")


def build_banner(D, S):
    W, H, RX = 1200, 420, 24
    s = SVG(W, H, f"{D['handle']} — {D['roles'][0]} · {D['roles'][1]}. {D['tagline']}.")
    bg, cp = s.id("bg"), s.id("clip")
    s.defs.append(f'<linearGradient id="{bg}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#14171B"/>'
                  f'<stop offset=".55" stop-color="#0D0F12"/><stop offset="1" stop-color="#0A0B0D"/></linearGradient>')
    s.defs.append(f'<clipPath id="{cp}"><rect width="{W}" height="{H}" rx="{RX}"/></clipPath>')
    s.body.append(f'<rect width="{W}" height="{H}" rx="{RX}" fill="url(#{bg})"/><g clip-path="url(#{cp})">')

    # ambient glows
    for gx, gy, r, col, op in [(320, 60, 560, C["accent"], .14), (965, 208, 300, C["accent"], .10),
                               (1200, 430, 420, C["high"], .06)]:
        g = s.id("glow")
        s.defs.append(f'<radialGradient id="{g}" cx="{gx}" cy="{gy}" r="{r}" gradientUnits="userSpaceOnUse">'
                      f'<stop offset="0" stop-color="{col}" stop-opacity="{op}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
        s.body.append(f'<rect width="{W}" height="{H}" fill="url(#{g})"/>')

    # drifting grid, faded at the edges
    pid, mid, mg = s.id("grid"), s.id("gmask"), s.id("gm")
    s.defs.append(f'<pattern id="{pid}" width="32" height="32" patternUnits="userSpaceOnUse">'
                  f'<path d="M32 0H0V32" stroke="#FFFFFF" stroke-opacity=".065"/>'
                  f'<animateTransform attributeName="patternTransform" type="translate" from="0 0" to="32 32" dur="16s" repeatCount="indefinite"/></pattern>')
    s.defs.append(f'<radialGradient id="{mg}" cx=".46" cy=".42" r=".75"><stop offset="0" stop-color="#fff"/>'
                  f'<stop offset=".5" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    s.defs.append(f'<mask id="{mid}"><rect width="{W}" height="{H}" fill="url(#{mg})"/></mask>')
    s.body.append(f'<rect width="{W}" height="{H}" fill="url(#{pid})" mask="url(#{mid})"/>')

    # bytecode ticker along the bottom-left
    unit = BYTECODE + "  "
    tick_ls, tick_size = 1.6, 11
    unit_w = text_width(unit, "jb500", tick_size, tick_ls)
    tm, tg = s.id("tmask"), s.id("tg")
    s.defs.append(f'<linearGradient id="{tg}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                  f'<stop offset=".08" stop-color="#fff"/><stop offset=".8" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    s.defs.append(f'<mask id="{tm}"><rect x="0" y="380" width="760" height="40" fill="url(#{tg})"/></mask>')
    tk = s.id("tk")
    s.css.append(f".{tk}{{animation:{tk} 60s linear infinite}}@keyframes {tk}{{to{{transform:translateX({-unit_w:.1f}px)}}}}")
    s.body.append(f'<g mask="url(#{tm})" opacity=".13"><g class="{tk}">'
                  f'{s.text(0, 404, unit * 2, "jb500", tick_size, C["accent"], ls=tick_ls)}</g></g>')

    # ── left column ──
    chip = D["tagline"].upper()
    cx0, cy0 = 64, 46
    chip_w = 34 + text_width(chip, "jb600", 12, 2.2) + 12
    s.body.append(f'<rect x="{cx0}" y="{cy0}" width="{f2(chip_w)}" height="30" rx="15" fill="{C["accent"]}" '
                  f'fill-opacity=".07" stroke="{C["accent"]}" stroke-opacity=".3"/>')
    pulse_dot(s, cx0 + 17, cy0 + 15, C["accent"], r=3.4, ring=10)
    s.body.append(s.text(cx0 + 31, cy0 + 19.5, chip, "jb600", 12, "#A8DDEC", ls=2.2))

    handle, wx, wy, wsize = D["handle"], 56, 194, 124
    ww = text_width(handle, "jb800", wsize)
    wg, blur = s.id("wg"), s.id("blur")
    s.defs.append(f'<linearGradient id="{wg}" gradientUnits="userSpaceOnUse" x1="{wx}" y1="{wy - 90}" x2="{f2(wx + ww)}" y2="{wy}">'
                  f'<stop offset="0" stop-color="#FFFFFF"/><stop offset=".5" stop-color="#CDEFF8"/><stop offset="1" stop-color="{C["accent"]}"/></linearGradient>')
    s.defs.append(f'<filter id="{blur}" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="20"/></filter>')
    s.body.append(s.text(wx, wy, handle, "jb800", wsize, C["accent"], opacity=.3, attrs=f'filter="url(#{blur})"'))
    wm = s.id("wm")
    s.css.append(f".{wm}{{animation:{wm} 7s steps(1,end) infinite}}@keyframes {wm}{{0%{{transform:translate(0,0)}}"
                 f"86%{{transform:translate(-3px,0)}}87%{{transform:translate(3px,0)}}88%{{transform:translate(0,0)}}"
                 f"93%{{transform:translate(2px,0)}}94%{{transform:translate(0,0)}}}}")
    s.body.append(f'<g class="{wm}">{s.text(wx, wy, handle, "jb800", wsize, f"url(#{wg})")}</g>')
    # glitch slices (chromatic split), firing briefly every 7s
    for i, ((by, bh), (col, dx)) in enumerate(zip([(wy - 90, 24), (wy - 54, 14), (wy - 28, 22)],
                                                  [(C["high"], -7), (C["accent2"], 7), ("#FFFFFF", 4)])):
        gc, gl = s.id("gc"), s.id("gl")
        s.defs.append(f'<clipPath id="{gc}"><rect x="0" y="{by}" width="{W}" height="{bh}"/></clipPath>')
        a = 86 + i * .5
        s.css.append(f".{gl}{{opacity:0;animation:{gl} 7s steps(1,end) infinite}}"
                     f"@keyframes {gl}{{0%{{opacity:0;transform:translate(0,0)}}{a:.1f}%{{opacity:.9;transform:translate({dx}px,0)}}"
                     f"{a + 1.2:.1f}%{{opacity:.9;transform:translate({-dx * .6:.1f}px,0)}}{a + 2.4:.1f}%{{opacity:0;transform:translate(0,0)}}"
                     f"{93 + i * .3:.1f}%{{opacity:.75;transform:translate({dx * .5:.1f}px,0)}}{93.8 + i * .3:.1f}%{{opacity:0}}100%{{opacity:0}}}}")
        s.body.append(f'<g clip-path="url(#{gc})"><g class="{gl}">{s.text(wx, wy, handle, "jb800", wsize, col)}</g></g>')
    # light sweep across the wordmark
    sh = s.id("shine")
    s.defs.append(f'<linearGradient id="{sh}" gradientUnits="userSpaceOnUse" x1="0" y1="{wy}" x2="150" y2="{wy - 80}">'
                  f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".8"/>'
                  f'<stop offset="1" stop-color="#fff" stop-opacity="0"/><animateTransform attributeName="gradientTransform" type="translate" '
                  f'values="{wx - 280} 0;{f2(wx + ww + 140)} 0;{f2(wx + ww + 140)} 0" keyTimes="0;.2;1" dur="7s" repeatCount="indefinite"/></linearGradient>')
    s.body.append(s.text(wx, wy, handle, "jb800", wsize, f"url(#{sh})"))
    # terminal cursor after the name
    s.body.append(f'<rect x="{f2(wx + ww + 12)}" y="{wy - 11}" width="44" height="11" fill="{C["accent"]}">'
                  f'<animate attributeName="opacity" values="1;0" dur="1.1s" calcMode="discrete" repeatCount="indefinite"/></rect>')

    s.body.append(s.runs(62, 242, [(D["roles"][0], "sg500", 24, C["text2"], 0), ("  /  ", "sg500", 24, C["accent"], 0),
                                   (D["roles"][1], "sg500", 24, C["text2"], 0)]))

    # typing field
    fx, fy, fw, fh = 64, 266, 600, 48
    s.body.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="12" fill="#0B0D10" stroke="#20262D"/>')
    s.body.append(s.text(fx + 20, fy + 31, ">", "jb700", 20, C["accent"]))
    tx = fx + 46
    fmtv = {"high": S["high"], "medium": S["medium"], "total": S["total"],
            "contests": D["stats"]["contests"], "tvl": D["stats"]["tvl"]}
    lines = [t.format(**fmtv) for t in D["typing"]]
    cw = text_width("0", "jb500", 20)
    for line in lines:
        if len(line) * cw > fw - 66:
            print(f"warning: typing line is too long for the banner ({len(line)} chars, max {int((fw - 66) // cw)}): {line}")
    total, line_keys, (ckt, cvals) = typing_timeline(lines, cw)
    for li, (line, (kt, vals)) in enumerate(zip(lines, line_keys)):
        tc = s.id("tc")
        base_w = f2(len(line) * cw) if li == 0 else "0"
        s.defs.append(f'<clipPath id="{tc}"><rect x="{tx}" y="{fy}" width="{base_w}" height="{fh}"><animate attributeName="width" '
                      f'dur="{f2(total)}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/></rect></clipPath>')
        s.body.append(s.text(tx, fy + 31, line, "jb500", 20, "#E9EBEE", attrs=f'clip-path="url(#{tc})"'))
    cx_vals = ";".join(f2(tx + float(v)) for v in cvals.split(";"))
    s.body.append(f'<rect x="{f2(tx + len(lines[0]) * cw + 2)}" y="{fy + 13}" width="11" height="23" rx="1.5" fill="{C["accent"]}">'
                  f'<animate attributeName="x" dur="{f2(total)}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{ckt}" values="{cx_vals}"/>'
                  f'<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')

    # platforms
    x, py = 64, 356
    s.body.append(s.text(x, py, "FINDINGS ACCEPTED ON", "jb600", 11.5, C["dim"], ls=2.2))
    x += text_width("FINDINGS ACCEPTED ON", "jb600", 11.5, 2.2) + 14
    for i, p in enumerate(D["platforms"]):
        if i:
            s.body.append(f'<rect x="{f2(x + 2)}" y="{py - 7.5}" width="5" height="5" fill="{C["accent"]}" fill-opacity=".8" '
                          f'transform="rotate(45 {f2(x + 4.5)} {py - 5})"/>')
            x += 22
        s.body.append(s.text(x, py, p.upper(), "jb600", 11.5, "#A3ABB5", ls=2.2))
        x += text_width(p.upper(), "jb600", 11.5, 2.2) + 10

    # ── radar ──
    cx, cy, R, P = 965, 208, 150, 6.0

    def pol(a, r):
        return cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))

    rg = s.id("rg")
    s.defs.append(f'<radialGradient id="{rg}" cx="{cx}" cy="{cy}" r="{R}" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="0" stop-color="{C["accent"]}" stop-opacity=".1"/><stop offset="1" stop-color="{C["accent"]}" stop-opacity=".02"/></radialGradient>')
    s.body.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#{rg})"/>')
    for k, op in [(.25, .12), (.5, .12), (.75, .12), (1, .34)]:
        s.body.append(f'<circle cx="{cx}" cy="{cy}" r="{f2(R * k)}" stroke="{C["accent"]}" stroke-opacity="{op}"/>')
    s.body.append(f'<path d="M{cx - R} {cy}H{cx + R}M{cx} {cy - R}V{cy + R}" stroke="{C["accent"]}" stroke-opacity=".1"/>')
    d = "".join(f"M{f2(pol(a, 0)[0])} {f2(pol(a, 0)[1])}L{f2(pol(a, R)[0])} {f2(pol(a, R)[1])}" for a in (45, 135, 225, 315))
    s.body.append(f'<path d="{d}" stroke="{C["accent"]}" stroke-opacity=".07" stroke-dasharray="2 5"/>')
    ticks = ""
    for a in range(0, 360, 5):
        x1, y1 = pol(a, R + 5)
        x2, y2 = pol(a, R + (13 if a % 30 == 0 else 9))
        ticks += f"M{f2(x1)} {f2(y1)}L{f2(x2)} {f2(y2)}"
    s.body.append(f'<path d="{ticks}" stroke="{C["accent"]}" stroke-opacity=".32"/>')
    for a, lab in [(0, "000"), (180, "180")]:
        lx, ly = pol(a, R + 30)
        s.body.append(s.text(lx, ly + 4, lab, "jb500", 10, C["dim"], anchor="middle", ls=1))
    s.body.append(f'<circle cx="{cx}" cy="{cy}" r="{R + 20}" stroke="{C["accent"]}" stroke-opacity=".3" stroke-dasharray="2 9">'
                  f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="-360 {cx} {cy}" dur="60s" repeatCount="indefinite"/></circle>')
    # sweep: smooth conic fade, embedded as a tiny PNG (SVG has no native conic gradients)
    slices = [f'<image x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" '
              f'href="data:image/png;base64,{sweep_png(R, 2, 88, C["accent"])}"/>']
    eb = s.id("eb")
    s.defs.append(f'<filter id="{eb}" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>')
    s.body.append(f'<g>{"".join(slices)}'
                  f'<line x1="{cx}" y1="{cy}" x2="{cx + R}" y2="{cy}" stroke="{C["accent2"]}" stroke-width="6" stroke-opacity=".45" filter="url(#{eb})"/>'
                  f'<line x1="{cx}" y1="{cy}" x2="{cx + R}" y2="{cy}" stroke="#BFEAF5" stroke-width="1.6"/>'
                  f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="{P}s" repeatCount="indefinite"/></g>')
    # blips: one per protocol with public findings, lit as the sweep passes
    slots = RADAR_SLOTS + [((i * 137.5 + 17) % 360, 58 + (i * 41) % 90) for i in range(len(RADAR_SLOTS), len(S["protocols"]))]
    for (name, sev), (ang, rad) in zip(S["protocols"].items(), slots):
        bx, by = pol(ang, rad)
        col, k = SEV[sev], ang / 360.0
        okt, ov = phase_keys(k, [(0, 1), (.72, .25), (1, .25)])
        lkt, lv = phase_keys(k, [(0, 1), (.72, .45), (1, .45)])
        rkt, rv = phase_keys(k, [(0, 4), (.26, 26), (.2601, 4), (1, 4)])
        pkt, pv = phase_keys(k, [(0, .9), (.26, 0), (1, 0)])
        dur = f'dur="{P}s" repeatCount="indefinite"'
        s.body.append(f'<circle cx="{f2(bx)}" cy="{f2(by)}" r="4" stroke="{col}" stroke-width="1.5" opacity="0">'
                      f'<animate attributeName="r" keyTimes="{rkt}" values="{rv}" {dur}/>'
                      f'<animate attributeName="opacity" keyTimes="{pkt}" values="{pv}" {dur}/></circle>')
        s.body.append(f'<g opacity=".25"><circle cx="{f2(bx)}" cy="{f2(by)}" r="10" fill="{col}" fill-opacity=".22"/>'
                      f'<circle cx="{f2(bx)}" cy="{f2(by)}" r="4.2" fill="{col}"/>'
                      f'<animate attributeName="opacity" keyTimes="{okt}" values="{ov}" {dur}/></g>')
        label = name.split()[0].upper()
        right = bx >= cx - 10
        s.body.append(s.text(bx + (13 if right else -13), by + 4.5, label, "jb600", 12.5, "#E6E8EB",
                             anchor=None if right else "end", ls=1.2, opacity=.45,
                             inner=f'<animate attributeName="opacity" keyTimes="{lkt}" values="{lv}" {dur}/>'))
    pulse_dot(s, cx, cy, C["accent2"], r=3.4, period=2.4, ring=14)

    # HUD captions
    cap = f"LIVE SCAN · {len(S['protocols'])} PROTOCOLS"
    capw = text_width(cap, "jb600", 11, 2)
    pulse_dot(s, 1168 - capw - 14, 42, C["high"], r=3, period=1.6, ring=8)
    s.body.append(s.text(1168, 46, cap, "jb600", 11, "#7D858F", anchor="end", ls=2))
    lx = 1168
    for lab, col in [("MEDIUM", C["medium"]), ("HIGH", C["high"])]:
        s.body.append(s.text(lx, 400, lab, "jb600", 11, "#7D858F", anchor="end", ls=2))
        lx -= text_width(lab, "jb600", 11, 2) + 12
        s.body.append(f'<circle cx="{f2(lx)}" cy="396" r="3.6" fill="{col}"/>')
        lx -= 22

    # corner marks + frame
    m, L = 16, 16
    for (x0, y0, sx, sy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        s.body.append(f'<path d="M{x0} {y0 + sy * L}V{y0}H{x0 + sx * L}" stroke="{C["accent"]}" stroke-opacity=".45" stroke-width="1.5"/>')
    s.body.append("</g>")
    s.body.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{RX - .5}" stroke="#23282F"/>')
    hl = s.id("hl")
    s.defs.append(f'<linearGradient id="{hl}"><stop offset="0" stop-color="{C["accent"]}" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="{C["accent2"]}" stop-opacity=".9"/><stop offset="1" stop-color="{C["accent"]}" stop-opacity="0"/></linearGradient>')
    s.body.append(f'<rect x="180" y=".5" width="840" height="1" fill="url(#{hl})"/>')
    return s.save("banner.svg")


# ── 2. nav buttons ───────────────────────────────────────────────────────────
def build_button(label, ico, rel, primary=False, upper=True):
    """Compact pill button: all five fit on one row even in a ~576 px README column."""
    size, ls, h, pad, isz, gap = 12, 1.0, 40, 12, 16, 7
    shown = label.upper() if upper else label
    tw = text_width(shown, "jb700", size, ls)
    w = int(round(pad + isz + gap + tw + pad))
    s = SVG(w, h, label)
    if primary:
        g = s.id("pg")
        s.defs.append(f'<linearGradient id="{g}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8ADCF0"/>'
                      f'<stop offset="1" stop-color="{C["accent"]}"/></linearGradient>')
        s.body.append(f'<rect width="{w}" height="{h}" rx="11" fill="url(#{g})"/>')
        fg = "#071216"
        sh, cp = s.id("sh"), s.id("cp")
        s.defs.append(f'<linearGradient id="{sh}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                      f'<stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        s.defs.append(f'<clipPath id="{cp}"><rect width="{w}" height="{h}" rx="11"/></clipPath>')
        s.body.append(f'<g clip-path="url(#{cp})"><rect y="0" width="54" height="{h}" fill="url(#{sh})" transform="skewX(-20)">'
                      f'<animate attributeName="x" values="-80;{w + 60};{w + 60}" keyTimes="0;.3;1" dur="4s" repeatCount="indefinite"/></rect></g>')
    else:
        s.body.append(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10.5" fill="#101317" stroke="#2A3038"/>')
        fg = "#E6E8EB"
    icol = fg if primary else C["accent"]
    iy = (h - isz) / 2
    if ico == "linkedin":
        s.body.append(f'<rect x="{pad + .9}" y="{iy + .9}" width="{isz - 1.8}" height="{isz - 1.8}" rx="4" stroke="{icol}" stroke-width="1.7"/>')
        s.body.append(s.text(pad + isz / 2, iy + 11.6, "in", "jb800", 9.5, icol, anchor="middle"))
    else:
        s.body.append(icon(ico, pad, iy, isz, icol, sw=2.1))
    s.body.append(s.text(pad + isz + gap, h / 2 + 4.3, shown, "jb700", size, fg, ls=ls))
    return s.save(rel)


def build_note(D):
    """Slim bar under the findings: the private-findings note, in the same type as the cards."""
    W, H = 1200, 66
    url = D["links"]["findings"].split("//")[1]
    s = SVG(W, H, f"Some findings are private and not listed. Full, up-to-date list at {url}")
    card_start(s, 16, glows=[(1200, 33, 460, C["accent"], .09)])
    s.body.append(icon("lock", 30, 22, 20, C["muted"], sw=1.9))
    s.body.append(s.text(62, 39, "Some findings are private and not listed", "sg400", 16.5, C["muted"]))
    s.body.append(s.runs(W - 62, 39, [("Full, up-to-date list at  ", "sg400", 16.5, C["muted"], 0),
                                       (url, "jb700", 15, C["accent"], .2)], anchor="end"))
    s.body.append(icon("arrow-up-right", W - 52, 23, 20, C["accent"], sw=2.2))
    card_end(s, 16, highlight=False)
    return s.save("findings/note.svg")


# ── 3. stats strip ───────────────────────────────────────────────────────────
def odometer(s, x, y, value, alias, size, color, accent, delay):
    cw, lh, out = text_width("0", alias, size), size * 1.25, []
    for j, ch in enumerate(value):
        if ch.isdigit():
            d = int(ch)
            cid, cls = s.id("od"), s.id("odg")
            s.defs.append(f'<clipPath id="{cid}"><rect x="{f2(x - 3)}" y="{f2(y - size * .92)}" width="{f2(cw + 6)}" height="{f2(size * 1.12)}"/></clipPath>')
            stack = "".join(s.text(x, y + i * lh, str(i % 10), alias, size, color) for i in range(20))
            target = (10 + d) * lh
            s.css.append(f".{cls}{{transform:translateY({-target:.2f}px);animation:{cls} 2.2s cubic-bezier(.16,1,.3,1) "
                         f"{delay + j * .09:.2f}s backwards}}@keyframes {cls}{{from{{transform:translateY(0)}}}}")
            out.append(f'<g clip-path="url(#{cid})"><g class="{cls}">{stack}</g></g>')
        else:
            out.append(s.text(x, y, ch, alias, size, accent))
        x += cw
    return "".join(out)


def build_stats(D, S):
    W, H = 1200, 178
    s = SVG(W, H, f"{S['high']} high and {S['medium']} medium severity findings · {D['stats']['contests']} contests "
                  f"({D['stats']['contests_note']}) · {D['stats']['tvl']} TVL secured · best rank {D['stats']['best_rank']} "
                  f"({D['stats']['best_rank_note']})")
    card_start(s, 20, glows=[(600, -60, 560, C["accent"], .1)])
    st = D["stats"]
    cells = [("HIGH SEVERITY", f"{S['high']:02d}", C["high"], C["high"], "contest-validated", C["high"]),
             ("MEDIUM SEVERITY", f"{S['medium']:02d}", C["medium"], C["medium"], "contest-validated", C["medium"]),
             ("CONTESTS", st["contests"], C["text"], C["accent"], st["contests_note"], C["accent"]),
             ("TVL SECURED", st["tvl"], C["text"], C["accent"], st["tvl_note"], C["accent"]),
             ("BEST RANK", st["best_rank"], C["text"], C["accent"], st["best_rank_note"], C["accent"])]
    cw = W / len(cells)
    for i, (label, val, vcol, acc, note, bar) in enumerate(cells):
        x0 = i * cw + 34
        if i:
            s.body.append(f'<rect x="{f2(i * cw)}" y="34" width="1" height="110" fill="{C["line"]}"/>')
        s.body.append(s.text(x0, 54, label, "jb600", 11.5, "#7D858F", ls=2.2))
        s.body.append(odometer(s, x0, 112, val, "jb800", 46, vcol, acc, .25 + i * .14))
        s.body.append(s.text(x0, 141, note, "sg400", 14.5, C["muted"]))
        bw = cw - 68
        bc = s.id("bar")
        s.css.append(f".{bc}{{transform-box:fill-box;transform-origin:left center;animation:{bc} 1.6s cubic-bezier(.16,1,.3,1) "
                     f"{.5 + i * .14:.2f}s backwards}}@keyframes {bc}{{from{{transform:scaleX(0)}}}}")
        s.body.append(f'<rect x="{f2(x0)}" y="157" width="{f2(bw)}" height="2" rx="1" fill="#1C2026"/>')
        s.body.append(f'<rect class="{bc}" x="{f2(x0)}" y="157" width="{f2(bw)}" height="2" rx="1" fill="{bar}"/>')
        s.body.append(f'<rect class="{bc}" x="{f2(x0)}" y="155" width="{f2(bw)}" height="6" rx="3" fill="{bar}" opacity=".18"/>')
    sh = s.id("sh")
    s.defs.append(f'<linearGradient id="{sh}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    s.body.append(f'<rect y="0" width="260" height="{H}" fill="url(#{sh})" transform="skewX(-18)">'
                  f'<animate attributeName="x" values="-300;{W + 300};{W + 300}" keyTimes="0;.35;1" dur="8s" begin="2.5s" repeatCount="indefinite"/></rect>')
    card_end(s, 20)
    return s.save("stats.svg")


# ── 4. findings ──────────────────────────────────────────────────────────────
def build_findings_header(D, S):
    W, H = 1200, 132
    s = SVG(W, H, f"Findings — {S['high']} high, {S['medium']} medium, {S['total']} public")
    card_start(s, 20, glows=[(0, 0, 520, C["high"], .08), (1200, 132, 420, C["accent"], .06)])
    section_header(s, 40, 46, "01", "FINDINGS", "Contest-validated vulnerabilities",
                   "High-impact bugs accepted on Code4rena, Sherlock and Cantina — newest first", divider=False)
    x = W - 40
    for lab, col in [(f"{S['total']} PUBLIC", None), (f"{S['medium']} MEDIUM", C["medium"]), (f"{S['high']} HIGH", C["high"])]:
        tw = text_width(lab, "jb700", 12.5, 1.8)
        pw = tw + (40 if col else 26)
        x -= pw
        stroke = col or "#3A414A"
        s.body.append(f'<rect x="{f2(x)}" y="70" width="{f2(pw)}" height="30" rx="15" fill="{stroke}" fill-opacity=".1" '
                      f'stroke="{stroke}" stroke-opacity=".45"/>')
        if col:
            pulse_dot(s, x + 17, 85, col, r=3.6, ring=9, period=2.4)
        s.body.append(s.text(x + (29 if col else 13), 89.5, lab, "jb700", 12.5, col or C["text2"], ls=1.8))
        x -= 10
    card_end(s, 20)
    return s.save("findings/header.svg")


def build_finding_card(f, rel, idx):
    W, H = 600, 250
    sev, col = f["severity"], SEV[f["severity"]]
    s = SVG(W, H, f"{sev.title()} — {f['protocol']}: {f['title']} ({f['platform']}, {f['date']})")
    card_start(s, 18, glows=[(0, 0, 340, col, .15)])
    s.body.append(f'<rect x="0" y="30" width="3" height="32" rx="1.5" fill="{col}"/>')
    tw = text_width(sev, "jb700", 12.5, 1.8)
    s.body.append(f'<rect x="26" y="28" width="{f2(tw + 42)}" height="30" rx="15" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".4"/>')
    pulse_dot(s, 43, 43, col, r=3.8, ring=10, period=2.4, delay=round((idx % 4) * .35, 2))
    s.body.append(s.text(56, 47.5, sev, "jb700", 12.5, col, ls=1.8))
    meta = f"{f['platform'].upper()} · {f['date'].upper()}"
    s.body.append(s.text(W - 28, 48, meta, "jb600", 12, "#7D858F", anchor="end", ls=1.6))
    s.body.append(s.text(26, 106, f["protocol"], "sg700", 30, C["text"], ls=-.3))
    for i, ln in enumerate(wrap(f["title"], "sg400", 18.5, W - 54, 3)):
        s.body.append(s.text(27, 140 + i * 26, ln, "sg400", 18.5, C["body"]))
    cls = f["class"].upper()
    cwid = text_width(cls, "jb600", 11, 1.4) + 24
    s.body.append(f'<rect x="26.5" y="204.5" width="{f2(cwid)}" height="25" rx="12.5" stroke="#2C323A"/>')
    s.body.append(s.text(38.5, 221, cls, "jb600", 11, "#9AA3AD", ls=1.4))
    if f.get("url"):
        lab = "VIEW REPORT"
        lw = text_width(lab, "jb700", 12, 1.6)
        s.body.append(s.text(W - 50, 222, lab, "jb700", 12, C["accent"], anchor="end", ls=1.6))
        s.body.append(icon("arrow-up-right", W - 46, 207, 18, C["accent"], sw=2.2))
        s.body.append(f'<rect x="{f2(W - 50 - lw)}" y="227" width="{f2(lw)}" height="1" fill="{C["accent"]}" opacity=".35"/>')
    else:
        lab = "PRIVATE REPORT"
        s.body.append(s.text(W - 50, 222, lab, "jb700", 12, C["dim"], anchor="end", ls=1.6))
        s.body.append(icon("lock", W - 45, 207, 16, C["dim"], sw=2.2))
    card_end(s, 18, highlight=False)
    return s.save(rel)


def build_toggle(S):
    W, H = 1200, 76
    s = SVG(W, H, f"{S['medium']} medium-severity findings — click to expand")
    card_start(s, 18, glows=[(0, 38, 420, C["medium"], .1)])
    pulse_dot(s, 38, 38, C["medium"], r=4, ring=11)
    s.body.append(s.runs(58, 44, [(f"{S['medium']:02d}", "jb800", 18, C["medium"], 1), ("  MEDIUM-SEVERITY FINDINGS", "jb700", 15, C["text"], 2.2)]))
    lab = "CLICK TO EXPAND"
    s.body.append(s.text(W - 64, 43, lab, "jb600", 11.5, "#7D858F", anchor="end", ls=2.2))
    s.body.append(f'<rect x="{W - 52}" y="22" width="32" height="32" rx="9" stroke="#2C323A"/>')
    s.body.append(icon("chevron-down", W - 46, 28, 20, C["accent"], sw=2.2))
    card_end(s, 18, highlight=False)
    return s.save("findings/medium-toggle.svg")


# ── 5. attack surface ────────────────────────────────────────────────────────
def build_attack_surface(D, S):
    classes = OrderedDict()
    for f in D["findings"]:
        c = classes.setdefault(f["class"], {"HIGH": 0, "MEDIUM": 0, "protos": OrderedDict()})
        c[f["severity"]] += 1
        short = f["protocol"].split()[0]
        c["protos"][short] = c["protos"].get(short, 0) + 1
    rows = sorted(classes.items(), key=lambda kv: (-(kv[1]["HIGH"] + kv[1]["MEDIUM"]), -kv[1]["HIGH"]))
    top, row_h = 168, 46
    W, H = 1200, top + len(rows) * row_h + 26
    s = SVG(W, H, "Attack surface — " + "; ".join(f"{k}: {v['HIGH'] + v['MEDIUM']}" for k, v in rows))
    card_start(s, 20, glows=[(1200, 0, 520, C["accent"], .07)])
    section_header(s, 40, 46, "02", "ATTACK SURFACE", "Where the bugs were",
                   f"{S['total']} public findings grouped by vulnerability class")
    lx = W - 40
    for lab, col in [("MEDIUM", C["medium"]), ("HIGH", C["high"])]:
        s.body.append(s.text(lx, 62, lab, "jb600", 11.5, "#7D858F", anchor="end", ls=2))
        lx -= text_width(lab, "jb600", 11.5, 2) + 12
        s.body.append(f'<rect x="{f2(lx - 9)}" y="53" width="10" height="10" rx="2.5" fill="{col}"/>')
        lx -= 30
    maxn = max(v["HIGH"] + v["MEDIUM"] for _, v in rows)
    bx, bmax, unit = 372, 420, 420 / maxn
    clip_all = []
    for i, (name, v) in enumerate(rows):
        y = top + i * row_h
        n = v["HIGH"] + v["MEDIUM"]
        s.body.append(s.text(40, y + 6, name, "sg500", 18, C["text2"]))
        s.body.append(f'<rect x="{bx}" y="{y - 7}" width="{bmax}" height="14" rx="7" fill="#171A1F"/>')
        cp, gr = s.id("bc"), s.id("grow")
        tot = n * unit
        s.defs.append(f'<clipPath id="{cp}"><rect x="{bx}" y="{y - 7}" height="14" rx="7" width="{f2(tot)}"/></clipPath>')
        s.css.append(f".{gr}{{transform-box:fill-box;transform-origin:left center;animation:{gr} 1.3s cubic-bezier(.16,1,.3,1) "
                     f"{.3 + i * .12:.2f}s backwards}}@keyframes {gr}{{from{{transform:scaleX(0)}}}}")
        clip_all.append(f'<rect x="{bx}" y="{y - 7}" height="14" rx="7" width="{f2(tot)}"/>')
        segs = f'<rect x="{bx}" y="{y - 7}" width="{f2(v["HIGH"] * unit)}" height="14" fill="{C["high"]}"/>' if v["HIGH"] else ""
        if v["MEDIUM"]:
            segs += f'<rect x="{f2(bx + v["HIGH"] * unit)}" y="{y - 7}" width="{f2(v["MEDIUM"] * unit)}" height="14" fill="{C["medium"]}"/>'
        s.body.append(f'<g clip-path="url(#{cp})"><g class="{gr}">{segs}</g></g>')
        s.body.append(s.text(bx + bmax + 22, y + 6.5, str(n), "jb800", 18, C["text"]))
        protos = " · ".join(f"{p} ×{c}" if c > 1 else p for p, c in v["protos"].items())
        s.body.append(s.text(bx + bmax + 52, y + 5.5, protos, "jb500", 12.5, "#7D858F", ls=.4))
    ac, sh = s.id("ac"), s.id("sh")
    s.defs.append(f'<clipPath id="{ac}">{"".join(clip_all)}</clipPath>')
    s.defs.append(f'<linearGradient id="{sh}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    s.body.append(f'<g clip-path="url(#{ac})"><rect y="{top - 20}" width="90" height="{len(rows) * row_h + 20}" fill="url(#{sh})">'
                  f'<animate attributeName="x" values="{bx - 120};{bx + bmax + 40};{bx + bmax + 40}" keyTimes="0;.4;1" dur="6s" begin="2.2s" repeatCount="indefinite"/></rect></g>')
    card_end(s, 20)
    return s.save("attack-surface.svg")


# ── 6. protocols marquee ─────────────────────────────────────────────────────
def build_protocols(D, S):
    W, H = 1200, 248
    names = [(p, sev) for p, sev in S["protocols"].items()] + [(p, None) for p in D["extra_protocols"]]
    names.sort(key=lambda t: {"HIGH": 0, "MEDIUM": 1, None: 2}[t[1]])
    s = SVG(W, H, "Protocols secured: " + ", ".join(n for n, _ in names))
    card_start(s, 20, glows=[(600, 232, 600, C["accent"], .08)])
    section_header(s, 40, 46, "03", "PROTOCOLS", "Codebases I've broken, responsibly",
                   "Dot colour shows the highest severity I found in each codebase")
    lx = W - 40
    for lab, col in [("AUDITED", C["accent"]), ("MEDIUM", C["medium"]), ("HIGH", C["high"])]:
        s.body.append(s.text(lx, 62, lab, "jb600", 11.5, "#7D858F", anchor="end", ls=2))
        lx -= text_width(lab, "jb600", 11.5, 2) + 12
        s.body.append(f'<circle cx="{f2(lx - 4)}" cy="58" r="4" fill="{col}"/>')
        lx -= 30
    chips, x, gap, ch_h, y = [], 0, 14, 52, 166
    for name, sev in names:
        tw = text_width(name, "sg600", 19)
        w = 40 + tw + 24
        col = SEV.get(sev, C["accent"])
        chips.append(f'<rect x="{f2(x + .5)}" y="{y + .5}" width="{f2(w - 1)}" height="{ch_h - 1}" rx="{ch_h / 2 - .5}" fill="{C["chip"]}" stroke="{C["chipLine"]}"/>'
                     f'<circle cx="{f2(x + 22)}" cy="{y + ch_h / 2}" r="4.2" fill="{col}"/>'
                     f'<circle cx="{f2(x + 22)}" cy="{y + ch_h / 2}" r="9" fill="{col}" fill-opacity=".16"/>'
                     + s.text(x + 38, y + 32.5, name, "sg600", 19, "#E9EBEE"))
        x += w + gap
    set_w = x
    mk, mg, cls = s.id("mk"), s.id("mg"), s.id("mq")
    s.defs.append(f'<linearGradient id="{mg}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                  f'<stop offset=".1" stop-color="#fff"/><stop offset=".9" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    s.defs.append(f'<mask id="{mk}"><rect x="0" y="{y - 10}" width="{W}" height="{ch_h + 20}" fill="url(#{mg})"/></mask>')
    s.css.append(f".{cls}{{animation:{cls} {max(24, set_w / 55):.0f}s linear infinite}}@keyframes {cls}{{to{{transform:translateX({-set_w:.1f}px)}}}}")
    row = "".join(chips)
    s.body.append(f'<g mask="url(#{mk})"><g class="{cls}"><g transform="translate(40 0)">{row}<g transform="translate({f2(set_w)} 0)">{row}</g></g></g></g>')
    card_end(s, 20)
    return s.save("protocols.svg")


# ── 7. stack ─────────────────────────────────────────────────────────────────
def build_stack(D, S):
    W, H = 1200, 400
    s = SVG(W, H, "Ecosystems: " + ", ".join(e["name"] for e in D["ecosystems"]) + ". Platforms: " + ", ".join(D["platforms"]))
    card_start(s, 20, glows=[(0, 400, 560, C["accent"], .07)])
    section_header(s, 40, 46, "04", "STACK", "Ecosystems & platforms", "Where I read code, how I prove impact, and where it gets judged")
    eco = D["ecosystems"]
    tw_, gap, y = (W - 80 - (len(eco) - 1) * 20) / len(eco), 20, 166
    for i, e in enumerate(eco):
        x = 40 + i * (tw_ + gap)
        s.body.append(f'<rect x="{f2(x + .5)}" y="{y + .5}" width="{f2(tw_ - 1)}" height="91" rx="14" fill="{C["chip"]}" stroke="{C["chipLine"]}"/>')
        s.body.append(f'<rect x="{f2(x + 20.5)}" y="{y + 23.5}" width="45" height="45" rx="11" fill="{C["accent"]}" fill-opacity=".08" stroke="{C["accent"]}" stroke-opacity=".3"/>')
        if "logo" in e:
            s.body.append(brand(e["logo"], x + 32, y + 35, 22, C["accent"]))
        else:
            s.body.append(icon(e["icon"], x + 31, y + 34, 24, C["accent"], sw=1.9))
        s.body.append(s.text(x + 82, y + 45, e["name"], "sg600", 20, C["text"]))
        s.body.append(s.text(x + 82, y + 68, e["note"], "jb600", 11, "#7D858F", ls=1.6))
    per = OrderedDict((p, {"HIGH": 0, "MEDIUM": 0}) for p in D["platforms"])
    for f in D["findings"]:
        per.setdefault(f["platform"], {"HIGH": 0, "MEDIUM": 0})[f["severity"]] += 1
    pw, y = (W - 80 - (len(per) - 1) * 20) / len(per), 276
    for i, (p, c) in enumerate(per.items()):
        x = 40 + i * (pw + 20)
        n = c["HIGH"] + c["MEDIUM"]
        s.body.append(f'<rect x="{f2(x + .5)}" y="{y + .5}" width="{f2(pw - 1)}" height="91" rx="14" fill="{C["chip"]}" stroke="{C["chipLine"]}"/>')
        mono = {"Code4rena": "C4", "Sherlock": "SH", "Cantina": "CA"}.get(p, p[:2].upper())
        s.body.append(f'<rect x="{f2(x + 20.5)}" y="{y + 23.5}" width="45" height="45" rx="11" fill="#1A1E24" stroke="#2C323A"/>')
        s.body.append(s.text(x + 43, y + 51.5, mono, "jb800", 15, C["text"], anchor="middle"))
        s.body.append(s.text(x + 82, y + 40, p, "sg600", 20, C["text"]))
        s.body.append(s.runs(x + 82, y + 61, [(f"{n} FINDINGS", "jb600", 11, "#7D858F", 1.6), ("   ", "jb600", 11, C["dim"], 0),
                                            (f"{c['HIGH']}H", "jb700", 11, C["high"], 1.2), (" · ", "jb600", 11, C["dim"], 0),
                                            (f"{c['MEDIUM']}M", "jb700", 11, C["medium"], 1.2)]))
        bx0, by0, bw = x + 82, y + 72, pw - 106
        unit = bw / max(1, n)
        s.body.append(f'<rect x="{f2(bx0)}" y="{by0}" width="{f2(bw)}" height="4" rx="2" fill="#1C2026"/>')
        bc = s.id("pb")
        s.defs.append(f'<clipPath id="{bc}"><rect x="{f2(bx0)}" y="{by0}" width="{f2(bw)}" height="4" rx="2"/></clipPath>')
        gap = 2 if c["HIGH"] and c["MEDIUM"] else 0
        segs = f'<rect x="{f2(bx0)}" y="{by0}" width="{f2(c["HIGH"] * unit)}" height="4" fill="{C["high"]}"/>'
        segs += f'<rect x="{f2(bx0 + c["HIGH"] * unit + gap)}" y="{by0}" width="{f2(max(0, c["MEDIUM"] * unit - gap))}" height="4" fill="{C["medium"]}"/>'
        s.body.append(f'<g clip-path="url(#{bc})">{segs}</g>')
    card_end(s, 20)
    return s.save("stack.svg")


# ── 8. report standard ───────────────────────────────────────────────────────
def build_report_standard(D):
    W, H = 1200, 326
    items = [("file-search", "Detailed", "Clear summary, root cause and a reproducible test case for every finding."),
             ("trophy", "Contest-proven", "Accepted on Code4rena, Sherlock and Cantina, in public and private contests."),
             ("wrench", "Audit-ready", "Severity, impact and a concrete remediation path the team can ship.")]
    s = SVG(W, H, "Report standard — " + " ".join(f"{t}: {b}" for _, t, b in items))
    card_start(s, 20, glows=[(1200, 326, 560, C["accent"], .07)])
    section_header(s, 40, 46, "05", "REPORT STANDARD", "What every report ships with",
                   "Written for the engineers who verify the bug and ship the fix")
    cw, y = (W - 80 - 40) / 3, 168
    for i, (ico, title, body) in enumerate(items):
        x = 40 + i * (cw + 20)
        s.body.append(f'<rect x="{f2(x + .5)}" y="{y + .5}" width="{f2(cw - 1)}" height="127" rx="14" fill="{C["chip"]}" stroke="{C["chipLine"]}"/>')
        s.body.append(f'<rect x="{f2(x + 22.5)}" y="{y + 22.5}" width="41" height="41" rx="10" fill="{C["accent"]}" fill-opacity=".08" stroke="{C["accent"]}" stroke-opacity=".3"/>')
        s.body.append(icon(ico, x + 33, y + 33, 21, C["accent"], sw=1.9))
        s.body.append(s.text(x + 78, y + 49, title, "sg600", 20, C["text"]))
        s.body.append(s.text(x + cw - 22, y + 48, f"0{i + 1}", "jb600", 12, C["dim"], anchor="end", ls=1.5))
        for j, ln in enumerate(wrap(body, "sg400", 15.5, cw - 46, 2)):
            s.body.append(s.text(x + 23, y + 90 + j * 22, ln, "sg400", 15.5, C["muted"]))
    card_end(s, 20)
    return s.save("report-standard.svg")


# ── 9. contact ───────────────────────────────────────────────────────────────
def build_contact(D):
    W, H, RX = 1200, 236, 20
    email = D["links"]["email"]
    s = SVG(W, H, f"Open to security research roles and private audits — {email}")
    card_start(s, RX, glows=[(0, 0, 560, C["accent"], .12), (1200, 236, 460, C["high"], .05)])
    s.body.append(s.text(40, 52, "06 — CONTACT", "jb600", 13, C["accent"], ls=2.6))
    s.body.append(s.text(39, 98, "Open to security research roles", "sg700", 34, C["text"], ls=-.5))
    s.body.append(s.runs(39, 140, [("& private audits", "sg700", 34, C["accent"], -.5)]))
    s.body.append(icon("mail", 40, 168, 20, C["muted"], sw=1.9))
    s.body.append(s.text(70, 184, email, "jb600", 16, C["text2"], ls=.4))
    bw, bh, bx, by = 230, 54, W - 40 - 230, 92
    g, sh, cp = s.id("bg2"), s.id("bsh"), s.id("bcp")
    s.defs.append(f'<linearGradient id="{g}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8ADCF0"/><stop offset="1" stop-color="{C["accent"]}"/></linearGradient>')
    s.defs.append(f'<linearGradient id="{sh}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    s.defs.append(f'<clipPath id="{cp}"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="14"/></clipPath>')
    s.body.append(f'<rect x="{bx - 6}" y="{by - 6}" width="{bw + 12}" height="{bh + 12}" rx="18" fill="{C["accent"]}" opacity=".12">'
                  f'<animate attributeName="opacity" values=".06;.2;.06" dur="3s" repeatCount="indefinite"/></rect>')
    s.body.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="14" fill="url(#{g})"/>')
    s.body.append(f'<g clip-path="url(#{cp})"><rect y="{by}" width="70" height="{bh}" fill="url(#{sh})" transform="skewX(-20)">'
                  f'<animate attributeName="x" values="{bx - 60};{bx + bw + 120};{bx + bw + 120}" keyTimes="0;.3;1" dur="4.5s" repeatCount="indefinite"/></rect></g>')
    s.body.append(s.text(bx + 30, by + 33, "GET IN TOUCH", "jb800", 14, "#071216", ls=2))
    s.body.append(icon("arrow-up-right", bx + bw - 44, by + 15, 24, "#071216", sw=2.4))
    s.body.append(s.text(W - 40, 212, f"{D['links']['site'].split('//')[1]}  ·  {D['tagline'][0].lower() + D['tagline'][1:]}", "jb500", 12, C["dim"], anchor="end", ls=1.4))
    # rotating highlight around the border
    bd = s.id("bd")
    s.defs.append(f'<linearGradient id="{bd}" gradientUnits="userSpaceOnUse" x1="0" y1="{H / 2}" x2="{W}" y2="{H / 2}">'
                  f'<stop offset="0" stop-color="{C["accent"]}" stop-opacity="0"/><stop offset=".42" stop-color="{C["accent"]}" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="{C["accent2"]}" stop-opacity="1"/><stop offset=".58" stop-color="{C["accent"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{C["accent"]}" stop-opacity="0"/>'
                  f'<animateTransform attributeName="gradientTransform" type="rotate" from="0 {W / 2} {H / 2}" to="360 {W / 2} {H / 2}" dur="7s" repeatCount="indefinite"/></linearGradient>')
    card_end(s, RX, highlight=False)
    s.body.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RX - 1}" stroke="url(#{bd})" stroke-width="1.6"/>')
    return s.save("contact.svg")


# ── README ───────────────────────────────────────────────────────────────────
def img(src, alt, width=None, height=None, align=None):
    w = f' width="{width}"' if width else ""
    h = f' height="{height}"' if height else ""
    a = f' align="{align}"' if align else ""
    return f'<img src="{src}"{w}{h}{a} alt="{esc(alt)}"/>'


def build_readme(D, S, cards):
    L = D["links"]
    out = ["<!-- Generated by tools/build_assets.py — edit tools/profile.json and re-run instead of editing by hand. -->", ""]
    banner_alt = f"{D['handle']} — {D['roles'][0]} · {D['roles'][1]}. {D['tagline']}."
    out.append(f'<p align="center"><a href="{L["site"]}">{img("assets/banner.svg", banner_alt, "100%")}</a></p>')
    out.append("")
    out.append('<p align="center">')
    for href, src, alt in [(L["site"], "assets/nav/site.svg", "Website"), (L["findings"], "assets/nav/findings.svg", "Findings"),
                           (L["contests"], "assets/nav/contests.svg", "Contests"), (f"mailto:{L['email']}", "assets/nav/email.svg", "Email"),
                           (L["linkedin"], "assets/nav/linkedin.svg", "LinkedIn")]:
        out.append(f'  <a href="{href}">{img(src, alt, height=40)}</a>')
    out.append("</p>")
    out.append("")
    st = D["stats"]
    stats_alt = (f"{S['high']} high and {S['medium']} medium severity findings · {st['contests']} contests ({st['contests_note']}) · "
                 f"{st['tvl']} TVL secured · best rank {st['best_rank']} ({st['best_rank_note']})")
    out.append(f'<p align="center"><a href="{L["site"]}">{img("assets/stats.svg", stats_alt, "100%")}</a></p>')
    out.append("")
    header_alt = f"Findings: {S['high']} high, {S['medium']} medium, {S['total']} public"
    out.append(f'<p align="center"><a href="{L["findings"]}">{img("assets/findings/header.svg", header_alt, "100%")}</a></p>')
    out.append("")

    def grid(items):
        rows = ['<p align="center">']
        for rel, f in items:
            href = f["url"] or L["findings"]
            alt = f"{f['severity'].title()}: {f['protocol']} — {f['title']}"
            rows.append(f'  <a href="{href}">{img(rel, alt, "49%")}</a>')
        rows.append("</p>")
        return rows

    highs = [(rel, f) for rel, f in cards if f["severity"] == "HIGH"]
    meds = [(rel, f) for rel, f in cards if f["severity"] != "HIGH"]
    out += grid(highs)
    out.append("")
    out.append("<details>")
    toggle_alt = f"{S['medium']} medium-severity findings, click to expand"
    # The <a name> wrapper stops GitHub from turning the image into a link to the SVG file,
    # so clicking anywhere on the bar expands the section.
    out.append(f'<summary><a name="medium-findings">{img("assets/findings/medium-toggle.svg", toggle_alt, "96%", align="middle")}</a></summary>')
    out.append("<br/>")
    out.append("")
    out += grid(meds)
    out.append("")
    out.append("</details>")
    out.append("")
    note_alt = f"Some findings are private and not listed. Full, up-to-date list at {L['findings'].split('//')[1]}"
    out.append(f'<p align="center"><a href="{L["findings"]}">{img("assets/findings/note.svg", note_alt, "100%")}</a></p>')
    out.append("")
    classes = OrderedDict()
    for f in D["findings"]:
        classes[f["class"]] = classes.get(f["class"], 0) + 1
    protos = list(S["protocols"]) + D["extra_protocols"]
    sections = [
        ("assets/attack-surface.svg", L["findings"], "Attack surface: " + ", ".join(f"{k} ({v})" for k, v in classes.items())),
        ("assets/protocols.svg", L["contests"], "Protocols secured: " + ", ".join(protos)),
        ("assets/stack.svg", L["contests"], "Ecosystems: " + ", ".join(e["name"] for e in D["ecosystems"]) + ". Platforms: " + ", ".join(D["platforms"])),
        ("assets/report-standard.svg", L["findings"], "Report standard: detailed, contest-proven, audit-ready"),
    ]
    for src, href, alt in sections:
        out.append(f'<p align="center"><a href="{href}">{img(src, alt, "100%")}</a></p>')
        out.append("")
    out.append(f'<p align="center"><a href="mailto:{L["email"]}">{img("assets/contact.svg", "Open to security research roles and private audits — " + L["email"], "100%")}</a></p>')
    out.append("")
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))


def main():
    D = json.load(open(os.path.join(HERE, "profile.json"), encoding="utf-8"))
    S = stats_of(D)
    os.makedirs(ASSETS, exist_ok=True)
    build_banner(D, S)
    build_button(D["links"]["site"].split("//")[1], "globe", "nav/site.svg", upper=False)
    build_button("Findings", "crosshair", "nav/findings.svg", primary=True)
    build_button("Contests", "trophy", "nav/contests.svg")
    build_button("Email", "mail", "nav/email.svg")
    build_button("LinkedIn", "linkedin", "nav/linkedin.svg")
    build_stats(D, S)
    build_findings_header(D, S)
    cards, hi, me = [], 0, 0
    for idx, f in enumerate(D["findings"]):
        if f["severity"] == "HIGH":
            hi += 1
            rel = f"findings/high-{hi:02d}.svg"
        else:
            me += 1
            rel = f"findings/medium-{me:02d}.svg"
        build_finding_card(f, rel, idx)
        cards.append(("assets/" + rel, f))
    build_toggle(S)
    build_note(D)
    build_attack_surface(D, S)
    build_protocols(D, S)
    build_stack(D, S)
    build_report_standard(D)
    build_contact(D)
    build_readme(D, S, cards)
    total = sum(os.path.getsize(os.path.join(dp, fn)) for dp, _, fns in os.walk(ASSETS) for fn in fns)
    print(f"wrote README.md and {sum(len(fns) for _, _, fns in os.walk(ASSETS))} assets ({total / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
