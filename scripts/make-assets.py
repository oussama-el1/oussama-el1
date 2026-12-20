#!/usr/bin/env python3
"""Builds the SVG pieces of this profile README, in the style of oussamaelhadraoui.dev:
paper sheets, tape, a yellow marker, stickers and a small animated terminal.

Each SVG carries the subset of the fonts it uses (GitHub shows README SVGs as images,
so they can't load web fonts). Usage:

  make-assets.py <fonts dir> <portfolio dir> <out dir>
"""
import base64
import io
import math
import random
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageFont

FONTS, PF, OUT = (Path(a) for a in sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)

PAPER, DESK, SHEET, PAPER2 = "#ebe4d5", "#d9ceb8", "#fbf8f1", "#f4efe4"
INK, INK_SOFT, MUTED = "#141414", "#3b3a36", "#6d685d"
YELLOW, RED, BLUE, GREEN, PINK, KRAFT = "#f5df4d", "#e04b2c", "#3b5bdb", "#2f9e6e", "#f2a7c3", "#c9a878"
TAPE = "rgba(236,226,196,.82)"

# family -> (ttf file, variable-font weight or None)
FAMILIES = {
    "anton": ("Anton-Regular.ttf", None),
    "serif": ("InstrumentSerif-Regular.ttf", None),
    "serif-i": ("InstrumentSerif-Italic.ttf", None),
    "mono": ("JetBrainsMono.ttf", 400),
    "mono-b": ("JetBrainsMono.ttf", 760),
    "hand": ("Caveat.ttf", 600),
    "marker": ("PermanentMarker-Regular.ttf", None),
}
_ttf_cache = {}


def _static_ttf(fam):
    """The font as a static TTF (variable fonts pinned to one weight)."""
    if fam not in _ttf_cache:
        file, wght = FAMILIES[fam]
        f = TTFont(FONTS / file)
        if wght and "fvar" in f:
            f = instancer.instantiateVariableFont(f, {"wght": wght})
        buf = io.BytesIO()
        f.save(buf)
        _ttf_cache[fam] = buf.getvalue()
    return _ttf_cache[fam]


def measure(fam, size, text):
    return ImageFont.truetype(io.BytesIO(_static_ttf(fam)), size).getlength(text)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.parts, self.used, self.css = [], {}, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, fam, size, fill=INK, anchor="start", extra="", spacing=0):
        self.used.setdefault(fam, set()).update(s)
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" class="f-{fam}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}"{ls} {extra}>{esc(s)}</text>')

    def fonts_css(self):
        out = []
        for fam, chars in self.used.items():
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["kern", "liga"]
            opts.name_IDs = []
            sub = subset.Subsetter(opts)
            font = TTFont(io.BytesIO(_static_ttf(fam)))
            sub.populate(text="".join(sorted(chars)) + " ")
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff"
            font.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(f'@font-face{{font-family:"p-{fam}";src:url(data:font/woff;base64,{b64}) format("woff")}}'
                       f'.f-{fam}{{font-family:"p-{fam}"}}')
        return "".join(out)

    def save(self, name, title):
        body = "\n".join(self.parts)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" xml:space="preserve">'
               f'<title>{esc(title)}</title>'
               f'<style>text{{white-space:pre}}{self.fonts_css()}{"".join(self.css)}</style>'
               f'<defs>{DEFS}</defs>{body}</svg>')
        (OUT / name).write_text(svg)
        print(f"{name}: {len(svg) // 1024} KB")


DEFS = """
<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%">
  <feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#281e0a" flood-opacity=".22"/>
</filter>
<filter id="shadow-s" x="-10%" y="-10%" width="120%" height="130%">
  <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#281e0a" flood-opacity=".25"/>
</filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/>
  <feColorMatrix values="0 0 0 0 .2  0 0 0 0 .15  0 0 0 0 .08  0 0 0 .09 0"/></filter>
"""


def image_b64(path, size, crop_box=None, fmt="JPEG", quality=82):
    im = Image.open(path).convert("RGBA" if fmt == "PNG" else "RGB")
    if crop_box == "cover":                       # fill size, cropping the overflow (centred)
        tw, th = size
        r = max(tw / im.width, th / im.height)
        im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        l, t = (im.width - tw) // 2, (im.height - th) // 2
        im = im.crop((l, t, l + tw, t + th))
    else:
        im.thumbnail(size, Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, fmt, quality=quality, optimize=True) if fmt == "JPEG" else im.save(buf, fmt, optimize=True)
    mime = "jpeg" if fmt == "JPEG" else "png"
    return f"data:image/{mime};base64,{base64.b64encode(buf.getvalue()).decode()}", im.size


