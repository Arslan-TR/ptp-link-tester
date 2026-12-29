#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""README ve arayuz gorsellerini cizer / draws the README and window images.

    python tools/make_art.py

Yalnizca gelistirme icindir: Microsoft Edge (SVG -> PNG) ve Pillow gerekir.
Programin kendisi hazir PNG dosyalarini kullanir, ek paket istemez.
"""
import math
import os
import random
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
DISPLAY = "Bahnschrift, 'Segoe UI', sans-serif"
BODY = "'Segoe UI', sans-serif"
INK, MUTED, BEAM = "#EAF1FF", "#A3B3DD", "#5CC8FF"

DEFS = """<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0A1436"/>
 <stop offset=".62" stop-color="#16296B"/><stop offset="1" stop-color="#34509E"/></linearGradient>
<linearGradient id="bowl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7FAFF"/>
 <stop offset=".55" stop-color="#C3CEE8"/><stop offset="1" stop-color="#7284B4"/></linearGradient>
<linearGradient id="face" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9FB0D8"/>
 <stop offset="1" stop-color="#EDF3FF"/></linearGradient>
<linearGradient id="metal" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6D7CA6"/>
 <stop offset=".45" stop-color="#E3EAFA"/><stop offset="1" stop-color="#7686B2"/></linearGradient>
<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B2A5C"/>
 <stop offset="1" stop-color="#0D1740"/></linearGradient>
<pattern id="holes" width="3" height="3" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r=".62" fill="#4C5E92"/></pattern>
<filter id="glow" x="-10%" y="-200%" width="120%" height="500%"><feGaussianBlur stdDeviation="14 9"/></filter>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="16"/></filter>
</defs>"""


def dish():
    """Saga bakan canak; besleme ucu (150, 88)."""
    return """
