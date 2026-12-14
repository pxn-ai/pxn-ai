#!/usr/bin/env python3
"""Builds the GitHub profile README graphics for pxn-ai.

Usage: python3 build.py OUT_DIR [--static]
--static writes frozen (no-animation) variants used only for previews.
"""
import base64, io, math, os, random, sys, textwrap
from xml.sax.saxutils import escape
from PIL import Image, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get("FONT_DIR", os.path.join(HERE, "fonts"))
IMGS = os.environ.get("IMG_DIR", os.path.join(HERE, "img"))
OUT = sys.argv[1]
STATIC = "--static" in sys.argv
os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)

# Portfolio palette (pxn-ai.github.io)
MASK, MASK2, MASK3 = "#0F1F33", "#16304D", "#24425F"
DEEP = "#0A1626"
COPPER, COPPER_HI, COPPER_INK = "#D98A3D", "#E99D52", "#9A5414"
SILK, SILK2 = "#F3F5F8", "#A9B7C9"

SANS = "'Archivo', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
MONO = "'JBM', ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def font_css(sans=True, mono=True, mono_bold=False):
    css = []
    if sans:
        css.append("@font-face{font-family:'Archivo';font-weight:100 900;src:url(data:font/woff2;base64,%s) format('woff2');}"
                   % b64(os.path.join(FONTS, "archivo-w.woff2")))
    if mono:
        css.append("@font-face{font-family:'JBM';font-weight:400;src:url(data:font/woff2;base64,%s) format('woff2');}"
                   % b64(os.path.join(FONTS, "jetbrains-mono-latin-400-normal.woff2")))
    if mono_bold:
        css.append("@font-face{font-family:'JBM';font-weight:700;src:url(data:font/woff2;base64,%s) format('woff2');}"
                   % b64(os.path.join(FONTS, "jetbrains-mono-latin-700-normal.woff2")))
    return "\n".join(css)


_fcache = {}


def text_w(s, size, weight=400):
    key = (size, weight)
    if key not in _fcache:
        f = ImageFont.truetype(os.path.join(FONTS, "archivo-w.ttf"), size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        _fcache[key] = f
    return _fcache[key].getlength(s)


def mono_w(s, size):
    return len(s) * size * 0.6


def wrap(s, size, maxw, weight=400):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(t, size, weight) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


REDUCE = "@media (prefers-reduced-motion: reduce){*{animation:none !important}.cover{display:none}.rm-hide{opacity:0 !important}.rm-show{opacity:1 !important}}"


def svg_open(w, h, title, desc, style):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-labelledby="t d">\n<title id="t">{escape(title)}</title>\n<desc id="d">{escape(desc)}</desc>\n'
            f'<defs><style>{style}</style>\n')


def write(name, svg):
    p = os.path.join(OUT, "assets", name)
    with open(p, "w") as f:
        f.write(svg)
    return p


def dots_pattern(pid="dots", step=22, op=0.13):
    return (f'<pattern id="{pid}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
            f'<circle cx="1.5" cy="1.5" r="1.1" fill="{SILK2}" fill-opacity="{op}"/></pattern>')


def mount_holes(w, h, inset=30):
    out = []
    for x, y in [(inset, inset), (w - inset, inset), (inset, h - inset), (w - inset, h - inset)]:
        out.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{DEEP}" stroke="{COPPER}" stroke-width="2.5" stroke-opacity=".75"/>'
                   f'<circle cx="{x}" cy="{y}" r="3.5" fill="{MASK3}"/>')
    return "".join(out)