def tape(s, x, y, w=120, h=30, rot=0):
    s.add(f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w}" height="{h}" fill="{TAPE}" '
          f'transform="rotate({rot} {x} {y})"/>')


def holes(s, x, ys, fill=DESK):
    for y in ys:
        s.add(f'<circle cx="{x}" cy="{y}" r="11" fill="{fill}" stroke="#c4b79c" stroke-width="1.5"/>')


def star_points(cx, cy, ro, ri, n=12, rot=0.0):
    pts = []
    for k in range(n * 2):
        r = ro if k % 2 == 0 else ri
        a = rot + math.pi * k / n
        pts.append(f"{cx + math.cos(a) * r:.1f},{cy + math.sin(a) * r:.1f}")
    return " ".join(pts)


def terminal(s, x, y, w, h, title, lines, size=15, animate=False, lh=None):
    """A dark terminal window. lines: list of [(text, colour), ...]."""
    lh = lh or size * 1.55
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#161616"/>')
    s.add(f'<path d="M{x} {y + 10} a10 10 0 0 1 10 -10 h{w - 20} a10 10 0 0 1 10 10 v24 h-{w} z" fill="#262626"/>')
    for i, c in enumerate(("#e04b2c", "#f5df4d", "#2f9e6e")):
        s.add(f'<circle cx="{x + 20 + i * 18}" cy="{y + 17}" r="5.5" fill="{c}"/>')
    s.text(x + 82, y + 22, title, "mono", 13, "#8d8a82")
    ty = y + 34 + lh
    for i, parts in enumerate(lines):
        cls = f' class="ln ln{i}"' if animate else ""
        s.add(f"<g{cls}>")
        cx = x + 18
        for text, col in parts:
            fam = "mono-b" if col == YELLOW and text.strip().endswith(("$", "$>")) else "mono"
            s.text(cx, ty, text, fam, size, col)
            cx += measure(fam, size, text)
        s.add("</g>")
        ty += lh
    return ty


