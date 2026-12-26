#!/usr/bin/env python3
"""Make the pictures, beeps and icon that go inside the N95 app. Output: phone/extras/data/n95watch/"""
import glob, math, os, re, struct, subprocess, tempfile, wave
H = os.path.dirname(os.path.abspath(__file__)); OUT = H + "/../phone/extras/data/n95watch"; os.makedirs(OUT, exist_ok=True)
src = open(H + "/shapes.html").read(); svg = src[src.index("<svg"):src.index("<!-- Bottom Soft Key Bar -->")]
CH = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/*headless*shell")))[-1]
FLAT = "#07193a"
def grad(i, *st): return f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1">' + "".join(f'<stop offset="{o}%" stop-color="{c}"/>' for o, c in st) + "</linearGradient>"
X = lambda x, y, r, w, c="#fff": f'<path d="M{x-r} {y-r}L{x+r} {y+r}M{x-r} {y+r}L{x+r} {y-r}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" fill="none"/>'
TICK = lambda x, y, k, w, c="#fff": f'<path d="M{x-10*k} {y}l{7*k} {7*k} {14*k} {-15*k}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
DOTS = lambda x, y, g, r: "".join(f'<circle cx="{x+d}" cy="{y}" r="{r}" fill="#fff"/>' for d in (-g, 0, g))
defs = svg[svg.index("<defs>") + 6:svg.index("</defs>")] + "".join([
    grad("d-hero", (0, "#d8393f"), (48, "#a3161f"), (52, "#7c0c15"), (100, "#a81a24")), grad("d-rim", (0, "#ffd0cc"), (45, "#e8696b"), (100, "#96202a")),
    grad("d-orb", (0, "#ff9a90"), (42, "#ee2b2b"), (82, "#8f0a10"), (100, "#d8262b")), grad("d-pill", (0, "#f0545a"), (48, "#c9212b"), (52, "#a01019"), (100, "#c5232d")),
    grad("w-orb", (0, "#cfe0f5"), (42, "#7f9cc4"), (82, "#3b5680"), (100, "#6f8db8")), grad("w-pill", (0, "#7f95b8"), (48, "#566d93"), (52, "#435a80"), (100, "#5a7299"))])
LOOK = {"ok": ("ok-hero-bg", "ok-hero-rim", "ok-orb", "ok-up-pill"), "down": ("d-hero", "d-rim", "d-orb", "d-pill"), "wait": ("ok-hero-bg", "ok-hero-rim", "w-orb", "w-pill")}
def mark(look, x, y, k): return TICK(x, y, k, 4.6 * k) if look == "ok" else X(x, y, 8 * k, 5 * k) if look == "down" else DOTS(x, y, 8 * k, 2.8 * k)
def base():
    a = svg.index("<!-- Nseries Sapphire"); s = svg[a:svg.index("<!-- Signal Bars -->")]
    s += '<rect x="166" y="8" width="27" height="11" rx="2" fill="#06142b" stroke="#b5d0ed"/><rect x="193" y="10.5" width="3" height="6" rx="1" fill="#b5d0ed"/>'
    return s + ('<line x1="0" y1="292.5" x2="240" y2="292.5" stroke="#010714"/><rect y="293" width="240" height="27" fill="url(#ok-softbar)"/>'
                '<rect y="293" width="240" height="13" fill="url(#ok-glass-soft)"/><line x1="0" y1="293.5" x2="240" y2="293.5" stroke="#7eb4f0" stroke-opacity=".7"/>')
def hero(look, h, y=36, r=10):
    bg, rim, _, _ = LOOK[look]
    return (f'<rect x="8" y="{y+1.5}" width="224" height="{h}" rx="{r}" fill="#010714" fill-opacity=".65"/><rect x="8" y="{y}" width="224" height="{h}" rx="{r}" fill="url(#{bg})"/>'
            f'<path d="M8 {y+h*.49}V{y+r}a{r} {r} 0 0 1 {r}-{r}H{232-r}a{r} {r} 0 0 1 {r} {r}V{y+h*.49}z" fill="url(#ok-glass-soft)"/><rect x="8.5" y="{y+.5}" width="223" height="{h-1}" rx="{r-.5}" fill="none" stroke="url(#{rim})"/>')
def orb(look, x, y, R):
    k = R / 26
    return (f'<circle cx="{x}" cy="{y+1.5*k}" r="{R+.5*k}" fill="#010714" fill-opacity=".6"/><circle cx="{x}" cy="{y}" r="{R}" fill="url(#ok-chrome)"/><circle cx="{x}" cy="{y}" r="{23.5*k}" fill="#081c3a"/>'
            f'<circle cx="{x}" cy="{y}" r="{22*k}" fill="url(#{LOOK[look][2]})"/><ellipse cx="{x}" cy="{y-10*k}" rx="{15*k}" ry="{10*k}" fill="url(#ok-orb-gloss)"/>' + mark(look, x, y, k))
def panel(y, h): return f'<rect x="8" y="{y+1.5}" width="224" height="{h}" rx="9" fill="#010714" fill-opacity=".65"/><rect x="8.5" y="{y+.5}" width="223" height="{h-1}" rx="9" fill="{FLAT}" stroke="#447bc2"/>'
def page(w, h, body): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs>{defs}</defs>{body}</svg>'
pics = {}
for look in LOOK:
    pics["big_" + look] = (240, 320, base() + hero(look, 88) + orb(look, 45, 80, 26) + panel(132, 152))
    pics["long_" + look] = (240, 320, base() + hero(look, 36, 35, 9) + orb(look, 27, 53, 11.5) + panel(78, 208) + '<rect x="223" y="84" width="5" height="196" rx="2.5" fill="#020b1c"/>')
    pics["info_" + look] = (240, 320, base() + hero(look, 46) + panel(90, 194) + "".join(f'<line x1="16" y1="{120+i*27}" x2="224" y2="{120+i*27}" stroke="#1c447d"/>' for i in range(5)))
# ---- small pieces ----
def cut(a, b): return svg[svg.index(a):svg.index(b)]
ICON = [(cut("<!-- NAS Icon -->", "<!-- NAS Label -->"), 152.5), (cut("<!-- Plex Icon -->", "<!-- Plex Label -->"), 190), (cut("<!-- Internet Globe Icon -->", "<!-- Internet Label -->"), 263.5),
        (cut("<!-- Router Icon -->", "<!-- Router Label -->"), 226),
        ('<path d="M31 0l10 9h-3v9h-5v-6h-4v6h-5v-9h-3z" fill="url(#ok-silver-icon)" stroke="#091a36" stroke-width=".8"/><rect x="29" y="12" width="4" height="6" fill="#ffc13b"/>', 9),
        ('<path d="M26.500 9v-3a4.500 4.500 0 0 1 9 0v3" fill="none" stroke="#c9daf0" stroke-width="2"/><rect x="23" y="8.500" width="16" height="11" rx="2" fill="url(#ok-silver-icon)" stroke="#091a36" stroke-width=".8"/><circle cx="31" cy="13" r="1.800" fill="#102545"/><rect x="30.200" y="13" width="1.600" height="3.500" fill="#102545"/>', 10)]
def sel(x, y, w, h, extra=""): return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="url(#ok-sel-row)"/><rect x="{x+1}" y="{y+1}" width="{w-2}" height="{h/2-1}" rx="5" fill="url(#ok-glass-top)"/><rect x="{x+.5}" y="{y+.5}" width="{w-1}" height="{h-1}" rx="5.500" fill="none" stroke="#9fd1ff"/>' + extra)
def clip(x, y, w, h, inside, bg):       # one piece: bg is flat, the middle of a chosen row (34 high), or a hero (46 high)
    if bg == "flat": back = f'<rect x="0" y="0" width="{w}" height="{h}" fill="{FLAT}"/>'
    elif bg == "sel": back = sel(-20, (h - 34) / 2, w + 40, 34)
    else: back = f'<g transform="translate(-60 -48)">{hero(bg, 46)}</g>'
    return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{back}{inside}</svg>'
b = f'<rect width="266" height="262" fill="{FLAT}"/>' + sel(0, 0, 218, 35) + sel(0, 36, 209, 33)
for i, (art, mid) in enumerate(ICON):
    g = f'<g transform="translate({11-31} {11-mid})">{art}</g>'
    for y, bg in ((70, "flat"), (94, "sel"), (214, "ok"), (238, "down")): b += clip(i * 24, y, 22, 22, g, bg)
def pill(look, word, dot):
    inner = f'<rect x="1.500" y="1.500" width="61" height="19" rx="9.500" fill="url(#{LOOK[look][3]})" stroke="{dict(ok="#6fe3a0", down="#ffb3b0", wait="#b9cbe6")[look]}"/><rect x="4" y="2.500" width="56" height="8" rx="4" fill="#fff" fill-opacity=".2"/>'
    inner += f'<circle cx="12" cy="11" r="5.500" fill="{dict(ok="#074721", down="#5a0408", wait="#23395c")[look]}" stroke="#fff" stroke-opacity=".7" stroke-width=".9"/>' + dot
    return inner + f'<text x="39.500" y="15" text-anchor="middle" font-family="DejaVu Sans Condensed" font-weight="700" font-size="11" fill="#fff">{word}</text>'
P = [pill("ok", "UP", TICK(12, 11.2, .27, 1.6)), pill("down", "DOWN", X(12, 11, 2, 1.6)), pill("wait", "WAIT", DOTS(12, 11, 2.6, .9)), pill("wait", "OFF", '<path d="M9.500 11h5" stroke="#fff" stroke-width="1.600"/>')]
def small(look, m): return f'<circle cx="11" cy="11" r="8.500" fill="url(#{LOOK[look][3]})" stroke="{dict(ok="#6fe3a0", down="#ffb3b0", wait="#b9cbe6")[look]}"/>' + m
S = [small("ok", TICK(11, 11.300, .43, 2)), small("down", X(11, 11, 3, 2)), small("wait", DOTS(11, 11, 3.600, 1.200)), small("wait", '<path d="M7.500 11h7" stroke="#fff" stroke-width="2"/>')]
for i in range(4):
    b += clip(i * 24, 118, 22, 22, S[i], "flat") + clip(i * 24, 142, 22, 22, S[i], "sel") + clip(i * 66, 166, 64, 22, P[i], "flat") + clip(i * 66, 190, 64, 22, P[i], "sel")
pics["bits"] = (266, 262, b)
with tempfile.TemporaryDirectory() as T:
    todo = []
    for name, (w, h, body) in pics.items():
        open(f"{T}/{name}.html", "w").write(f'<body style="margin:0;background:{FLAT}">' + page(w, h, body).replace("<svg xmlns", '<svg style="display:block" xmlns', 1))
        todo.append(subprocess.Popen([CH, "--no-sandbox", "--hide-scrollbars", f"--user-data-dir={T}/p{name}", f"--window-size={w},{h}", f"--screenshot={OUT}/{name}.png", f"file://{T}/{name}.html"], stdout=-3, stderr=-3))
    for p in todo: p.wait(40)
def beep(name, notes, rate=16000):
    d = []
    for f, sec in notes:
        n = int(rate * sec)
        for i in range(n): d.append(int(9000 * min(1, i / 160, (n - i) / 160) * math.sin(6.28318 * f * i / rate)) if f else 0)
    with wave.open(f"{OUT}/{name}.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(struct.pack(f"<{len(d)}h", *d))
beep("down", [(0, .05), (1320, .09), (0, .08), (1320, .09), (0, .1)]); beep("up", [(0, .05), (990, .12), (0, .1)])
open(H + "/icon.svg", "w").write('''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1 Tiny//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11-tiny.dtd">
<svg xmlns="http://www.w3.org/2000/svg" version="1.1" baseProfile="tiny" width="100%" height="100%" viewBox="0 0 64 64">
<rect x="4" y="4" width="56" height="56" rx="12" fill="#b5d8ff"/><rect x="6" y="6" width="52" height="52" rx="10" fill="#0e3b7d"/><rect x="6" y="6" width="52" height="25" rx="10" fill="#2f6fc4"/>
<circle cx="32" cy="32" r="19" fill="#e4eef9"/><circle cx="32" cy="32" r="16" fill="#0f803d"/><circle cx="32" cy="31" r="14.500" fill="#24c766"/>
<path d="M24 32L30 38L41 26" fill="none" stroke="#ffffff" stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/></svg>
''')
