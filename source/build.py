"""Рисует баннер и плашки профиля: python source/build.py   (нужны Pillow, numpy, Google Chrome, Windows-шрифты)"""
import base64
import io
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / "assets"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
S, U = 1536, 15.36                       # иконки в координатах 0..100
RED, WHITE = (178, 28, 32), (214, 205, 195)

# файл, имя до и после подчёркивания, что делает, метка
CARDS = [
    ("autostart", "hlrn_", "autostart", "Показывает, что стартует с Windows, и убирает лишнее", "Rust"),
    ("gymbro", "", "gymbro", "Тренировки в Telegram, камера сама считает повторы", "JavaScript"),
    ("scanner", "git_", "vuln_scanner", "Ищет ключи, пароли и уязвимости в репозиториях", "Python"),
    ("passgen", "hlrn_", "pass_gen", "Генератор паролей, работает прямо в браузере", "Web"),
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
        Image.open(png).convert("RGB").crop((0, 0, w, h)).quantize(200, dither=Image.Dither.NONE).save(out, optimize=True)


def cards():
    icons = {"autostart": Image.open(SRC / "icon_autostart.png").convert("RGB"),
             "gymbro": icon(dumbbell), "scanner": icon(sight), "passgen": icon(key)}
    g = uri(grunge(1760, 260, 9))
    for name, a, b, text, tag in CARDS:
        shot(f"""<style>body{{width:1760px;height:260px;background:url({g}),linear-gradient(90deg,#1d0c0c,#111010 38%,#0c0b0b);
        border:2px solid #3a2a28;border-left:12px solid #721919;display:flex;align-items:center;font-family:Bahnschrift;color:#d0c7bd}}
        img{{width:190px;margin:0 44px 0 36px;mix-blend-mode:lighten}} b{{font:700 74px Consolas;color:#d0c7bd;display:block;line-height:86px}}
        i{{font-style:normal;color:#d63e3a}} p{{font-size:46px;margin-top:10px;color:#b3aaa3;white-space:nowrap}}
        span{{position:absolute;right:44px;top:36px;font-size:36px;color:#d63e3a;border:2px solid #8d2b29;padding:4px 18px}}</style>
        <img src="{uri(icons[name])}"><div><b><i>{a}</i>{b}</b><p>{text}</p></div><span>{tag}</span>""",
             1760, 260, OUT / f"{name}.png")


def banner():
    """SVG: фон и логотип картинками, лёгкий глитч на CSS."""
    w, h = 1760, 600
    moon = Image.new("L", (S, S))
    ring(ImageDraw.Draw(moon), 43, 6, 28, 338, 4)
    moon = glitch(moon, 5, 9, 4).resize((900, 900), Image.LANCZOS).point(lambda v: v * 0.62)
    bg = Image.new("RGB", (w, h), (9, 9, 9))
    yy, xx = np.mgrid[0:h, 0:w]
    glow = np.clip(1 - np.hypot((xx - w / 2) / 800, (yy - h / 2) / 420), 0, 1) ** 1.6 * 105
    bg.paste((114, 25, 25), (0, 0), Image.fromarray(glow.astype("uint8")))
    bg.paste((150, 26, 28), ((w - 900) // 2, (h - 900) // 2 + 6), moon)
    g = grunge(w, h, 26)
    bg.paste(g, (0, 0), g)
    b = io.BytesIO()
    bg.save(b, "JPEG", quality=84)
    back = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    logo = uri(Image.open(SRC / "logo.png"))
    lw, lh = Image.open(SRC / "logo.png").size
    W = 760
    H = round(W * lh / lw)
    x, y = (w - W) // 2, 46
    im = f'<use href="#l"/>'
    (OUT / "banner.svg").write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="HLRN">
<style>
.a,.b{{animation:g 7s steps(1) infinite}}.b{{animation-name:k}}
@keyframes g{{0%,91%,97%,100%{{transform:none}}92%{{transform:translateX(-22px)}}94%{{transform:translateX(14px)}}}}
@keyframes k{{0%,91%,97%,100%{{transform:none}}92%{{transform:translateX(26px)}}95%{{transform:translateX(-10px)}}}}
@media (prefers-reduced-motion:reduce){{.a,.b{{animation:none}}}}
</style>
<defs><image id="l" href="{logo}" x="{x}" y="{y}" width="{W}" height="{H}"/>
<clipPath id="c0"><path d="M0 0H{w}V170H0ZM0 196H{w}V318H0ZM0 336H{w}V{h}H0Z"/></clipPath>
<clipPath id="c1"><path d="M0 170H{w}V196H0Z"/></clipPath><clipPath id="c2"><path d="M0 318H{w}V336H0Z"/></clipPath></defs>
<image href="{back}" width="{w}" height="{h}"/>
<g clip-path="url(#c0)">{im}</g><g class="a"><g clip-path="url(#c1)">{im}</g></g><g class="b"><g clip-path="url(#c2)">{im}</g></g>
</svg>""", "utf8")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    banner()
    cards()