# ======================================================================== hero
def hero():
    W, H = 1280, 560
    s = Svg(W, H)
    s.add(f'<rect width="{W}" height="{H}" rx="18" fill="{DESK}"/>')
    s.add(f'<rect width="{W}" height="{H}" rx="18" filter="url(#grain)"/>')
    # the main sheet
    s.add('<g transform="rotate(-1.1 640 280)">')
    s.add(f'<rect x="54" y="46" width="1172" height="468" fill="{SHEET}" filter="url(#shadow)"/>')
    s.add(f'<rect x="54" y="46" width="1172" height="468" filter="url(#grain)" opacity=".7"/>')
    s.add(f'<line x1="122" y1="46" x2="122" y2="514" stroke="{RED}" stroke-width="2" opacity=".55"/>')
    holes(s, 88, (130, 280, 430))
    s.text(150, 106, "SOFTWARE ENGINEER · 1337 (42 NETWORK) · ALX AFRICA", "mono-b", 14, RED, spacing=2.4)
    s.text(146, 192, "OUSSAMA EL HADRAOUI", "anton", 78, INK, spacing=1)
    # headline: FROM THE button TO THE server.
    x, y = 150.0, 282.0
    pieces = [("FROM THE  ", "anton", 50, INK), ("button", "serif-i", 60, INK), (" TO THE ", "anton", 50, INK),
              ("server.", "serif-i", 60, INK)]
    for text, fam, size, col in pieces:
        wdt = measure(fam, size, text)
        if text == "server.":
            s.add(f'<path d="M{x - 6:.0f} {y - 30} l{wdt + 14:.0f} -6 l2 34 l-{wdt + 16:.0f} 6 z" fill="{YELLOW}" opacity=".95"/>')
        if text == "button":
            s.add(f'<rect x="{x - 4:.0f}" y="{y - 44}" width="{wdt + 10:.0f}" height="56" rx="12" fill="none" '
                  f'stroke="{INK}" stroke-width="2.5" stroke-dasharray="7 6"/>')
        s.text(x, y, text, fam, size, col)
        x += wdt + (10 if text == "button" else 0)
    s.text(150, 344, "I build web apps end to end, from the React button to the NestJS API,", "serif", 27, INK_SOFT)
    s.text(150, 378, "and work one layer down in C/C++ systems programming on Linux.", "serif", 27, INK_SOFT)
    # pills
    px = 150
    for label, bg in (("full-stack web", YELLOW), ("back end & APIs", PAPER2), ("C/C++ systems", PAPER2), ("Docker · Linux", PAPER2)):
        wdt = measure("mono-b", 14, label) + 28
        s.add(f'<rect x="{px + 3}" y="{410 + 3}" width="{wdt:.0f}" height="34" rx="17" fill="{INK}"/>')
        s.add(f'<rect x="{px}" y="410" width="{wdt:.0f}" height="34" rx="17" fill="{bg}" stroke="{INK}" stroke-width="2"/>')
        s.text(px + wdt / 2, 432, label, "mono-b", 14, INK, "middle")
        px += wdt + 14
    s.text(150, 486, "open to a software engineering internship · Morocco / remote", "hand", 26, BLUE)
    s.add("</g>")
    tape(s, 360, 52, 150, 32, -4)
    tape(s, 770, 58, 130, 30, 5)
    # polaroid with the portrait
    src, _ = image_b64(PF / "assets/me/photo.jpg", (236, 236), "cover", quality=80)
    s.add('<g transform="rotate(4.5 1030 190)">')
    s.add(f'<rect x="905" y="66" width="262" height="300" fill="#fff" filter="url(#shadow)"/>')
    s.add(f'<image x="918" y="79" width="236" height="236" href="{src}" preserveAspectRatio="xMidYMid slice"/>')
    s.text(1036, 350, "hi, that's me", "hand", 30, INK, "middle")
    s.add("</g>")
    tape(s, 1040, 70, 110, 28, -6)
    # "say hi!" sticker
    s.add('<g transform="rotate(-12 1196 104)">')
    s.add(f'<polygon points="{star_points(1196, 104, 50, 40, 14)}" fill="{RED}" stroke="{INK}" stroke-width="2.5"/>')
    s.text(1196, 112, "say hi!", "marker", 19, "#fff", "middle")
    s.add("</g>")
    # the little terminal, typing in a loop
    s.add('<g transform="rotate(-1.6 1050 450)" filter="url(#shadow-s)">')
    terminal(s, 860, 386, 360, 162, "guest@oussama — zsh", [
        [("$ ", YELLOW), ("whoami", "#f4efe4")],
        [("oussama el hadraoui", "#c9c5ba")],
        [("$ ", YELLOW), ("cat status", "#f4efe4")],
        [("● ", GREEN), ("open to internships", "#c9c5ba")],
    ], size=15, animate=True, lh=23)
    s.text(878, 537, "$", "mono-b", 15, YELLOW)
    s.add(f'<rect class="cursor" x="896" y="524" width="9" height="16" fill="{YELLOW}"/>')
    s.add("</g>")
    s.css.append(
        ".ln{opacity:0;animation:show 9s infinite}"
        ".ln0{animation-delay:.3s}.ln1{animation-delay:1.3s}.ln2{animation-delay:2.4s}.ln3{animation-delay:3.4s}"
        "@keyframes show{0%{opacity:0}4%{opacity:1}80%{opacity:1}86%{opacity:0}100%{opacity:0}}"
        ".cursor{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
        "@media (prefers-reduced-motion:reduce){.ln{animation:none;opacity:1}.cursor{animation:none}}")
    s.save("hero.svg", "Oussama El Hadraoui, software engineer. From the button to the server: web apps end to end, "
                       "and C/C++ systems programming on Linux. Open to a software engineering internship.")


# ======================================================================== section titles
def section_title(name, italic, big, note_left, note_right, count=None):
    W, H = 1280, 130
    s = Svg(W, H)
    s.add(f'<rect width="{W}" height="{H}" rx="16" fill="{PAPER}"/>')
    s.add(f'<rect width="{W}" height="{H}" rx="16" filter="url(#grain)"/>')
    wi = measure("serif-i", 64, italic + " ")
    wb = measure("anton", 74, big)
    total = wi + wb
    x0 = (W - total) / 2
    s.text(x0, 92, italic, "serif-i", 64, INK)
    bx = x0 + wi
    s.add(f'<path d="M{bx - 8:.0f} 70 l{wb + 16:.0f} -5 l2 30 l-{wb + 18:.0f} 5 z" fill="{YELLOW}"/>')
    s.text(bx, 96, big, "anton", 74, INK, spacing=1)
    if count:
        s.text(bx + wb + 10, 44, count, "mono", 16, MUTED)
    s.text(70, 58, note_left[0], "mono", 13, MUTED)
    s.text(70, 78, note_left[1], "mono", 13, MUTED)
    s.text(W - 70, 58, note_right[0], "mono", 13, MUTED, "end")
    s.text(W - 70, 78, note_right[1], "mono", 13, MUTED, "end")
    s.save(name, f"{italic} {big}")