<rect x="77" y="86" width="7" height="60" rx="2" fill="url(#metal)"/>
<rect x="70" y="132" width="21" height="5" rx="1.5" fill="#8C9BC4"/>
<rect x="46" y="77" width="26" height="22" rx="3" fill="url(#bowl)"/>
<path d="M50 80v16M54 80v16M58 80v16M62 80v16" stroke="#6577A8" stroke-width="1.4"/>
<path d="M104 46C62 58 62 118 104 130Z" fill="url(#bowl)"/>
<path d="M80 72h-10v32h10" fill="none" stroke="#6577A8" stroke-width="3"/>
<ellipse cx="104" cy="88" rx="11" ry="42" fill="url(#face)"/>
<ellipse cx="104" cy="88" rx="10" ry="40.5" fill="url(#holes)"/>
<ellipse cx="104" cy="88" rx="11" ry="42" fill="none" stroke="#FFFFFF" stroke-width="1.6"/>
<path d="M104 84.5h32v7h-32z" fill="url(#bowl)"/>
<path d="M134 82l14-3v18l-14-3z" fill="url(#bowl)"/>
<ellipse cx="148" cy="88" rx="2.6" ry="9" fill="#BFEAFF"/>"""


def building(x, y, w, h, seed, cell=13, lit=.62):
    r = random.Random(seed)
    s = '<rect x="%g" y="%g" width="%g" height="%g" fill="url(#wall)"/>' % (x, y, w, h)
    s += '<rect x="%g" y="%g" width="%g" height="4" fill="#3A4E93"/>' % (x - 2, y - 2, w + 4)
    yy = y + 9
    while yy + cell * .6 < y + h + cell:
        xx = x + 7
        while xx + cell * .8 <= x + w - 4:
            c = r.choice(["#FFD98A", "#FFE7B3", "#F7C667"]) if r.random() < lit else "#24356F"
            s += '<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (xx, yy, cell * .8, cell * .6, c)
            xx += cell
        yy += cell * .95
    return s


def beam(x0, x1, y, amp, seed=7, step=5.0):
    """Her cubuk bir yoklama: arayuzdeki demetle ayni dil."""
    r = random.Random(seed)
    n = int((x1 - x0) / step)
    bars = ""
    for i in range(1, n):
        t = i / n
        env = math.sin(math.pi * t) ** .8 * (.55 + .45 * abs(math.sin(t * 9.4 + .6)))
        h = max(1.5, amp * env * (.35 + .65 * r.random()))
        bars += "M%.1f %.1fV%.1f" % (x0 + i * step, y - h, y + h)
    return ('<rect x="%g" y="%g" width="%g" height="%g" fill="%s" filter="url(#glow)" opacity=".6"/>'
            '<path d="%s" stroke="#3E9BEF" stroke-width="%g" opacity=".85"/>'
            '<path d="M%g %gH%g" stroke="#DDF4FF" stroke-width="3" stroke-linecap="round"/>'
            % (x0, y - amp * .16, x1 - x0, amp * .32, BEAM, bars, step * .42, x0, y, x1))


def stars(w, h, n, seed):
    r = random.Random(seed)
    return "".join('<circle cx="%.0f" cy="%.0f" r="%.1f" fill="#fff" opacity="%.2f"/>'
                   % (r.random() * w, r.random() * h, .5 + r.random() * .9, .2 + r.random() * .55) for _ in range(n))


def text(x, y, s, size, fill=INK, font=BODY, weight=400, anchor="middle", extra=""):
    return ('<text x="%g" y="%g" font-family="%s" font-size="%g" font-weight="%d" fill="%s" text-anchor="%s" %s>%s</text>'
            % (x, y, font, size, weight, fill, anchor, extra, s))


def svg(w, h, body):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s%s</svg>' % (w, h, w, h, DEFS, body)


def flip(body, w):
    return '<g transform="translate(%g 0) scale(-1 1)">%s</g>' % (w, body)


def banner():
    w, h, y = 1600, 560, 226
    r = random.Random(3)
    far, x = "", 0
    while x < w:
        bw = r.randint(34, 80)
        bh = r.randint(30, 105)
        far += '<rect x="%d" y="%d" width="%d" height="%d" fill="#22377F" opacity=".75"/>' % (x, h - bh, bw, bh)
        x += bw + r.randint(0, 14)
    side = building(-10, 366, 330, 210, 5, 27) + '<g transform="translate(-20 0) scale(2.57)">%s</g>' % dish()
    # canagin besleme ucu: x = -20 + 150*2.57 = 365.5, y = 88*2.57 = 226
    b = '<rect width="1600" height="560" fill="url(#sky)"/>' + stars(w, 330, 110, 11)
    b += '<ellipse cx="800" cy="600" rx="760" ry="120" fill="#6C8FE0" opacity=".35" filter="url(#soft)"/>' + far
    b += side + flip(side, w) + beam(368, w - 368, y, 62)
    b += text(800, 402, "PtP Link Tester", 92, "#FFFFFF", DISPLAY, 600)
    return w, h, svg(w, h, b)


LAPTOP = ('<rect x="-34" y="-44" width="68" height="46" rx="4" fill="#0D1740" stroke="#C3CEE8" stroke-width="3"/>'
          '<path d="M-46 4H46L40 12H-40Z" fill="#C3CEE8"/>')
DESKTOP = ('<rect x="-42" y="-50" width="84" height="54" rx="4" fill="#0D1740" stroke="#C3CEE8" stroke-width="3"/>'
           '<path d="M-6 4H6V14H-6Z" fill="#8C9BC4"/><rect x="-22" y="13" width="44" height="4" rx="2" fill="#C3CEE8"/>')


def topology(L):
    w, h, y = 1600, 420, 176
    b = '<rect width="1600" height="420" rx="18" fill="url(#sky)"/>'
    one = ('<path d="M196 %d H352" stroke="#FFD98A" stroke-width="5"/>' % y
           + '<g transform="translate(240 22) scale(1.75)">%s</g>' % dish())
    b += one + flip(one, w) + beam(506, w - 506, y, 44, 12)
    for x, icon, name, role in ((130, DESKTOP, L["pc"], L["server"]), (w - 130, LAPTOP, L["laptop"], L["client"])):
        b += '<g transform="translate(%d %d) scale(1.25)">%s</g>' % (x, y + 14, icon)
        b += text(x, 286, name, 30, INK, DISPLAY, 600) + text(x, 322, role, 23, BEAM)
    for x, s in ((400, L["b1"]), (w - 400, L["b2"])):
        b += text(x, 312, s, 26, INK, DISPLAY, 600)
    for x in (274, w - 274):
        b += text(x, y - 22, "Ethernet", 21, "#FFD98A")
    b += text(800, 276, L["air"], 26, INK, DISPLAY, 600)
    b += text(800, 378, L["foot"], 24, MUTED)
    return w, h, svg(w, h, b)


def clock(x, y, r, a1, a2):
    s = '<circle cx="%g" cy="%g" r="%g" fill="#0D1740" stroke="#C3CEE8" stroke-width="5"/>' % (x, y, r)
    for i in range(12):
        a = math.radians(i * 30)
        s += '<path d="M%.1f %.1fL%.1f %.1f" stroke="#8C9BC4" stroke-width="3"/>' % (
            x + math.sin(a) * r * .78, y - math.cos(a) * r * .78, x + math.sin(a) * r * .88, y - math.cos(a) * r * .88)
    for a, ln, sw in ((a1, .48, 6), (a2, .7, 4)):
        a = math.radians(a)
        s += '<path d="M%g %gL%.1f %.1f" stroke="#EAF1FF" stroke-width="%d" stroke-linecap="round"/>' % (
            x, y, x + math.sin(a) * r * ln, y - math.cos(a) * r * ln, sw)
    return s


def ptp_vs(L):
    w, h = 1600, 470
    b = '<rect width="1600" height="470" rx="18" fill="#0A1436"/>'
    b += '<rect x="24" y="24" width="764" height="422" rx="14" fill="url(#sky)"/>'
    b += '<rect x="812" y="24" width="764" height="422" rx="14" fill="#111C47"/>'
    # sol: PtP
    b += text(406, 84, L["l_title"], 38, "#FFFFFF", DISPLAY, 600) + text(406, 122, L["l_q"], 25, MUTED)
    one = '<g transform="translate(30 102) scale(1.35)">%s</g>' % dish()
    b += one + flip(one, 812) + beam(235, 577, 220.8, 34, 4)
    b += text(406, 350, L["l_a"], 27, BEAM, BODY, 600) + text(406, 398, L["l_yes"], 25, "#7BE8AE", BODY, 600)
    # sag: PTP
    b += text(1194, 84, L["r_title"], 38, "#FFFFFF", DISPLAY, 600) + text(1194, 122, L["r_q"], 25, MUTED)
    b += clock(1010, 222, 62, 300, 60) + clock(1378, 222, 62, 300, 60)
    b += '<path d="M1092 222H1296" stroke="#C3CEE8" stroke-width="4" stroke-dasharray="4 12" stroke-linecap="round"/>'
    b += text(1194, 350, L["r_a"], 27, "#C3CEE8", BODY, 600) + text(1194, 398, L["r_no"], 25, "#FFC37A", BODY, 600)
    return w, h, svg(w, h, b)


TR = {"pc": "Masaüstü PC", "laptop": "Laptop", "server": "Sunucu", "client": "Hız Testi / Canlı İzleme",
      "b1": "Köprü 1 (AP)", "b2": "Köprü 2 (İstemci)", "air": "5 GHz kablosuz hat",
      "foot": "Program iki uçta da çalışır. Aradaki hattın tamamını ölçer; internet kullanmaz.",
      "l_title": "PtP: noktadan noktaya bağlantı", "l_q": "İki nokta arasındaki hat ne kadar hızlı?",
      "l_a": "Hız · gecikme · jitter · paket kaybı", "l_yes": "Bu program bunu ölçer",
      "r_title": "PTP: saat eşitleme protokolü", "r_q": "İki cihazın saati birebir aynı mı?",
      "r_a": "IEEE 1588 Precision Time Protocol", "r_no": "Bu programın konusu değil"}
EN = {"pc": "Desktop PC", "laptop": "Laptop", "server": "Server", "client": "Speed Test / Live Monitor",
      "b1": "Bridge 1 (AP)", "b2": "Bridge 2 (Client)", "air": "5 GHz wireless link",
      "foot": "The program runs at both ends. It measures the whole path between them, without internet.",
      "l_title": "PtP: point-to-point link", "l_q": "How fast is the link between two points?",
      "l_a": "Speed · latency · jitter · packet loss", "l_yes": "This program measures it",
      "r_title": "PTP: clock sync protocol", "r_q": "Do two devices show exactly the same time?",
      "r_a": "IEEE 1588 Precision Time Protocol", "r_no": "Not what this program does"}


def unit():
    return 190, 160, svg(190, 160, building(-4, 142, 160, 30, 5, 13) + dish())


def sky():
    return 2600, 160, svg(2600, 160, '<rect width="2600" height="160" fill="url(#sky)"/>' + stars(2600, 110, 130, 21))


def icon():
    b = '<rect width="64" height="64" rx="14" fill="url(#sky)"/>'
    d = '<g transform="translate(-24 -10) scale(.48)">%s</g>' % dish().replace('height="60"', 'height="34"')
    return 64, 64, svg(64, 64, b + d + '<path d="M48 32.2H62" stroke="#DDF4FF" stroke-width="3"/>'
                       '<path d="M52 26V38M57 22V42" stroke="#5CC8FF" stroke-width="2.4"/>')


def render(name, art, scale=1.0, colors=None):
    w, h, s = art
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page, png = os.path.join(tmp, "a.html"), os.path.join(tmp, "a.png")
        with open(page, "w", encoding="utf-8") as fh:
            fh.write('<!doctype html><meta charset="utf-8"><style>body{margin:0;overflow:hidden}svg{display:block}</style>' + s)
        # Edge cok kucuk pencere acamaz: buyuk ac, sonra kirp
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        "--user-data-dir=" + os.path.join(tmp, "p"), "--default-background-color=00000000",
                        "--force-device-scale-factor=%g" % scale, "--window-size=%d,%d" % (max(w, 600), max(h, 600)),
                        "--screenshot=" + png, "file:///" + page.replace("\\", "/")],
                       check=True, capture_output=True, timeout=90)
        im = Image.open(png).convert("RGBA").crop((0, 0, round(w * scale), round(h * scale)))
        if colors:
            im = im.quantize(colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        path = os.path.join(OUT, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, optimize=True)
        print("%-28s %5dx%-5d %4d KB" % (name, im.width, im.height, os.path.getsize(path) // 1024))


def main():
    jobs = [("banner.png", banner(), 1, None)]
    for lang, L in (("tr", TR), ("en", EN)):
        jobs += [("topology-%s.png" % lang, topology(L), 1, None), ("ptp-%s.png" % lang, ptp_vs(L), 1, None)]
    jobs.append(("ui/icon.png", icon(), 1, None))
    for tag, k in (("100", 1), ("150", 1.5), ("200", 2)):
        jobs += [("ui/left-%s.png" % tag, unit(), k, None), ("ui/sky-%s.png" % tag, sky(), k, None)]
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda j: render(*j), jobs))
    for tag in ("100", "150", "200"):   # sag uc = sol ucun aynasi
        im = Image.open(os.path.join(OUT, "ui/left-%s.png" % tag))
        im.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(os.path.join(OUT, "ui/right-%s.png" % tag), optimize=True)


if __name__ == "__main__":
    main()