# ---------------------------------------------------------------- header
def header():
    W, H = 1200, 420
    cx, cy, half = 935, 205, 78
    pins = [-55, -33, -11, 11, 33, 55]
    traces, vias = [], []
    # top & bottom pins
    for side in (-1, 1):
        y0 = cy + side * half
        for i, d in enumerate(pins):
            x = cx + d
            s = -1 if d < 0 else 1
            k = abs(d) / 55
            y1 = y0 + side * (18 + 10 * (1 - k))
            jog = 22 + 30 * k
            y2 = y1 + side * jog
            x2 = x + s * jog
            edge = -12 if side < 0 else H + 12
            traces.append(f"M{x},{y0} V{y1:.0f} L{x2:.0f},{y2:.0f} V{edge}")
            if i in (1, 4):
                vias.append((x2, y2 + side * 30))
    # right pins
    for i, d in enumerate(pins):
        y = cy + d
        s = -1 if d < 0 else 1
        k = abs(d) / 55
        x1 = cx + half + 16 + 8 * (1 - k)
        jog = 18 + 26 * k
        traces.append(f"M{cx+half},{y} H{x1:.0f} L{x1+jog:.0f},{y+s*jog:.0f} H{W+12}")
    # left pins: fan up/down, stay right of the text block
    for i, d in enumerate(pins):
        y = cy + d
        s = -1 if d < 0 else 1
        k = abs(d) / 55
        x1 = cx - half - 14 - 22 * (1 - k)
        jog = 24 + 18 * (1 - k)
        edge = -12 if s < 0 else H + 12
        traces.append(f"M{cx-half},{y} H{x1:.0f} L{x1-jog:.0f},{y+s*jog:.0f} V{edge}")

    rnd = random.Random(7)
    base = "".join(f'<path d="{t}" class="tr"/>' for t in traces)
    pulses = []
    for i, t in enumerate(traces):
        dur = 2.6 + rnd.random() * 2.2
        delay = -rnd.random() * dur
        pulses.append(f'<path d="{t}" pathLength="1000" class="pl" style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>')
    via_svg = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" class="via"/><circle cx="{x:.0f}" cy="{y:.0f}" r="2.2" fill="{DEEP}"/>' for x, y in vias)

    # chip
    pin_rects = []
    for d in pins:
        pin_rects.append(f'<rect x="{cx+d-4}" y="{cy-half-7}" width="8" height="9" rx="1.5"/>')
        pin_rects.append(f'<rect x="{cx+d-4}" y="{cy+half-2}" width="8" height="9" rx="1.5"/>')
        pin_rects.append(f'<rect x="{cx-half-7}" y="{cy+d-4}" width="9" height="8" rx="1.5"/>')
        pin_rects.append(f'<rect x="{cx+half-2}" y="{cy+d-4}" width="9" height="8" rx="1.5"/>')
    chip = (f'<g fill="{COPPER}">{"".join(pin_rects)}</g>'
            f'<rect x="{cx-half}" y="{cy-half}" width="{2*half}" height="{2*half}" rx="10" fill="{MASK2}" stroke="{MASK3}" stroke-width="2"/>'
            f'<rect x="{cx-half+10}" y="{cy-half+10}" width="{2*half-20}" height="{2*half-20}" rx="6" fill="none" stroke="{MASK3}" stroke-dasharray="3 5"/>'
            f'<circle cx="{cx-half+20}" cy="{cy-half+20}" r="5" fill="{COPPER}" class="led"/>'
            f'<text x="{cx}" y="{cy-4}" text-anchor="middle" class="mono b" font-size="26" fill="{SILK}">PXN-AI</text>'
            f'<text x="{cx}" y="{cy+22}" text-anchor="middle" class="mono" font-size="13" fill="{SILK2}">ENTC · UoM</text>'
            f'<text x="{cx}" y="{cy+44}" text-anchor="middle" class="mono" font-size="11" fill="{COPPER}" fill-opacity=".85">U1 · REV 2026</text>')

    # typing line
    phrases = [
        "designing 6-layer mixed-signal PCBs",
        "writing firmware for ESP32, RP2354B and STM32",
        "running DS-CDMA radio links on SDRs",
        "putting computer vision on the edge",
        "exploring ROS 2 on a Raspberry Pi 5",
    ]
    px, py, pw, ph = 72, 336, 640, 46
    fs = 19
    tx = px + 46
    loop = 4.0 * len(phrases)
    seg = 100 / len(phrases)
    kf, groups = [], []
    for i, p in enumerate(phrases):
        a = i * seg
        w = mono_w(p, fs) + 4
        n = len(p)
        t_type = a + seg * 0.36
        t_hide = a + seg * 0.92
        kf.append(f"@keyframes show{i}{{0%,{max(a-0.01,0):.2f}%{{opacity:0}}{a:.2f}%,{t_hide:.2f}%{{opacity:1}}{t_hide+0.6:.2f}%,100%{{opacity:0}}}}")
        kf.append(f"@keyframes type{i}{{0%,{a:.2f}%{{transform:translateX(0);animation-timing-function:steps({n},end)}}"
                  f"{t_type:.2f}%,100%{{transform:translateX({w:.1f}px)}}}}")
        cls = "rm-show" if i == 0 else "rm-hide"
        if STATIC:
            op = 1 if i == 0 else 0
            groups.append(f'<g opacity="{op}"><text x="{tx}" y="{py+30}" class="mono" font-size="{fs}" fill="{SILK}">{escape(p)}</text>'
                          f'<rect x="{tx+w+2:.1f}" y="{py+12}" width="11" height="22" fill="{COPPER}"/></g>')
        else:
            groups.append(
                f'<g class="{cls}" style="opacity:0;animation:show{i} {loop}s linear infinite">'
                f'<text x="{tx}" y="{py+30}" class="mono" font-size="{fs}" fill="{SILK}">{escape(p)}</text>'
                f'<g class="cover" style="animation:type{i} {loop}s linear infinite">'
                f'<rect x="{tx}" y="{py+4}" width="{pw}" height="{ph-8}" fill="{DEEP}"/>'
                f'<rect x="{tx+1}" y="{py+12}" width="11" height="22" fill="{COPPER}" class="blink"/></g></g>')

    style = "\n".join([
        font_css(mono_bold=True),
        f".sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}} .b{{font-weight:700}}",
        f".tr{{fill:none;stroke:{COPPER};stroke-opacity:.30;stroke-width:3;stroke-linejoin:round}}",
        f".pl{{fill:none;stroke:{COPPER_HI};stroke-width:3.4;stroke-linecap:round;stroke-dasharray:70 930;stroke-dashoffset:1000;animation:flow linear infinite}}",
        f".via{{fill:{COPPER};fill-opacity:.85}}",
        "@keyframes flow{to{stroke-dashoffset:0}}",
        ".led{animation:led 1.6s ease-in-out infinite}@keyframes led{50%{opacity:.25}}",
        ".blink{animation:blink 1s steps(1,end) infinite}@keyframes blink{50%{opacity:0}}",
        ".rise{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}@keyframes rise{from{opacity:0;transform:translateY(14px)}}",
        *kf, REDUCE])
    if STATIC:
        pulses = []

    title = "Pasan Kaluarachchi"
    desc = ("Electronic and Telecommunication Engineering undergraduate at the University of Moratuwa. "
            "Designs 6-layer mixed-signal PCBs, writes firmware for ESP32, RP2354B and STM32, runs DS-CDMA radio links on SDRs, "
            "puts computer vision on the edge and is exploring ROS 2 on a Raspberry Pi 5.")
    s = svg_open(W, H, title, desc, style)
    s += dots_pattern()
    s += (f'<radialGradient id="glow" cx="{cx}" cy="{cy}" r="330" gradientUnits="userSpaceOnUse">'
          f'<stop offset="0" stop-color="{COPPER}" stop-opacity=".22"/><stop offset="1" stop-color="{COPPER}" stop-opacity="0"/></radialGradient>'
          f'<linearGradient id="name" x1="0" x2="1"><stop offset="0" stop-color="{COPPER_HI}"/><stop offset="1" stop-color="{COPPER}"/></linearGradient>'
          f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
          f'<clipPath id="panel"><rect x="{px+1}" y="{py+1}" width="{pw-2}" height="{ph-2}" rx="7"/></clipPath>'
          '</defs>\n')
    s += f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="{MASK}"/><rect width="{W}" height="{H}" fill="url(#dots)"/>'
    s += f'<rect width="{W}" height="{H}" fill="url(#glow)"/>'
    s += base + "".join(pulses) + via_svg + chip
    s += f'<rect x="14" y="14" width="{W-28}" height="{H-28}" rx="14" fill="none" stroke="{MASK3}" stroke-width="1.5"/>'
    s += mount_holes(W, H)
    # silkscreen bits
    s += (f'<g class="mono" font-size="11" fill="{SILK2}" fill-opacity=".55">'
          f'<rect x="1012" y="42" width="146" height="24" rx="6" fill="{DEEP}" fill-opacity=".9"/><text x="1150" y="58" text-anchor="end">github.com/pxn-ai</text>'
          f'<text x="1150" y="376" text-anchor="end">J1 · 3V3 · GND</text></g>')
    # text block
    s += (f'<g class="rise"><text x="72" y="92" class="mono" font-size="15" letter-spacing="3" fill="{COPPER}">// ELECTRONICS · RF · EMBEDDED · EDGE AI</text></g>'
          f'<g class="rise" style="animation-delay:.12s"><text x="68" y="170" class="sans" font-size="80" font-weight="800" fill="{SILK}">Pasan</text></g>'
          f'<g class="rise" style="animation-delay:.22s"><text x="68" y="248" class="sans" font-size="80" font-weight="800" fill="url(#name)">Kaluarachchi</text></g>'
          f'<g class="rise" style="animation-delay:.34s"><text x="72" y="290" class="sans" font-size="21" font-weight="500" fill="{SILK2}">Electronic &amp; Telecommunication Engineering undergraduate</text>'
          f'<text x="72" y="316" class="sans" font-size="21" font-weight="500" fill="{SILK2}">University of Moratuwa, Sri Lanka</text></g>')
    s += (f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="8" fill="{DEEP}" stroke="{MASK3}" stroke-width="1.5"/>'
          f'<text x="{px+18}" y="{py+30}" class="mono b" font-size="{fs}" fill="{COPPER}">$</text>'
          f'<g clip-path="url(#panel)">{"".join(groups)}</g>')
    s += "</g></svg>\n"
    return write("header.svg", s)