# ======================================================================== project cards
CARD_W, CARD_H = 640, 560


def card(name, title, tags, desc, board, rot, tape_side, live=None, accent=YELLOW):
    s = Svg(CARD_W, CARD_H)
    cx, cy = CARD_W / 2, CARD_H / 2
    s.add(f'<g transform="rotate({rot} {cx} {cy})">')
    s.add(f'<rect x="26" y="26" width="{CARD_W - 52}" height="{CARD_H - 52}" fill="{SHEET}" filter="url(#shadow)"/>')
    s.add(f'<rect x="26" y="26" width="{CARD_W - 52}" height="{CARD_H - 52}" filter="url(#grain)" opacity=".6"/>')
    bx, by, bw, bh = 52, 52, CARD_W - 104, 300
    board(s, bx, by, bw, bh)
    if live:
        lw = measure("mono-b", 14, live) + 46
        s.add(f'<g transform="rotate(-3 {bx + 20 + lw / 2} {by + bh - 6})">')
        s.add(f'<rect x="{bx + 18 + 4}" y="{by + bh - 26 + 4}" width="{lw:.0f}" height="38" rx="19" fill="{INK}"/>')
        s.add(f'<rect x="{bx + 18}" y="{by + bh - 26}" width="{lw:.0f}" height="38" rx="19" fill="{YELLOW}" stroke="{INK}" stroke-width="2.5"/>')
        s.add(f'<circle cx="{bx + 38}" cy="{by + bh - 7}" r="5.5" fill="{RED}" class="pulse"/>')
        s.text(bx + 52, by + bh - 2, live, "mono-b", 14, INK)
        s.add("</g>")
        s.css.append(".pulse{animation:pulse 1.6s ease-in-out infinite}@keyframes pulse{50%{opacity:.25}}"
                     "@media (prefers-reduced-motion:reduce){.pulse{animation:none}}")
    s.add(f'<rect x="{CARD_W - 92}" y="{by + bh - 30}" width="40" height="40" fill="{accent}" '
          f'transform="rotate(8 {CARD_W - 72} {by + bh - 10})" stroke="{INK}" stroke-width="2"/>')
    s.text(52, 424, title, "anton", 44, INK, spacing=.5)
    s.text(52, 452, tags.upper(), "mono", 13, MUTED, spacing=1.2)
    y = 488
    for line in desc:
        s.text(52, y, line, "serif", 23, INK_SOFT)
        y += 28
    s.add("</g>")
    tx = {"l": 150, "r": CARD_W - 150, "c": CARD_W / 2}[tape_side]
    tape(s, tx, 34, 120, 30, -5 if tape_side == "l" else 5)
    s.save(f"card-{name}.svg", f"{title}: {tags}. {' '.join(desc)}")


def board_image(path):
    def draw(s, x, y, w, h):
        src, _ = image_b64(path, (w * 2, h * 2), "cover", quality=74)
        s.add(f'<rect x="{x - 2}" y="{y - 2}" width="{w + 4}" height="{h + 4}" fill="{INK}"/>')
        s.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{src}" preserveAspectRatio="xMidYMid slice"/>')
    return draw


def board_browser(path, url):
    def draw(s, x, y, w, h):
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="{INK}" stroke-width="2"/>')
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="8" fill="#efeae0"/>')
        for i, c in enumerate(("#e04b2c", "#f5df4d", "#2f9e6e")):
            s.add(f'<circle cx="{x + 18 + i * 16}" cy="{y + 15}" r="5" fill="{c}"/>')
        s.add(f'<rect x="{x + 80}" y="{y + 7}" width="{w - 110}" height="17" rx="8" fill="#fff"/>')
        s.text(x + 92, y + 20, url, "mono", 12, MUTED)
        src, _ = image_b64(path, (w * 2, (h - 30) * 2), "cover", quality=74)
        s.add(f'<image x="{x + 1}" y="{y + 30}" width="{w - 2}" height="{h - 31}" href="{src}" preserveAspectRatio="xMidYMid slice"/>')
    return draw


def board_term(title, lines, size=15):
    def draw(s, x, y, w, h):
        terminal(s, x, y, w, h, title, lines, size=size, lh=size * 1.6)
    return draw


