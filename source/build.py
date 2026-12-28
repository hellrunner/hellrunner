"""Рисует баннер и плашки профиля: python source/build.py   (нужны Pillow, numpy, Google Chrome, Windows-шрифты)"""
import base64
import io
import re
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / "assets"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
USER = "hellrunner"
S, U = 1536, 15.36                       # иконки в координатах 0..100
RED, WHITE = (178, 28, 32), (214, 205, 195)

# Все плашки по одной сетке: 1760x500, справа поле 810x420 - один снимок или два по 395. Без наклона и наложений,
# обрезка только по границам блоков.
# значок, имя до и после подчёркивания, что делает (две строки), метки, снимки: файл и обрезка (x, y, w, h)
CARDS = [
    ("center", "hlrn_", "center", "Ставит весь набор программ<br>после переустановки Windows", ("Rust", "Windows"),
     [("center", None)]),
    ("autostart", "hlrn_", "autostart", "Показывает, что стартует с Windows,<br>и помогает убрать лишнее", ("Rust", "Windows"),
     [("autostart", None)]),
    ("gamepad", "hlrn_", "ps5_gamepad", "Геймпад PS5 по Bluetooth как<br>проводной: курки, подсветка", ("Python", "Windows", "бета"),
     [("gamepad", None)]),
    ("bluetooth", "hlrn_", "bluetooth", "Честно показывает, что подключено,<br>и чинит сломанное сопряжение", ("Rust", "Windows"),
     [("bluetooth_devices", None), ("bluetooth_add", None)]),
    ("gymbro", "", "gymbro", "Тренировки в Telegram, камера<br>сама считает повторы", ("JavaScript", "Telegram", "бета"),
     [("gymbro_strength", None), ("gymbro_muscles", None)]),
    ("scanner", "git_", "vuln_scanner", "Ищет ключи, пароли и дыры<br>в репозиториях", ("Python", "ML"),
     [("scanner", (311, 384, 830, 430))]),
    ("passgen", "hlrn_", "pass_gen", "Генератор паролей<br>прямо в браузере", ("Web", "задеплоен"),
     [("passgen", (200, 390, 800, 410))]),
]


def blade(d, a, b, w, fat=0.45, rag=0.07, seed=0, n=26):
    """Штрих, острый с двух концов, с рваным краем."""
    rng = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    v = b - a
    t = v / np.hypot(*v)
    m = np.array([-t[1], t[0]])
    left, right = [], []
    for s in np.linspace(0, 1, n):
        k = (s / fat) ** 0.55 if s < fat else ((1 - s) / (1 - fat)) ** 0.55
        c = a + v * s
        j = rng.normal(0, rag, 2) * w * (0 < s < 1)
        left.append(tuple((c + m * (w / 2 * k + j[0])) * U))
        right.append(tuple((c - m * (w / 2 * k + j[1])) * U))
    d.polygon(left + right[::-1], fill=255)


def ring(d, r, w, start, end, seed, cx=50, cy=50):
    rng = np.random.default_rng(seed)
    n = 220
    out, inn = [], []
    wob = np.convolve(rng.normal(0, 1, n + 20), np.ones(7) / 7, "same")[10:n + 10]
    for i, s in enumerate(np.linspace(0, 1, n)):
        an = np.radians(start + (end - start) * s)
        k = min(1, (s / 0.10) ** 0.7, ((1 - s) / 0.22) ** 0.7) if 0 < s < 1 else 0
        k *= 0.82 + 0.25 * np.sin(s * 5 + 1)
        c = np.array([np.sin(an), -np.cos(an)])
        o, q = r + w / 2 * k + wob[i] * 0.3 * k, r - w / 2 * k + wob[-i] * 0.3 * k
        out.append(((cx + c[0] * o) * U, (cy + c[1] * o) * U))
        inn.append(((cx + c[0] * q) * U, (cy + c[1] * q) * U))
    d.polygon(out + inn[::-1], fill=255)


def glitch(mask, seed, count, shift):
    a, rng = np.asarray(mask).copy(), np.random.default_rng(seed)
    for _ in range(count):
        y, h = int(rng.uniform(0.2, 0.8) * S), int(rng.uniform(0.006, 0.02) * S)
        a[y:y + h] = np.roll(a[y:y + h], int(rng.choice([-1, 1]) * rng.uniform(0.4, 1) * shift * U), axis=1)
    return Image.fromarray(a)