# ---------------------------------------------------------------- section label
def section(num, label, sub, name):
    W, H = 1200, 76
    style = "\n".join([font_css(mono_bold=True), f".sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}",
                       f".pl{{fill:none;stroke:{COPPER_HI};stroke-width:3;stroke-linecap:round;stroke-dasharray:60 940;stroke-dashoffset:1000;animation:flow 3.2s linear infinite}}",
                       "@keyframes flow{to{stroke-dashoffset:0}}", REDUCE])
    s = svg_open(W, H, f"{num} {label}", sub or label, style) + "</defs>\n"
    s += f'<rect width="{W}" height="{H}" rx="14" fill="{MASK}"/><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="13" fill="none" stroke="{MASK3}"/>'
    s += f'<text x="30" y="47" class="mono" font-weight="700" font-size="18" fill="{COPPER}">{num}</text>'
    s += f'<text x="74" y="48" class="sans" font-weight="800" font-size="28" fill="{SILK}">{escape(label)}</text>'
    x0 = 74 + text_w(label, 28, 800) + 24
    if sub:
        s += f'<text x="{x0:.0f}" y="47" class="mono" font-size="14" fill="{SILK2}">{escape(sub)}</text>'
        x0 += mono_w(sub, 14) + 24
    x1 = W - 44
    path = f"M{x0:.0f},38 H{x1-40} L{x1-20},26 H{x1}"
    s += f'<path d="{path}" fill="none" stroke="{COPPER}" stroke-opacity=".35" stroke-width="2.5"/>'
    if not STATIC:
        s += f'<path d="{path}" pathLength="1000" class="pl"/>'
    s += f'<circle cx="{x1}" cy="26" r="7" fill="{COPPER}"/><circle cx="{x1}" cy="26" r="2.6" fill="{MASK}"/>'
    s += "</svg>\n"
    return write(name, s)


# ---------------------------------------------------------------- link buttons
ICONS = {
    "globe": lambda c: f'<circle cx="0" cy="0" r="13" fill="none" stroke="{c}" stroke-width="2.4"/><ellipse cx="0" cy="0" rx="5.5" ry="13" fill="none" stroke="{c}" stroke-width="2.2"/><path d="M-13,0 H13 M-11,-6.5 H11 M-11,6.5 H11" stroke="{c}" stroke-width="2"/>',
    "doc": lambda c: f'<path d="M-9,-14 H4 L11,-7 V14 H-9 Z" fill="none" stroke="{c}" stroke-width="2.4" stroke-linejoin="round"/><path d="M4,-14 V-7 H11" fill="none" stroke="{c}" stroke-width="2.2"/><path d="M-4,1 H6 M-4,7 H6" stroke="{c}" stroke-width="2.2"/>',
    "in": lambda c: f'<rect x="-13" y="-13" width="26" height="26" rx="5" fill="{c}"/><text x="0" y="7" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="17" fill="{MASK}">in</text>',
    "mail": lambda c: f'<rect x="-14" y="-10" width="28" height="20" rx="3" fill="none" stroke="{c}" stroke-width="2.4"/><path d="M-13,-8 L0,3 L13,-8" fill="none" stroke="{c}" stroke-width="2.2" stroke-linejoin="round"/>',
}


def button(name, icon, label, sub, desc):
    W, H = 290, 64
    style = "\n".join([font_css(), f".sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}", REDUCE])
    s = svg_open(W, H, label, desc, style) + "</defs>\n"
    s += f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="{MASK}" stroke="{COPPER}" stroke-opacity=".7" stroke-width="1.6"/>'
    s += f'<g transform="translate(34,32)">{ICONS[icon](COPPER)}</g>'
    s += f'<text x="64" y="29" class="sans" font-weight="700" font-size="18" fill="{SILK}">{escape(label)}</text>'
    s += f'<text x="64" y="48" class="mono" font-size="12" fill="{SILK2}">{escape(sub)}</text>'
    s += f'<path d="M{W-34},26 L{W-24},32 L{W-34},38" fill="none" stroke="{COPPER}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    s += "</svg>\n"
    return write(name, s)


# ---------------------------------------------------------------- terminal
def terminal():
    W = 1200
    fs, lh = 18, 31
    P = "pasan@moratuwa"
    lines = [
        ("cmd", "whoami"),
        ("out", [(SILK, "Pasan Kaluarachchi"), (SILK2, " · 2nd-year BSc Eng (Hons), Electronic & Telecommunication Engineering")]),
        ("out", [(SILK2, "University of Moratuwa · I learn by doing, and I like turning theory into hardware that works")]),
        ("gap", None),
        ("cmd", "cat focus.txt"),
        ("out", [(COPPER, "[pcb]      "), (SILK2, "mixed-signal boards up to 6 layers, laid out in Altium Designer")]),
        ("out", [(COPPER, "[firmware] "), (SILK2, "ESP32-S3, RP2354B, STM32 and Raspberry Pi")]),
        ("out", [(COPPER, "[rf]       "), (SILK2, "full-duplex DS-CDMA network on ANTSDR E200 radios with GNU Radio")]),
        ("out", [(COPPER, "[edge-ai]  "), (SILK2, "YOLO, OpenCV and Edge Impulse models running on the device")]),
        ("gap", None),
        ("cmd", "cat now.txt"),
        ("out", [(SILK2, "exploring ROS 2, deep learning for computer vision and on-device inference on a Raspberry Pi 5")]),
        ("gap", None),
        ("end", None),
    ]
    top = 64
    H = top + 26 + lh * len(lines) + 10
    x0 = 40
    body, kf = [], []
    t = 0.3
    y = top + 34
    for i, (kind, val) in enumerate(lines):
        if kind == "gap":
            y += lh
            continue
        if kind in ("cmd", "end"):
            pre = (f'<tspan fill="{COPPER}">{P}</tspan><tspan fill="{SILK2}"> ~ </tspan><tspan fill="{COPPER_HI}">$ </tspan>')
            cmd = val or ""
            pre_w = mono_w(P + " ~ $ ", fs)
            line = f'<text x="{x0}" y="{y}" class="mono" font-size="{fs}" xml:space="preserve">{pre}<tspan fill="{SILK}">{escape(cmd)}</tspan></text>'
            if kind == "end":
                cur = f'<rect x="{x0+pre_w+2:.1f}" y="{y-16}" width="10" height="21" fill="{COPPER}" class="blink"/>'
                if STATIC:
                    body.append(line + cur)
                else:
                    body.append(f'<g style="opacity:0;animation:in .01s linear {t:.2f}s forwards">{line}{cur}</g>')
            else:
                n = len(cmd)
                dur = 0.06 * n + 0.15
                w = mono_w(cmd, fs) + 2
                if STATIC:
                    body.append(line)
                else:
                    kf.append(f"@keyframes ty{i}{{from{{transform:translateX(0)}}to{{transform:translateX({w:.1f}px)}}}}")
                    body.append(f'<g style="opacity:0;animation:in .01s linear {t:.2f}s forwards">{line}'
                                f'<g class="cover" style="animation:ty{i} {dur:.2f}s steps({n},end) {t+0.35:.2f}s both">'
                                f'<rect x="{x0+pre_w:.1f}" y="{y-22}" width="{w+14:.1f}" height="{lh}" fill="{DEEP}"/>'
                                f'<rect x="{x0+pre_w+1:.1f}" y="{y-16}" width="10" height="21" fill="{COPPER}"/></g></g>')
                t += 0.35 + dur + 0.25
        else:
            spans = "".join(f'<tspan fill="{c}">{escape(txt)}</tspan>' for c, txt in val)
            line = f'<text x="{x0}" y="{y}" class="mono" font-size="{fs}" xml:space="preserve">{spans}</text>'
            if STATIC:
                body.append(line)
            else:
                body.append(f'<g style="opacity:0;animation:in .25s ease-out {t:.2f}s forwards">{line}</g>')
            t += 0.12
        y += lh
    style = "\n".join([font_css(sans=False, mono_bold=True), f".mono{{font-family:{MONO}}}",
                       "@keyframes in{to{opacity:1}}",
                       ".blink{animation:blink 1s steps(1,end) infinite}@keyframes blink{50%{opacity:0}}",
                       *kf, "@media (prefers-reduced-motion: reduce){*{animation:none !important}.cover{display:none}g{opacity:1 !important}}"])
    desc = ("Terminal: whoami. Pasan Kaluarachchi, 2nd-year BSc Eng (Hons) in Electronic and Telecommunication Engineering at the University of Moratuwa. "
            "Focus: mixed-signal PCBs up to 6 layers in Altium Designer; firmware for ESP32-S3, RP2354B, STM32 and Raspberry Pi; "
            "a full-duplex DS-CDMA network on ANTSDR E200 radios with GNU Radio; YOLO, OpenCV and Edge Impulse models on the device. "
            "Now: exploring ROS 2, deep learning for computer vision and on-device inference on a Raspberry Pi 5.")
    s = svg_open(W, H, "whoami", desc, style)
    s += f'<clipPath id="win"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>\n<g clip-path="url(#win)">'
    s += f'<rect width="{W}" height="{H}" fill="{DEEP}"/><rect width="{W}" height="44" fill="{MASK2}"/>'
    for j, c in enumerate([COPPER, SILK2, MASK3]):
        s += f'<circle cx="{28+j*24}" cy="22" r="7" fill="{c}"/>'
    s += f'<text x="{W/2}" y="27" text-anchor="middle" class="mono" font-size="14" fill="{SILK2}">pasan@moratuwa: ~  (zsh)  · 120×{len(lines)+2}</text>'
    s += "".join(body)
    s += f'</g><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="13" fill="none" stroke="{MASK3}" stroke-width="1.5"/></svg>\n'
    return write("terminal.svg", s)