def board_inception(s, x, y, w, h):
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{KRAFT}" stroke="{INK}" stroke-width="2"/>')
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#grain)"/>')
    s.text(x + 16, y + 28, "docker compose · network: inception", "mono", 13, INK_SOFT)
    boxes = [("NGINX", ":443 · TLS 1.3", YELLOW), ("WORDPRESS", "php-fpm :9000", SHEET), ("MARIADB", ":3306", SHEET)]
    bw, bh2, gap = 140, 92, (w - 3 * 140 - 40) / 2
    xs = [x + 20 + i * (bw + gap) for i in range(3)]
    by = y + 70
    s.text(x + 20, by - 14, "you ─ https ─▶", "hand", 22, INK)
    for (name, sub, col), bx in zip(boxes, xs):
        s.add(f'<rect x="{bx + 4}" y="{by + 4}" width="{bw}" height="{bh2}" rx="8" fill="{INK}"/>')
        s.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh2}" rx="8" fill="{col}" stroke="{INK}" stroke-width="2.5"/>')
        s.text(bx + bw / 2, by + 44, name, "anton", 26, INK, "middle")
        s.text(bx + bw / 2, by + 70, sub, "mono", 12, INK_SOFT, "middle")
    for a, b in ((xs[0] + bw, xs[1]), (xs[1] + bw, xs[2])):
        s.add(f'<line x1="{a + 6}" y1="{by + bh2 / 2}" x2="{b - 8}" y2="{by + bh2 / 2}" stroke="{INK}" stroke-width="3"/>')
        s.add(f'<polygon points="{b - 8},{by + bh2 / 2 - 7} {b},{by + bh2 / 2} {b - 8},{by + bh2 / 2 + 7}" fill="{INK}"/>')
    vy = by + bh2 + 56
    for (label, bx) in (("wordpress files", xs[1]), ("database", xs[2])):     # volumes
        cxv = bx + bw / 2
        s.add(f'<line x1="{cxv}" y1="{by + bh2 + 4}" x2="{cxv}" y2="{vy - 14}" stroke="{INK}" stroke-width="2" stroke-dasharray="5 5"/>')
        s.add(f'<ellipse cx="{cxv}" cy="{vy + 26}" rx="52" ry="12" fill="{PAPER2}" stroke="{INK}" stroke-width="2"/>')
        s.add(f'<rect x="{cxv - 52}" y="{vy - 4}" width="104" height="30" fill="{PAPER2}"/>')
        s.add(f'<line x1="{cxv - 52}" y1="{vy - 4}" x2="{cxv - 52}" y2="{vy + 26}" stroke="{INK}" stroke-width="2"/>')
        s.add(f'<line x1="{cxv + 52}" y1="{vy - 4}" x2="{cxv + 52}" y2="{vy + 26}" stroke="{INK}" stroke-width="2"/>')
        s.add(f'<ellipse cx="{cxv}" cy="{vy - 4}" rx="52" ry="12" fill="{SHEET}" stroke="{INK}" stroke-width="2"/>')
        s.text(cxv, vy + 54, label, "mono", 12, INK, "middle")
    s.text(xs[0] + bw / 2, vy + 30, "one container each", "hand", 22, INK, "middle")