def dumbbell(d):
    blade(d, (20, 53), (80, 47), 6, 0.5, seed=1)
    for x, h, w, s in ((31, 21, 8, 2), (69, 21, 8, 3), (23.5, 13, 6, 4), (76.5, 13, 6, 5)):
        blade(d, (x - 1, 50 - h), (x + 1, 50 + h), w, 0.5, seed=s)


def sight(d):
    ring(d, 17, 5.5, 10, 368, 7)
    for a, b, s in (((50, 20), (50, 44), 1), ((50, 80), (50, 56), 2), ((20, 50), (44, 50), 3), ((80, 50), (56, 50), 4)):
        blade(d, a, b, 5.5, 0.4, seed=s)


def key(d):
    ring(d, 10.5, 6.5, 20, 378, 3, 36, 37)
    blade(d, (41, 42), (77, 77), 7, 0.4, seed=4)
    blade(d, (62, 65), (74, 53), 6, 0.35, seed=5)
    blade(d, (69, 72), (79, 62), 5.5, 0.35, seed=6)


def icon(draw):
    red, white = Image.new("L", (S, S)), Image.new("L", (S, S))
    ring(ImageDraw.Draw(red), 41, 7.5, 28, 338, 4)
    draw(ImageDraw.Draw(white))
    im = Image.new("RGB", (S, S))
    im.paste(RED, (0, 0), glitch(red, 5, 6, 3))
    im.paste(WHITE, (0, 0), glitch(white, 3, 6, 2.6))
    return im.resize((256, 256), Image.LANCZOS)


def grunge(w, h, cracks):
    rng = np.random.default_rng(0x484C)
    a = np.zeros((h, w), "uint8")
    k = w * h // 30
    a[rng.integers(0, h, k), rng.integers(0, w, k)] = rng.integers(8, 48, k)
    for _ in range(cracks):
        x, y, way = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.28)
        for _ in range(int(rng.uniform(200, 600))):
            way += rng.uniform(-0.45, 0.45)
            x, y = (x + np.cos(way)) % w, (y + np.sin(way)) % h
            if rng.random() > 0.2:
                a[int(y) % h, int(x) % w] = rng.integers(20, 70)
    im = Image.new("RGBA", (w, h), (208, 199, 189, 0))
    im.putalpha(Image.fromarray(a))
    return im


def uri(im):
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def shot(html, w, h, out):
    with tempfile.TemporaryDirectory() as t:
        p, png = Path(t) / "p.html", Path(t) / "p.png"
        p.write_text("<!doctype html><meta charset=utf-8><style>*{margin:0;box-sizing:border-box}</style>" + html, "utf8")
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--user-data-dir={t}/u", f"--window-size={w},{h}",
                        f"--screenshot={png}", p.as_uri()], check=True, capture_output=True, timeout=90)
        Image.open(png).convert("RGB").crop((0, 0, w, h)).save(out, quality=92, method=6)


def cards():
    icons = {"center": Image.open(SRC / "icon_center.png").convert("RGB"),
             "autostart": Image.open(SRC / "icon_autostart.png").convert("RGB"),
             "bluetooth": Image.open(SRC / "icon_bluetooth.png").convert("RGB"),
             "gamepad": Image.open(SRC / "icon_gamepad.png").convert("RGB"),
             "gymbro": icon(dumbbell), "scanner": icon(sight), "passgen": icon(key)}

    def one(c):
        name, a, b, text, tags, shots = c
        w, h = 1760, 500
        pics = ""
        for file, crop in shots:
            im = Image.open(SRC / "shots" / f"{file}.png").convert("RGB")
            if crop:
                im = im.crop((crop[0], crop[1], crop[0] + crop[2], crop[1] + crop[3]))
            pics += f'<div><img src="{uri(im)}"></div>'
        shot(f"""<style>body{{width:{w}px;height:{h}px;overflow:hidden;position:relative;font-family:Bahnschrift;color:#d0c7bd;
        background:url({uri(grunge(w, h, 10))}),linear-gradient(90deg,#1b0b0b,#0d0c0c 45%,#0b0a0a)}}
        body:after{{content:"";position:absolute;inset:0;border:2px solid #3f2523;border-left:12px solid #9c2222}}
        #s{{position:absolute;right:40px;top:40px;width:810px;height:420px;display:flex;gap:20px}}
        #s div{{flex:1;overflow:hidden;background:#080808;outline:2px solid #57302d}} #s img{{width:100%;display:block}}
        #i{{position:absolute;left:52px;top:40px;width:160px;mix-blend-mode:lighten}}
        h1{{position:absolute;left:236px;top:78px;font:700 72px/84px Consolas;letter-spacing:-2px}}
        i{{font-style:normal;color:#e2413c}} p{{position:absolute;left:62px;top:232px;font-size:42px;line-height:54px;color:#c4bab1}}
        #t{{position:absolute;left:62px;bottom:40px;font-size:32px;color:#e2413c}} #t b{{display:inline-block;font-weight:400;border:2px solid #8d2b29;padding:3px 16px;margin-right:14px}}</style>
        <div id=s>{pics}</div><img id=i src="{uri(icons[name])}"><h1><i>{a}</i>{b}</h1><p>{text}</p>
        <div id=t>{"".join(f"<b>{t}</b>" for t in tags)}</div>""", w, h, OUT / f"{a}{b}.webp")

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, CARDS))