# ---------------------------------------------------------------- project cards
def crop_cover(path, tw, th, focus=(0.5, 0.5)):
    im = Image.open(path).convert("RGB")
    W0, H0 = im.size
    r = tw / th
    if W0 / H0 > r:
        nw = int(H0 * r)
        x = int((W0 - nw) * focus[0])
        im = im.crop((x, 0, x + nw, H0))
    else:
        nh = int(W0 / r)
        y = int((H0 - nh) * focus[1])
        im = im.crop((0, y, W0, y + nh))
    im = im.resize((tw, th), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80, optimize=True, progressive=True)
    return base64.b64encode(buf.getvalue()).decode()


def card(name, idx, tag, title, desc, chips, img, focus, alt):
    W, H = 600, 470
    IH = 250
    style = "\n".join([font_css(), f".sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}",
                       ".scan{animation:scan 5.5s ease-in-out infinite}@keyframes scan{0%{transform:translateY(-30px);opacity:0}10%{opacity:1}60%{transform:translateY(260px);opacity:1}70%,100%{transform:translateY(260px);opacity:0}}",
                       ".led{animation:led 1.8s ease-in-out infinite}@keyframes led{50%{opacity:.25}}", REDUCE])
    data = None if img.startswith("art:") else crop_cover(img if os.path.isabs(img) else os.path.join(IMGS, img), 900, 375, focus)
    if data is None:
        style += "\n" + ART_CSS
    s = svg_open(W, H, title, alt, style)
    s += (f'<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
          f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="{MASK}" stop-opacity="0"/><stop offset="1" stop-color="{MASK}" stop-opacity="1"/></linearGradient>'
          f'<linearGradient id="sl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{COPPER_HI}" stop-opacity="0"/><stop offset="1" stop-color="{COPPER_HI}" stop-opacity=".35"/></linearGradient>'
          '</defs>\n')
    s += f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{MASK}"/>'
    if data is None:
        s += art(img[4:], W, IH)
    else:
        s += f'<image href="data:image/jpeg;base64,{data}" width="{W}" height="{IH}" preserveAspectRatio="xMidYMid slice"/>'
    s += f'<rect width="{W}" height="{IH}" fill="url(#fade)"/>'
    if not STATIC:
        s += f'<g class="scan"><rect x="0" y="0" width="{W}" height="26" fill="url(#sl)"/><rect x="0" y="25" width="{W}" height="1.5" fill="{COPPER_HI}" fill-opacity=".7"/></g>'
    # index badge
    s += (f'<rect x="18" y="18" width="{mono_w(idx,14)+46:.0f}" height="30" rx="8" fill="{MASK}" fill-opacity=".88" stroke="{COPPER}" stroke-opacity=".7"/>'
          f'<circle cx="34" cy="33" r="5" fill="{COPPER}" class="led"/>'
          f'<text x="46" y="38" class="mono" font-weight="700" font-size="14" fill="{SILK}">{idx}</text>')
    y = IH + 36
    s += f'<text x="28" y="{y}" class="mono" font-size="14" letter-spacing="2" fill="{COPPER}">{escape(tag.upper())}</text>'
    y += 36
    s += f'<text x="28" y="{y}" class="sans" font-weight="800" font-size="29" fill="{SILK}">{escape(title)}</text>'
    y += 30
    for ln in wrap(desc, 16.5, W - 56)[:3]:
        s += f'<text x="28" y="{y}" class="sans" font-size="16.5" fill="{SILK2}">{escape(ln)}</text>'
        y += 22
    cx = 28
    cy = H - 50
    for c in chips:
        w = mono_w(c, 13) + 20
        if cx + w > W - 28:
            break
        s += f'<rect x="{cx}" y="{cy}" width="{w:.0f}" height="28" rx="7" fill="{DEEP}" stroke="{MASK3}"/>'
        s += f'<text x="{cx+10}" y="{cy+19}" class="mono" font-size="13" fill="{SILK}">{escape(c)}</text>'
        cx += w + 8
    s += f'</g><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="15" fill="none" stroke="{MASK3}" stroke-width="1.8"/>'
    s += f'<path d="M{W-70},{H-1.5} H{W-16} Q{W-1.5},{H-1.5} {W-1.5},{H-16} V{H-70}" fill="none" stroke="{COPPER}" stroke-width="2.5"/>'
    s += "</svg>\n"
    return write(name, s)