def cards():
    Y, W_, G, R, M, P = YELLOW, "#f4efe4", GREEN, "#ff8a75", "#8d8a82", "#9ec5ff"
    card("evalune", "EVALUNE", "full-stack · TypeScript · NestJS · React · PostgreSQL",
         ["Live online exam platform, my final 42 project.", "Spec, auth, orgs and real-time notifications."],
         board_browser(PF / "assets/evalune/cover.webp", "evalune.me"), -1.0, "l", live="LIVE · evalune.me")
    card("webserv", "HTTP SERVER", "C++98 · networking · HTTP/1.1 · CGI · Linux",
         ["An NGINX-like web server, written from scratch.", "Event-driven: one process, many clients."],
         board_term("webserv — guest@lab", [
             [("$ ", Y), ("http GET /", W_)],
             [("HTTP/1.1 ", M), ("200 OK", G)],
             [("$ ", Y), ("http POST /uploads note.txt", W_)],
             [("HTTP/1.1 ", M), ("201 Created", G)],
             [("$ ", Y), ("http DELETE /", W_)],
             [("HTTP/1.1 ", M), ("405 Method Not Allowed", R)],
             [("$ ", Y), ("http GET /cgi-bin/hello.sh", W_)],
             [("HTTP/1.1 ", M), ("200 OK", G), ("  (CGI)", M)],
         ]), 0.9, "r", live="RUN IT LIVE · in your browser", accent=GREEN)
    card("minishell", "UNIX SHELL", "C · Unix · Linux · process management",
         ["A Bash-like shell, built in a pair.", "I wrote execution: pipes, redirections, signals."],
         board_term("minishell — guest@lab", [
             [("minishell$> ", Y), ("cat nums | sort -n | tail -2", W_)],
             [("99", W_)], [("1337", W_)],
             [("minishell$> ", Y), ("echo hi > out && cat out", W_)],
             [("hi", W_)],
             [("minishell$> ", Y), ("sleep 100", W_)],
             [("^C", R)],
             [("minishell$> ", Y), ("echo $?", W_), ("   130", M)],
         ]), -0.8, "l", live="RUN IT LIVE · in your browser", accent=PINK)
    card("cub3d", "CUB3D", "C · 3D graphics · raycasting · MLX42 · WebAssembly",
         ["A first-person 3D engine, built in a pair.", "I wrote the engine. Playable in the browser."],
         board_image(PF / "assets/cub3d-cover.webp"), 1.1, "r", live="PLAY IT · in your browser", accent=RED)
    card("inception", "DOCKER INFRA", "Docker · Docker Compose · NGINX · TLS · MariaDB",
         ["NGINX with TLS in front of WordPress", "and MariaDB, each in its own container."],
         board_inception, -1.1, "l", accent=BLUE)
    card("booking", "EVENT BOOKING API", "Node.js · Express · MongoDB · Redis · Bull · JWT",
         ["JWT auth with Redis logout, tickets, seats,", "QR codes and emails through a queue."],
         board_term("event-booking-api — zsh", [
             [("$ ", Y), ("curl -X POST :3000/api/tickets", W_)],
             [("{", W_)],
             [('  "seat": ', Y), ('"B12"', G), (",", W_)],
             [('  "status": ', Y), ('"confirmed"', G), (",", W_)],
             [('  "qrCode": ', Y), ('"data:image/png…"', G)],
             [("}", W_)],
             [("$ ", Y), ("curl -X POST :3000/api/auth/logout", W_)],
             [("→ token added to the Redis deny-list", M)],
         ], size=14), 0.8, "r", accent=KRAFT)


# ======================================================================== toolbox
def toolbox():
    W, H = 1280, 540
    s = Svg(W, H)
    s.add(f'<g transform="rotate(-.6 640 270)">')
    s.add(f'<rect x="30" y="30" width="{W - 60}" height="{H - 60}" fill="{KRAFT}" filter="url(#shadow)"/>')
    s.add(f'<rect x="30" y="30" width="{W - 60}" height="{H - 60}" filter="url(#grain)"/>')
    groups = [
        ("languages", ["C", "C++", "TypeScript", "JavaScript", "Python", "SQL", "Bash"], YELLOW),
        ("back end & data", ["NestJS", "Node.js", "Express", "REST", "Socket.IO", "PostgreSQL", "Prisma", "MongoDB",
                             "MariaDB", "Redis"], SHEET),
        ("front end", ["React", "Vite", "Tailwind CSS", "HTML", "CSS"], PINK),
        ("systems & devops", ["Linux", "Docker", "Docker Compose", "NGINX", "TLS", "Git", "Make", "Networking",
                              "Multithreading"], "#cfe0ff"),
    ]
    rnd = random.Random(3)
    y = 104
    for label, items, col in groups:
        s.text(70, y + 6, label, "hand", 32, INK)
        x = 310
        for it in items:
            wdt = measure("mono-b", 16, it) + 30
            if x + wdt > W - 70:
                y += 52
                x = 310
            r = rnd.uniform(-2.2, 2.2)
            s.add(f'<g transform="rotate({r:.1f} {x + wdt / 2:.0f} {y})">')
            s.add(f'<rect x="{x + 3}" y="{y - 19 + 3}" width="{wdt:.0f}" height="38" rx="6" fill="{INK}"/>')
            s.add(f'<rect x="{x}" y="{y - 19}" width="{wdt:.0f}" height="38" rx="6" fill="{col}" stroke="{INK}" stroke-width="2"/>')
            s.text(x + wdt / 2, y + 6, it, "mono-b", 16, INK, "middle")
            s.add("</g>")
            x += wdt + 14
        y += 76
    s.add("</g>")
    tape(s, 200, 36, 140, 32, -4)
    tape(s, W - 200, 40, 140, 32, 4)
    s.save("toolbox.svg", "Toolbox. Languages: C, C++, TypeScript, JavaScript, Python, SQL, Bash. Back end and data: "
                          "NestJS, Node.js, Express, REST, Socket.IO, PostgreSQL, Prisma, MongoDB, MariaDB, Redis. "
                          "Front end: React, Vite, Tailwind CSS, HTML, CSS. Systems and DevOps: Linux, Docker, "
                          "Docker Compose, NGINX, TLS, Git, Make, networking, multithreading.")