def year():
    """Публичный календарь: 53 недели по 7 уровней 0..4."""
    page = urllib.request.urlopen(f"https://github.com/users/{USER}/contributions", timeout=30).read().decode()
    days = sorted(re.findall(r'data-date="([\d-]+)"[^>]*?data-level="(\d)"', page))
    weeks = {}
    for d, lv in days:
        d = date.fromisoformat(d)
        weeks.setdefault(d.toordinal() - d.isoweekday() % 7, []).append(int(lv))
    return [weeks[k] for k in sorted(weeks)]


def moon(bg, cx, cy, r):
    rng = np.random.default_rng(13)
    n = 2 * r
    noise = np.zeros((n, n))
    for k, amp in ((5, 1), (11, .6), (24, .4), (60, .25), (150, .16)):
        t = Image.fromarray((rng.random((k, k)) * 255).astype("uint8")).resize((n, n), Image.BICUBIC)
        noise += np.asarray(t) / 255 * amp
    noise = (noise - noise.min()) / np.ptp(noise)
    yy, xx = np.mgrid[0:n, 0:n]
    rr = np.hypot(xx - r, yy - r) / r
    v = (0.35 + 0.75 * noise) * (0.72 + 0.4 * rr ** 2)
    im = np.stack([np.clip(v * c, 0, 255) for c in (142, 20, 22)], -1).astype("uint8")
    a = np.clip((1 - rr) * r / 2, 0, 1) * np.clip(1.75 - (yy / n) * 1.25, .5, 1)
    bg.paste(Image.fromarray(im), (cx - r, cy - r), Image.fromarray((a * 255).astype("uint8")))