# ---------------------------------------------------------------- drawn panels for repos without photos
ART_CSS = (".spin{transform-box:fill-box;transform-origin:center;animation:spin 6s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"
           ".drift{animation:drift 4s ease-in-out infinite}@keyframes drift{0%,100%{transform:translateX(-26px)}50%{transform:translateX(26px)}}"
           ".blink{animation:blink 2.4s ease-in-out infinite}@keyframes blink{50%{opacity:.2}}"
           ".flow{stroke-dasharray:6 10;animation:flow 1.6s linear infinite}@keyframes flow{to{stroke-dashoffset:-32}}"
           ".pop{animation:pop 3.6s ease-in-out infinite}@keyframes pop{0%,100%{opacity:.35}40%{opacity:1}}")


def art_bg(W, H):
    g = f'<rect width="{W}" height="{H}" fill="{MASK2}"/>'
    for x in range(12, W, 24):
        for y in range(12, H, 24):
            g += f'<circle cx="{x}" cy="{y}" r="1.1" fill="{SILK2}" fill-opacity=".14"/>'
    g += (f'<path d="M0,{H*.78:.0f} H120 L150,{H*.66:.0f} H230" fill="none" stroke="{MASK3}" stroke-width="2"/>'
          f'<path d="M{W},{H*.22:.0f} H{W-110} L{W-140},{H*.34:.0f} H{W-210}" fill="none" stroke="{MASK3}" stroke-width="2"/>'
          f'<circle cx="230" cy="{H*.66:.0f}" r="4" fill="none" stroke="{COPPER}" stroke-width="2"/>'
          f'<circle cx="{W-210}" cy="{H*.34:.0f}" r="4" fill="none" stroke="{COPPER}" stroke-width="2"/>')
    return g


def art_mecanum(W, H):
    cx, cy = W / 2, H / 2 + 6
    g = art_bg(W, H)
    mv = "" if STATIC else ' class="drift"'
    g += f'<g{mv}>'
    # chassis
    g += f'<rect x="{cx-70}" y="{cy-62}" width="140" height="124" rx="14" fill="{DEEP}" stroke="{SILK2}" stroke-opacity=".5" stroke-width="2"/>'
    g += f'<rect x="{cx-30}" y="{cy-34}" width="60" height="40" rx="5" fill="{MASK3}" stroke="{COPPER}" stroke-width="1.6"/>'
    g += f'<text x="{cx}" y="{cy-9}" text-anchor="middle" class="mono" font-size="11" fill="{SILK}">ESP32-S3</text>'
    g += f'<circle cx="{cx}" cy="{cy+30}" r="9" fill="none" stroke="{COPPER}" stroke-width="1.6"/><path d="M{cx},{cy+22} L{cx+4},{cy+31} L{cx},{cy+29} L{cx-4},{cy+31}Z" fill="{COPPER_HI}"/>'
    # wheels with rollers forming an X
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        wx, wy = cx + sx * 92, cy + sy * 40
        g += f'<rect x="{wx-17}" y="{wy-30}" width="34" height="60" rx="8" fill="{MASK}" stroke="{SILK2}" stroke-opacity=".7" stroke-width="1.6"/>'
        d = 1 if sx * sy < 0 else -1
        for k in range(-2, 3):
            yy = wy + k * 11
            g += f'<line x1="{wx-11}" y1="{yy+6*d}" x2="{wx+11}" y2="{yy-6*d}" stroke="{COPPER}" stroke-width="2.4" stroke-linecap="round"/>'
    g += '</g>'
    # 8-way strafe arrows
    for a in range(0, 360, 45):
        ax, ay = math.cos(math.radians(a)), math.sin(math.radians(a))
        x1, y1, x2, y2 = cx + ax * 200, cy + ay * 96, cx + ax * 228, cy + ay * 110
        g += f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{COPPER_HI}" stroke-width="2" stroke-linecap="round" class="pop" style="animation-delay:{a/360*3.6:.2f}s"/>'
    return g


def art_gallery(W, H):
    g = art_bg(W, H)
    cols, rows, gap = 6, 3, 10
    tw, th = 74, 58
    x0 = (W - (cols * tw + (cols - 1) * gap)) / 2
    y0 = (H - (rows * th + (rows - 1) * gap)) / 2 - 4
    tones = [MASK3, "#1d3a5a", "#2b4f74", MASK3, "#1a3352", "#30587f"]
    rnd = random.Random(7)
    for r in range(rows):
        for c in range(cols):
            x, y = x0 + c * (tw + gap), y0 + r * (th + gap)
            tone = tones[(r * 2 + c) % len(tones)]
            hl = (r, c) == (1, 2)
            cls = "" if STATIC else f' class="pop" style="animation-delay:{rnd.random()*3.6:.2f}s"'
            g += f'<g{cls if not hl else ""}><rect x="{x:.0f}" y="{y:.0f}" width="{tw}" height="{th}" rx="8" fill="{tone}"/>'
            # tiny landscape glyph
            g += (f'<path d="M{x+10:.0f},{y+th-10:.0f} L{x+28:.0f},{y+th-28:.0f} L{x+40:.0f},{y+th-18:.0f} L{x+50:.0f},{y+th-26:.0f} L{x+tw-10:.0f},{y+th-10:.0f}Z" fill="{SILK2}" fill-opacity=".28"/>'
                  f'<circle cx="{x+tw-18:.0f}" cy="{y+16:.0f}" r="5" fill="{COPPER}" fill-opacity=".55"/></g>')
            if hl:
                g += f'<rect x="{x-3:.0f}" y="{y-3:.0f}" width="{tw+6}" height="{th+6}" rx="10" fill="none" stroke="{COPPER_HI}" stroke-width="2.5"/>'
                g += f'<rect x="{x+6:.0f}" y="{y+6:.0f}" width="34" height="16" rx="4" fill="{DEEP}" fill-opacity=".85"/><text x="{x+23:.0f}" y="{y+18:.0f}" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="{COPPER_HI}">LIVE</text>'
    return g