# ======================================================================== school tickets
def ticket(name, kicker, title, lines, stamp, img_path, img_box, rot, col):
    W, H = 640, 300
    s = Svg(W, H)
    s.add(f'<g transform="rotate({rot} {W / 2} {H / 2})">')
    # ticket with notched sides
    s.add(f'<path d="M30 40 h580 v80 a22 22 0 0 0 0 44 v96 h-580 v-96 a22 22 0 0 0 0 -44 z" fill="{col}" '
          f'stroke="{INK}" stroke-width="2.5" filter="url(#shadow)"/>')
    s.add(f'<line x1="430" y1="52" x2="430" y2="248" stroke="{INK}" stroke-width="2" stroke-dasharray="6 7"/>')
    s.text(60, 82, kicker, "mono-b", 13, RED, spacing=2)
    s.text(58, 130, title, "anton", 40, INK)
    y = 170
    for ln in lines:
        s.text(60, y, ln, "serif", 22, INK_SOFT)
        y += 28
    s.text(60, 240, stamp, "mono", 13, MUTED)
    src, (iw, ih) = image_b64(img_path, img_box, None, fmt="PNG")
    s.add(f'<image x="{430 + (180 - iw) / 2:.0f}" y="{150 - ih / 2:.0f}" width="{iw}" height="{ih}" href="{src}"/>')
    s.add("</g>")
    s.save(f"school-{name}.svg", f"{title}. {' '.join(lines)}")


def school():
    ticket("1337", "1337 CODING SCHOOL · 42 NETWORK", "COMMON CORE", ["Software engineering, peer to peer.",
           "Completed at level 12."], "2024 – 2026 · view the badge ↗",
           PF / "assets/creds/42-junior-developer-level-12.webp", (150, 150), -1.2, SHEET)
    ticket("alx", "ALX AFRICA", "BACK-END CERTIFICATE", ["Software Engineering Programme,",
           "back-end specialization."], "2023 – 2024 · view the certificate ↗",
           PF / "assets/creds/alx-certificate.webp", (176, 132), 1.0, YELLOW)


# ======================================================================== buttons and back cover
def button(name, label, bg, w=250):
    H = 72
    s = Svg(w, H)
    s.add(f'<rect x="8" y="10" width="{w - 16}" height="48" rx="24" fill="{INK}"/>')
    s.add(f'<rect x="4" y="6" width="{w - 16}" height="48" rx="24" fill="{bg}" stroke="{INK}" stroke-width="2.5"/>')
    s.text((w - 8) / 2, 37, label, "mono-b", 16, INK, "middle", spacing=1)
    s.save(f"btn-{name}.svg", label)


def back_cover():
    W, H = 1280, 300
    s = Svg(W, H)
    s.add(f'<rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="6" fill="#b9935f" filter="url(#shadow)"/>')
    s.add(f'<rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="6" filter="url(#grain)"/>')
    holes(s, 64, (80, 150, 220), fill="#8f6f43")
    s.text(110, 72, "THE BACK COVER · CONTACT", "mono-b", 13, INK, spacing=2.4)
    x = 108.0
    for text, fam, size, col in (("LET'S ", "anton", 86, INK), ("build", "serif-i", 98, YELLOW),
                                 (" SOMETHING.", "anton", 86, INK)):
        s.text(x, 170, text, fam, size, col)
        x += measure(fam, size, text)
    s.text(112, 222, "oussamaelhadraoui.dev  ·  oelhadraoui8@gmail.com  ·  linkedin.com/in/oussama-el-hadraoui",
           "mono", 16, INK)
    s.add(f'<g transform="rotate(8 1140 110)"><polygon points="{star_points(1140, 110, 64, 50, 16)}" '
          f'fill="{YELLOW}" stroke="{INK}" stroke-width="2.5"/>')
    s.text(1140, 104, "open to", "marker", 17, INK, "middle")
    s.text(1140, 126, "internships", "marker", 17, INK, "middle")
    s.add("</g>")
    s.save("back-cover.svg", "Let's build something. oussamaelhadraoui.dev, oelhadraoui8@gmail.com, "
                             "linkedin.com/in/oussama-el-hadraoui. Open to internships.")