def banner():
    """SVG: луна, дождь, логотип и город. Дом - неделя, этаж - день, свет - коммиты."""
    w, h = 1760, 760
    cx, cy, r = 880, 330, 300
    bg = Image.new("RGB", (w, h), (8, 7, 7))
    yy, xx = np.mgrid[0:h, 0:w]
    glow = np.clip(1 - np.hypot((xx - cx) / 980, (yy - cy - 90) / 520), 0, 1) ** 1.5 * 190
    bg.paste((104, 18, 18), (0, 0), Image.fromarray(glow.astype("uint8")))
    moon(bg, cx, cy, r)
    g = grunge(w, h, 26)
    bg.paste(g, (0, 0), g)
    b = io.BytesIO()
    bg.save(b, "JPEG", quality=86)
    back = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

    rng = np.random.default_rng(4)
    far = "M0 760"
    x = 0
    while x < w:
        bw, top = int(rng.integers(34, 90)), int(rng.integers(470, 590))
        far += f"V{top}H{x + bw}"
        x += bw
    far += "V760Z"
    weeks = year()
    step = w / len(weeks)
    body, lit, blink, dark = ["", "", ""], {1: "", 2: "", 3: "", 4: ""}, "", ""
    for i, days in enumerate(weeks):
        x0, bw = i * step, step + .5
        power = sum(days)
        floors = 7
        fh = 13
        top = h - 70 - floors * fh - int(rng.choice([0, 14, 30, 55, 85, 120], p=[.2, .2, .22, .18, .13, .07])) - min(power, 14) * 5
        tone = i % 2 if rng.random() < .8 else 2
        body[tone] += f"M{x0:.1f} {h}V{top}H{x0 + bw:.1f}V{h}Z"
        if rng.random() < .3:
            ax = x0 + bw * rng.uniform(.25, .75)
            body[tone] += f"M{ax:.1f} {top}v-{int(rng.integers(14, 40))}h2v40Z"
        for f in range((h - top - 12) // fh):
            lv = days[f] if f < len(days) else 0
            for k in range(3):
                p = f"M{x0 + 5 + k * 8.8:.1f} {top + 12 + f * fh}h6v7h-6Z"
                if not lv:
                    dark += p if rng.random() < .55 else ""
                else:
                    if rng.random() < .12:
                        blink += p
                    else:
                        lit[lv] += p
    colors = {1: "#8f2320", 2: "#c5302b", 3: "#ef4a3c", 4: "#ff8a66"}
    logo = Image.open(SRC / "logo.png")
    px = np.asarray(logo).copy()
    red = px[..., 0].astype(int) - px[..., 1] > 80
    px[red, :3] = (240, 52, 44)
    logo = Image.fromarray(px)
    W = 700
    H = round(W * logo.height / logo.width)
    x, y = cx - W // 2, 84
    im = '<use href="#l"/>'
    drops = [(int(rng.integers(0, 240)), int(rng.integers(0, 260)), int(rng.integers(16, 44))) for _ in range(7)]
    rain = "".join(f"M{a} {b}v{c}" for a, b, c in drops)
    (OUT / "city.svg").write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="HLRN">
<style>
.a,.b{{animation:g 6s steps(1) infinite}}.b{{animation-name:k}}
.r{{animation:r .9s linear infinite}}.q{{animation:r 1.6s linear infinite}}.w{{animation:w 5s steps(1) infinite}}.m{{animation:m 7s ease-in-out infinite}}
@keyframes g{{0%,90%,97%,100%{{transform:none}}91%{{transform:translateX(-26px)}}94%{{transform:translateX(16px)}}}}
@keyframes k{{0%,90%,97%,100%{{transform:none}}91%{{transform:translateX(30px)}}95%{{transform:translateX(-12px)}}}}
@keyframes r{{to{{transform:translateY(300px)}}}}
@keyframes w{{0%,40%,46%,80%{{opacity:1}}43%,83%,88%{{opacity:.15}}}}
@keyframes m{{0%,100%{{opacity:.25}}50%{{opacity:.75}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs><image id="l" href="{uri(logo)}" x="{x}" y="{y}" width="{W}" height="{H}"/>
<radialGradient id="h"><stop offset=".55" stop-color="#c22" stop-opacity=".5"/><stop offset="1" stop-color="#c22" stop-opacity="0"/></radialGradient>
<linearGradient id="f" x2="0" y2="1"><stop offset="0" stop-color="#1c0b0b"/><stop offset="1" stop-color="#0b0707"/></linearGradient>
<pattern id="p" width="240" height="300" patternUnits="userSpaceOnUse"><path d="{rain}" stroke="#d0c7bd" stroke-width="1.6" opacity=".34"/></pattern>
<pattern id="n" width="130" height="300" patternUnits="userSpaceOnUse"><path d="{rain}" stroke="#d0c7bd" opacity=".2"/></pattern>
<clipPath id="c0"><path d="M0 0H{w}V214H0ZM0 240H{w}V336H0ZM0 352H{w}V{h}H0Z"/></clipPath>
<clipPath id="c1"><path d="M0 214H{w}V240H0Z"/></clipPath><clipPath id="c2"><path d="M0 336H{w}V352H0Z"/></clipPath></defs>
<image href="{back}" width="{w}" height="{h}"/>
<circle class="m" cx="{cx}" cy="{cy}" r="430" fill="url(#h)"/>
<path d="{far}" fill="#2a0e0e"/>
<g transform="skewX(-6)"><rect class="q" x="-50" y="-300" width="{w + 200}" height="{h + 300}" fill="url(#n)"/></g>
<g clip-path="url(#c0)">{im}</g><g class="a"><g clip-path="url(#c1)">{im}</g></g><g class="b"><g clip-path="url(#c2)">{im}</g></g>
<path d="{body[0]}" fill="#060404"/><path d="{body[1]}" fill="#0b0606"/><path d="{body[2]}" fill="#100808"/><path d="{dark}" fill="#200e0e"/>
{''.join(f'<path d="{d}" fill="{colors[k]}"/>' for k, d in lit.items() if d)}<path class="w" d="{blink}" fill="#ff6a4d"/>
<g transform="skewX(-6)"><rect class="r" x="-50" y="-300" width="{w + 200}" height="{h + 300}" fill="url(#p)"/></g>
</svg>""", "utf8")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    banner()
    if "--banner" not in sys.argv:
        cards()