def art_panel(W, H):
    g = art_bg(W, H)
    # ring gauge
    cx, cy, r = 150, H / 2 + 2, 62
    circ = 2 * math.pi * r
    g += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{DEEP}" stroke="{MASK3}" stroke-width="12"/>'
    g += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{COPPER}" stroke-width="12" stroke-linecap="round" stroke-dasharray="{circ*.62:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/>'
    g += f'<text x="{cx}" y="{cy+6}" text-anchor="middle" class="mono" font-size="17" font-weight="700" fill="{SILK}">CPU</text>'
    # sparkline panel
    px, py, pw, ph = 250, 40, 300, 92
    g += f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="{DEEP}" stroke="{MASK3}"/>'
    g += f'<text x="{px+14}" y="{py+22}" class="mono" font-size="11.5" fill="{SILK2}">NET</text>'
    pts = []
    rnd = random.Random(3)
    v = .5
    for i in range(31):
        v = min(.92, max(.12, v + rnd.uniform(-.2, .2)))
        pts.append((px + 14 + i * (pw - 28) / 30, py + ph - 12 - v * (ph - 40)))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    g += f'<path d="{d}" fill="none" stroke="{COPPER_HI}" stroke-width="2.2" stroke-linejoin="round"/>'
    g += f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4" fill="{COPPER_HI}" class="blink"/>'
    # bar meters
    for k, (lab, f) in enumerate((("RAM", .48), ("TEMP", .66), ("DISK", .34))):
        y = 150 + k * 26
        g += f'<text x="{px}" y="{y+12}" class="mono" font-size="11.5" fill="{SILK2}">{lab}</text>'
        g += f'<rect x="{px+50}" y="{y+1}" width="{pw-50}" height="13" rx="6.5" fill="{DEEP}" stroke="{MASK3}"/>'
        g += f'<rect x="{px+50}" y="{y+1}" width="{(pw-50)*f:.0f}" height="13" rx="6.5" fill="{COPPER}" fill-opacity="{.55+.15*k:.2f}"/>'
    return g


def art(kind, W, H):
    return {"mecanum": art_mecanum, "gallery": art_gallery, "panel": art_panel}[kind](W, H)


# ---------------------------------------------------------------- toolbox
TOOLBOX = [
    ("U1", "PCB & hardware", ["Altium Designer", "2/4/6-layer mixed-signal", "LTspice", "CadQuery", "JLCPCB assembly", "LCSC sourcing"]),
    ("U2", "Embedded", ["ESP32 / ESP32-S3", "RP2354B", "STM32", "Raspberry Pi", "Arduino", "FPGA · Quartus Prime"]),
    ("U3", "RF & comms", ["GNU Radio", "ANTSDR E200", "ADALM-Pluto", "DS-CDMA", "BPSK to 64-QAM", "LDPC coding"]),
    ("U4", "AI & vision", ["PyTorch", "TensorFlow / Keras", "scikit-learn", "Ultralytics YOLO", "OpenCV", "Edge Impulse"]),
    ("U5", "Robotics & sim", ["ROS 2", "Webots", "MATLAB"]),
    ("U6", "Languages & tools", ["Python", "C", "C++", "Rust", "C#", "Linux", "Git"]),
]


def toolbox():
    W = 1200
    cols, gap, pad = 3, 20, 0
    pw = (W - gap * (cols - 1)) / cols
    fs = 15.5
    panels = []
    heights = []
    for k, (des, name, items) in enumerate(TOOLBOX):
        # layout chips
        x, y, rows = 20, 70, []
        out = []
        for it in items:
            w = text_w(it, fs, 500) + 24
            if x + w > pw - 20:
                x = 20
                y += 42
            out.append((x, y, w, it))
            x += w + 8
        heights.append(y + 34 + 22)
        panels.append((des, name, out))
    row_h = [max(heights[0:3]), max(heights[3:6])]
    H = row_h[0] + gap + row_h[1]
    style = "\n".join([font_css(mono_bold=True), f".sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}",
                       ".led{animation:led 3s ease-in-out infinite}@keyframes led{0%,100%{opacity:.25}12%{opacity:1}30%{opacity:.25}}", REDUCE])
    desc = "Toolbox. " + " ".join(f"{n}: {', '.join(i)}." for _, n, i in TOOLBOX)
    s = svg_open(W, H, "Toolbox", desc, style) + "</defs>\n"
    for k, (des, name, out) in enumerate(panels):
        r, c = divmod(k, 3)
        ox = c * (pw + gap)
        oy = 0 if r == 0 else row_h[0] + gap
        ph = row_h[r]
        s += f'<g transform="translate({ox:.1f},{oy})">'
        s += f'<rect x="1" y="1" width="{pw-2:.1f}" height="{ph-2}" rx="14" fill="{MASK}" stroke="{MASK3}" stroke-width="1.5"/>'
        s += f'<circle cx="24" cy="30" r="5" fill="{COPPER}" class="led" style="animation-delay:{k*0.5}s"/>'
        s += f'<text x="38" y="36" class="mono" font-weight="700" font-size="15" fill="{COPPER}">{des}</text>'
        s += f'<text x="72" y="36" class="sans" font-weight="700" font-size="19" fill="{SILK}">{escape(name)}</text>'
        s += f'<path d="M20,52 H{pw-20:.0f}" stroke="{MASK3}" stroke-dasharray="2 6" stroke-linecap="round" stroke-width="2"/>'
        for (x, y, w, it) in out:
            s += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="32" rx="8" fill="{DEEP}" stroke="{MASK3}"/>'
            s += f'<text x="{x+12:.1f}" y="{y+21.5}" class="sans" font-weight="500" font-size="{fs}" fill="{SILK}">{escape(it)}</text>'
        s += "</g>"
    s += "</svg>\n"
    return write("toolbox.svg", s)


# ---------------------------------------------------------------- numbers + language spectrum
def numbers(lang_counts, total, with_lang):
    W, H = 1200, 400
    tiles = [
        (str(total), "public repositories", "on GitHub"),
        ("6", "copper layers", "on my densest boards"),
        ("2×", "Dean's List", "semesters 1 and 2"),
        ("50th", "island rank, GCE A/L", "Z-score 2.7417"),
        ("375", "kb/s top PHY rate", "WaveLink, 64-QAM"),
        ("46th", "SPARK Challenge", "Smart Fridge Add-on"),
    ]
    style = "\n".join([font_css(mono_bold=True), f".sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}",
                       ".bar{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1.2s cubic-bezier(.2,.7,.2,1) both}@keyframes grow{from{transform:scaleY(0)}}",
                       ".nz{transform-box:fill-box;transform-origin:50% 100%;animation:nz 1.4s ease-in-out infinite alternate}@keyframes nz{from{transform:scaleY(.55)}to{transform:scaleY(1.25)}}",
                       ".floor{animation:floor 2.4s linear infinite}@keyframes floor{to{transform:translateX(-40px)}}",
                       ".pk{animation:pk 2s ease-in-out infinite}@keyframes pk{50%{opacity:.35}}", REDUCE])
    desc = ("By the numbers: " + "; ".join(f"{a} {b} ({c})" for a, b, c in tiles) + ". "
            "Primary language of my public repositories as GitHub reports it: " + ", ".join(f"{l} {n}" for l, n in lang_counts) + ".")
    s = svg_open(W, H, "By the numbers", desc, style)
    s += (f'<linearGradient id="bg" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{COPPER_INK}"/><stop offset="1" stop-color="{COPPER_HI}"/></linearGradient>'
          f'<clipPath id="spec"><rect x="0" y="0" width="560" height="400"/></clipPath>'
          + dots_pattern("dots", 20, .10) + '</defs>\n')
    # tiles 3x2
    tw, th, g = 196, 186, 14
    for k, (big, l1, l2) in enumerate(tiles):
        r, c = divmod(k, 3)
        x, y = c * (tw + g), r * (th + g + 0) + (0 if r == 0 else 14)
        s += f'<g transform="translate({x},{y})">'
        s += f'<rect x="1" y="1" width="{tw-2}" height="{th-2}" rx="14" fill="{MASK}" stroke="{MASK3}" stroke-width="1.5"/>'
        s += f'<path d="M18,22 H40" stroke="{COPPER}" stroke-width="3" stroke-linecap="round"/>'
        s += f'<text x="18" y="92" class="sans" font-weight="800" font-size="{52 if len(big)<=3 else 46}" fill="{COPPER_HI}">{escape(big)}</text>'
        s += f'<text x="18" y="130" class="sans" font-weight="600" font-size="16" fill="{SILK}">{escape(l1)}</text>'
        s += f'<text x="18" y="154" class="mono" font-size="12.5" fill="{SILK2}">{escape(l2)}</text>'
        s += "</g>"
    # spectrum panel
    ox, ow = 3 * (tw + g) + 6, W - (3 * (tw + g) + 6)
    s += f'<g transform="translate({ox},0)">'
    s += f'<rect x="1" y="1" width="{ow-2}" height="{H-2}" rx="14" fill="{DEEP}" stroke="{MASK3}" stroke-width="1.5"/>'
    s += f'<text x="24" y="38" class="mono" font-weight="700" font-size="14" fill="{COPPER}">SPECTRUM · PRIMARY LANGUAGE</text>'
    s += f'<text x="{ow-24}" y="38" text-anchor="end" class="mono" font-size="12.5" fill="{SILK2}">{with_lang} of {total} public repos</text>'
    gx, gy, gw, gh = 48, 64, ow - 72, 250
    for i in range(6):
        yy = gy + gh * i / 5
        s += f'<path d="M{gx},{yy:.0f} H{gx+gw}" stroke="{MASK3}" stroke-width="1" stroke-dasharray="2 5"/>'
    mx = max(n for _, n in lang_counts)
    n = len(lang_counts)
    slot = gw / n
    bw = slot * 0.56
    for i, (lang, cnt) in enumerate(lang_counts):
        bx = gx + slot * i + (slot - bw) / 2
        bh = gh * cnt / (mx + 1)
        by = gy + gh - bh
        s += f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3" fill="url(#bg)" class="bar" style="animation-delay:{i*0.08:.2f}s"/>'
        if not STATIC:
            s += f'<rect x="{bx:.1f}" y="{by-14:.1f}" width="{bw:.1f}" height="14" fill="{COPPER_HI}" fill-opacity=".35" class="nz" style="animation-delay:{-i*0.37:.2f}s;animation-duration:{1.1+0.17*i:.2f}s"/>'
        s += f'<rect x="{bx:.1f}" y="{by-22:.1f}" width="{bw:.1f}" height="3" fill="{SILK}" class="pk" style="animation-delay:{i*0.2:.1f}s"/>'
        s += f'<text x="{bx+bw/2:.1f}" y="{by-30:.1f}" text-anchor="middle" class="mono" font-weight="700" font-size="14" fill="{SILK}">{cnt}</text>'
        s += f'<text x="{bx+bw/2:.1f}" y="{gy+gh+24}" text-anchor="middle" class="mono" font-size="12" fill="{SILK2}">{escape(lang)}</text>'
    # noise floor
    rnd = random.Random(3)
    pts = []
    x = gx
    while x <= gx + gw + 60:
        pts.append(f"{x:.0f},{gy+gh-3-rnd.random()*7:.1f}")
        x += 5
    s += f'<clipPath id="g2"><rect x="{gx}" y="{gy}" width="{gw}" height="{gh+2}"/></clipPath>'
    s += f'<g clip-path="url(#g2)"><polyline points="{" ".join(pts)}" fill="none" stroke="{SILK2}" stroke-opacity=".5" stroke-width="1.3" class="floor"/></g>'
    s += f'<path d="M{gx},{gy+gh} H{gx+gw}" stroke="{SILK2}" stroke-opacity=".6"/>'
    s += f'<text x="24" y="{H-22}" class="mono" font-size="11.5" fill="{SILK2}" fill-opacity=".8">repos per language, as GitHub detects it · Dec 2026</text>'
    s += "</g></svg>\n"
    return write("numbers.svg", s)


# ---------------------------------------------------------------- footer
def footer():
    W, H = 1200, 120
    style = "\n".join([font_css(sans=False), f".mono{{font-family:{MONO}}}",
                       f".pl{{fill:none;stroke:{COPPER_HI};stroke-width:3;stroke-linecap:round;stroke-dasharray:50 950;stroke-dashoffset:1000;animation:flow 4s linear infinite}}",
                       "@keyframes flow{to{stroke-dashoffset:0}}", REDUCE])
    s = svg_open(W, H, "Footer", "Thanks for stopping by. Portfolio at pxn-ai.github.io.", style) + "</defs>\n"
    s += f'<rect width="{W}" height="{H}" rx="14" fill="{MASK}"/><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="13" fill="none" stroke="{MASK3}"/>'
    p1 = "M24,40 H300 L330,70 H520"
    p2 = "M1176,40 H900 L870,70 H680"
    for p in (p1, p2):
        s += f'<path d="{p}" fill="none" stroke="{COPPER}" stroke-opacity=".35" stroke-width="3"/>'
        if not STATIC:
            s += f'<path d="{p}" pathLength="1000" class="pl"/>'
    for x in (520, 680):
        s += f'<circle cx="{x}" cy="70" r="7" fill="{COPPER}"/><circle cx="{x}" cy="70" r="2.6" fill="{MASK}"/>'
    s += f'<rect x="540" y="52" width="120" height="36" rx="8" fill="{MASK}" stroke="{MASK3}"/>'
    s += f'<text x="600" y="76" text-anchor="middle" class="mono" font-size="14" fill="{SILK}">pxn-ai</text>'
    s += f'<text x="600" y="112" text-anchor="middle" class="mono" font-size="13" fill="{SILK2}">thanks for stopping by · pxn-ai.github.io</text>'
    s += "</svg>\n"
    return write("footer.svg", s)


if __name__ == "__main__":
    header()
    terminal()
    section("01", "whoami", "", "sec-about.svg")
    section("02", "Selected builds", "schematic · layout · firmware · device", "sec-builds.svg")
    section("03", "More from my repos", "radio · games · AI · self-hosted", "sec-repos.svg")
    section("04", "Toolbox", "what I build with", "sec-toolbox.svg")
    section("05", "By the numbers", "", "sec-numbers.svg")
    section("06", "Activity", "contribution graph", "sec-activity.svg")
    button("btn-portfolio.svg", "globe", "Portfolio", "pxn-ai.github.io", "Open my portfolio website")
    button("btn-cv.svg", "doc", "Download CV", "PDF · 2 pages", "Download my CV as a PDF")
    button("btn-linkedin.svg", "in", "LinkedIn", "pasan-kaluarachchi", "Open my LinkedIn profile")
    button("btn-email.svg", "mail", "Email me", "say hello", "Send me an email")
    CARDS = [
        ("card-wavelink.svg", "01", "RF · software-defined radio", "WaveLink CDMA network",
         "A real-time, full-duplex network where several stations share 2.5 GHz with DS-CDMA. On top: chat, photo sharing, UNO and a racing game.",
         ["GNU Radio", "Python", "C++", "ANTSDR E200", "LDPC"], "wavelink-race.webp", (0.5, 0.5),
         "WaveLink CDMA radio network: a real-time, full-duplex multi-station network sharing the 2.5 GHz band with DS-CDMA on ANTSDR E200 radios, with chat, photo sharing, UNO and a racing game on top. Built with GNU Radio, Python and C++."),
        ("card-rpw.svg", "02", "IoT · edge AI · Team IoTrix", "Red Palm Weevil Detector",
         "A handheld device that listens for weevil activity through an acoustic sensor and classifies it on the device with an Edge Impulse model.",
         ["ESP32", "Altium", "Edge Impulse", "JLCPCB"], "rpw-device.webp", (0.5, 0.45),
         "Red Palm Weevil Detector by Team IoTrix: a handheld ESP32 device that listens through an acoustic sensor and classifies weevil activity on the device. I did the PCB, BOM and assembly files and the edge-AI model."),
        ("card-esp32.svg", "03", "PCB · 6 layers · personal", "ESP32-S3 dev board",
         "ESP32-S3 with an STM32 co-processor, IMU, compass, microSD, a camera connector, USB Power Delivery and an 80-LED matrix.",
         ["Altium", "ESP32-S3", "STM32", "USB-PD", "6-layer"], "esp32-top.webp", (0.5, 0.5),
         "Custom ESP32-S3 development board: a 6-layer board with an STM32 co-processor, IMU, compass, microSD, camera connector, USB Power Delivery and an 80-LED matrix."),
        ("card-micromouse.svg", "04", "PCB · robotics · Team Endurance", "Endurance 3.0 micromouse",
         "A modular 6-layer controller around an RP2354B, with DRV8874 motor drivers and an ICM-42688-P IMU. My part: schematic, layout, IMU driver.",
         ["Altium", "RP2354B", "C/C++", "IMU", "6-layer"], "mm-top.webp", (0.5, 0.5),
         "Endurance 3.0 micromouse board for Team Endurance: a modular 6-layer controller around an RP2354B with DRV8874 motor drivers and an ICM-42688-P IMU. I did the schematic, the 6-layer layout and the IMU driver."),
        ("card-fridge.svg", "05", "Edge AI · SPARK Challenge 46th", "Smart Fridge Add-on",
         "A fridge-door module: a PIR sensor wakes a Raspberry Pi that spots items with YOLO and reads expiry dates with OCR. An app tracks it all.",
         ["Raspberry Pi", "YOLO", "OCR", "Python"], "fridge-ui.webp", (0.5, 0.2),
         "Smart Fridge Add-on by Team Smart Freaks, 46th in the SPARK Challenge: a PIR sensor wakes a Raspberry Pi that recognises items with YOLO and reads expiry dates with OCR, with a companion app for inventory and expiry alerts."),
        ("card-cubesat.svg", "06", "Space · telemetry · ENTC UoM", "Project Phoenix CubeSat",
         "I integrated the camera payload and built the live ground-station dashboard: camera feed, map tracking, altitude and RSSI/SNR.",
         ["Camera payload", "Ground station", "Telemetry"], "cubesat-map.webp", (0.5, 0.5),
         "Project Phoenix CubeSat, onboard computing subsystem: I integrated the camera payload and built the live ground-station dashboard with camera feed, map tracking, altitude and RSSI/SNR, used in weather-balloon flight tests."),
    ]
    EX = os.path.join(HERE, "img-extra")
    CARDS += [
        ("card-ofdma.svg", "07", "RF · OFDMA mesh · 2.45 GHz", "OFDMA Mesh Chat",
         "Five ANTSDR E200 radios share one 2 MHz channel and all talk at once, with no hub. On top: chat, voice calls, Ludo and an arena battle.",
         ["GNU Radio", "PySide6", "C++17", "Python", "ANTSDR E200"], os.path.join(EX, "ofdma-network.png"), (0.5, 0.35),
         "OFDMA Mesh Chat: a full-duplex OFDMA mesh where up to five ANTSDR E200 software radios share one 2 MHz channel at 2.45 GHz with no hub, running a chat app with voice calls and two multiplayer games, Ludo and a real-time arena battle. GNU Radio, PySide6, C++17 and Python."),
        ("card-los.svg", "08", "Game · browser · multiplayer", "Last One Standing",
         "A voxel battle royale in the browser: up to 24 players glide onto a generated 2 km island, loot, drive and outlast the storm.",
         ["TypeScript", "Three.js", "Rapier3D", "Node.js", "Vite"], os.path.join(EX, "los-vista.jpg"), (0.5, 0.5),
         "Last One Standing: a browser voxel battle royale where up to 24 players and bots glide onto a procedurally generated 2 km island, loot weapons and vehicles and outlast the storm. TypeScript, Three.js, Rapier3D and a Node.js WebSocket server."),
        ("card-mechabot.svg", "09", "Robotics · embedded", "Mecanum robot",
         "A 4WD mecanum rover on an ESP32-S3. A compass holds its heading at 50 Hz while it strafes 8 ways, driven from a web UI it hosts itself.",
         ["ESP32-S3", "C", "PlatformIO", "HMC5983", "L298N"], "art:mecanum", None,
         "Mechabot, a 4WD mecanum-wheel robot on an ESP32-S3: an HMC5983 compass keeps it straight with 50 Hz proportional control while it drives and strafes in 8 directions, controlled from a web app the robot serves over its own Wi-Fi hotspot."),
        ("card-deepsurv.svg", "10", "AI · survival analysis · ByteRunners", "DeepSurv Breast Prognosis",
         "BioFusion Hackathon 2026 entry: Random Survival Forests and DeepSurv rank breast cancer survival risk on METABRIC. Best C-index 0.6641.",
         ["PyTorch", "scikit-survival", "Python", "METABRIC"], os.path.join(EX, "deepsurv-banner.png"), (0.5, 0.5),
         "DeepSurv Breast Prognosis, Team ByteRunners' entry for the BioFusion Hackathon 2026: Random Survival Forests and DeepSurv neural networks predict breast cancer survival risk on the METABRIC dataset, with a best C-index of 0.6641. I did the AI research and model architecture."),
        ("card-gallery.svg", "11", "Self-hosted · Raspberry Pi", "Gallery Server",
         "A photo and video gallery for a Raspberry Pi that installs as a phone app, with five local AI workers for faces, places and captions.",
         ["Node.js", "JavaScript", "ONNX Runtime", "FFmpeg", "PWA"], "art:gallery", None,
         "Gallery Server: a self-hosted photo and video gallery for Raspberry Pi and Linux that installs as an app on a phone, with five always-on local AI and cleanup workers for faces, places, captions, duplicates and clutter."),
        ("card-pipanel.svg", "12", "Dashboard · Raspberry Pi 5", "Pi Power Panel",
         "A live dashboard for a Raspberry Pi 5: CPU, GPU, temperature, memory, disk, network and fan speed, with a 60-second history.",
         ["React 19", "TypeScript", "TanStack", "Tailwind", "Recharts"], "art:panel", None,
         "Pi Power Panel: a real-time monitoring dashboard for a Raspberry Pi 5 showing CPU, GPU, temperature, memory, disk, network and fan speed with a 60-second rolling history. React 19, TypeScript, TanStack Start, Tailwind CSS and Recharts."),
    ]
    for c in CARDS:
        card(*c)
    toolbox()
    langs = [("Python", 6), ("HTML", 6), ("C++", 5), ("C", 2), ("CMake", 2), ("JS", 2), ("TS", 2)]
    numbers(langs, 27, 25)
    footer()
    print("ok", OUT)