# ======================================================================== writing: the two guides
def booklet(name, title, sub, lede, chapters, colour, rot, kicker):
    W, H = 640, 540
    s = Svg(W, H)
    cx, cy = W / 2, H / 2
    s.add(f'<g transform="rotate({rot} {cx} {cy})">')
    x0, y0, x1, y1 = 34, 34, W - 40, H - 40
    s.add(f'<rect x="{x0 + 9}" y="{y0 + 9}" width="{x1 - x0}" height="{y1 - y0}" rx="10" fill="{INK}"/>')
    s.add(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="10" fill="{colour}" stroke="{INK}" stroke-width="3"/>')
    s.add(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="10" filter="url(#grain)"/>')
    s.add(f'<rect x="{x0}" y="{y0}" width="30" height="{y1 - y0}" rx="6" fill="{INK}"/>')
    for yy in range(int(y0) + 22, int(y1) - 12, 26):
        s.add(f'<circle cx="{x0 + 15}" cy="{yy}" r="4.5" fill="{SHEET}"/>')
    tx = x0 + 56
    s.text(tx, y0 + 44, kicker, "mono", 13, INK_SOFT, spacing=2)
    s.text(tx, y0 + 104, title, "anton", 56, INK)
    s.text(tx + measure("anton", 56, title) + 14, y0 + 102, sub, "serif-i", 32, INK)
    y = y0 + 140
    for line in lede:
        s.text(tx, y, line, "serif", 20, INK_SOFT); y += 24
    bx, by, bw = tx, y + 2, x1 - tx - 28
    bh = 16 + 23 * len(chapters)
    s.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{SHEET}" stroke="{INK}" stroke-width="1.8"/>')
    for k, ch in enumerate(chapters):
        ly = by + 30 + 23 * k
        s.add(f'<line x1="{bx + 1}" y1="{ly + 6}" x2="{bx + bw - 1}" y2="{ly + 6}" stroke="{BLUE}" stroke-opacity=".18"/>')
        s.text(bx + 14, ly, f"{k + 1}.", "mono-b", 13, INK)
        s.text(bx + 38, ly, ch, "mono", 13, INK)
    py = by + bh + 22
    s.add(f'<rect x="{tx}" y="{py}" width="190" height="38" rx="19" fill="{INK}"/>')
    s.text(tx + 95, py + 25, "READ THE GUIDE ↗", "mono-b", 13, YELLOW, "middle", spacing=1.2)
    s.add("</g>")
    tape(s, W - 150, 40, 110, 28, 5 if rot < 0 else -4)
    s.save(f"guide-{name}.svg", f"{title} {sub}: {' '.join(lede)} Chapters: {', '.join(chapters)}.")


if __name__ == "__main__":
    hero()
    section_title("title-projects.svg", "selected", "PROJECTS", ("2023 — 2026", "1337 · ALX · team"),
                  ("click a card", "to open it"), "(06)")
    section_title("title-toolbox.svg", "my", "TOOLBOX", ("what I use,", "and use daily"), ("details on", "the portfolio"))
    section_title("title-school.svg", "where I", "LEARNED", ("peer learning,", "no teachers"), ("verified", "credentials"))
    cards()
    toolbox()
    school()
    button("portfolio", "PORTFOLIO ↗", YELLOW, 240)
    button("linkedin", "LINKEDIN", SHEET, 200)
    button("email", "EMAIL", SHEET, 170)
    button("resume", "RESUME ↓", SHEET, 200)
    back_cover()
    section_title("title-writing.svg", "I write it", "DOWN", ("guides I wrote", "while learning"), ("published on", "GitBook"))
    booklet("docker", "DOCKER", "from the kernel up",
            ["Not a usage guide: how containers really work,", "from namespaces and cgroups to the runtime chain."],
            ["Virtualization vs containerization", "Linux kernel primitives", "The Docker engine architecture",
             "Images & containers at runtime", "Networking & storage", "Dockerizing applications",
             "Orchestration with Docker Compose"], YELLOW, -1.2, "GUIDE · 7 CHAPTERS · GITBOOK")
    booklet("networking", "NETWORKING", "a journey",
            ["Written during the school's networking project:", "the building blocks of a network, then IP and TCP."],
            ["Introduction to networking", "The Internet Protocol (IP)", "Deep dive into TCP",
             "The TCP/IP protocol suite"], KRAFT, 1.1, "GUIDE · 4 CHAPTERS · GITBOOK")
