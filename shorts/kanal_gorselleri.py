#!/usr/bin/env python3
"""Cebe Para Kalır kanal görselleri: profil resmi, banner, filigran.

Kullanım: python3 shorts/kanal_gorselleri.py   ->  kanal/ klasörü
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FD = "/usr/share/fonts/opentype/inter/"
BLACK, XBOLD, BOLD = FD + "Inter-Black.otf", FD + "Inter-ExtraBold.otf", FD + "Inter-Bold.otf"
BG_TOP, BG_BOT = (6, 46, 34), (3, 20, 16)
ACCENT, GREEN, WHITE, MUTED = (255, 214, 10), (34, 197, 94), (255, 255, 255), (167, 196, 182)
DARK = (3, 20, 16)
OUT = Path(__file__).resolve().parent.parent / "kanal"


def f(path, size):
    return ImageFont.truetype(path, size)


def gradient(w, h, top=BG_TOP, bot=BG_BOT):
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col.putpixel((0, y), tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    return col.resize((w, h))


def coin(size, ss=4):
    """Sarı madeni para + ₺ işareti, şeffaf zeminde."""
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, S - 1, S - 1], fill=(214, 168, 0))           # kenar
    m = int(S * 0.07)
    d.ellipse([m, m, S - 1 - m, S - 1 - m], fill=ACCENT)           # yüz
    m2 = int(S * 0.13)
    d.ellipse([m2, m2, S - 1 - m2, S - 1 - m2], outline=(214, 168, 0),
              width=max(2, int(S * 0.02)))                         # iç halka
    fnt = f(BLACK, int(S * 0.56))
    bb = d.textbbox((0, 0), "₺", font=fnt)
    d.text(((S - (bb[2] - bb[0])) / 2 - bb[0], (S - (bb[3] - bb[1])) / 2 - bb[1]),
           "₺", font=fnt, fill=DARK)
    return im.resize((size, size), Image.LANCZOS)


def shadow(img, radius, offset=(0, 0), alpha=140):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(img.getchannel("A").point(lambda v: v * alpha // 255))
    return sh.filter(ImageFilter.GaussianBlur(radius)), offset


def profil():
    """YouTube profil resmini daire içinde gösterir: yazı yok, büyük para."""
    S, cs = 800, 600
    im = gradient(S, S).convert("RGBA")
    c = coin(cs)
    sh, _ = shadow(c, 18)
    o = (S - cs) // 2
    im.alpha_composite(sh, (o, o + 14))
    im.alpha_composite(c, (o, o))
    im.convert("RGB").save(OUT / "profil-800x800.png")


def banner():
    W, H = 2560, 1440
    im = gradient(W, H).convert("RGBA")
    d = ImageDraw.Draw(im)
    # arka planda soluk, dağınık paralar (yalnız geniş ekranda görünür)
    for x, y, s, a in [(120, 140, 260, 50), (2180, 980, 300, 50), (300, 1050, 180, 40),
                       (2250, 160, 200, 40), (60, 600, 140, 30), (2400, 620, 150, 30)]:
        c = coin(s)
        c.putalpha(c.getchannel("A").point(lambda v, a=a: v * a // 255))
        im.alpha_composite(c, (x, y))
    # Güvenli alan (tüm cihazlarda görünen): ortada 1546x423
    sx, sy, sw, sh_ = (W - 1546) // 2, (H - 423) // 2, 1546, 423
    cs = 300
    c = coin(cs)
    shd, _ = shadow(c, 14)
    cx, cy = sx + 40, sy + (sh_ - cs) // 2
    im.alpha_composite(shd, (cx, cy + 10))
    im.alpha_composite(c, (cx, cy))
    tx = cx + cs + 60
    d.text((tx, sy + 62), "CEBE PARA KALIR", font=f(BLACK, 112), fill=WHITE)
    d.text((tx, sy + 200), "Her gün 60 saniyede", font=f(BOLD, 64), fill=MUTED)
    t1 = "bir para ipucu"
    d.text((tx, sy + 280), t1, font=f(XBOLD, 64), fill=ACCENT)
    # sağ üstte yükleme etiketi (güvenli alan içinde)
    im.convert("RGB").save(OUT / "banner-2560x1440.png")
    # kontrol için güvenli alan çizili kopya (yüklenmez)
    chk = im.copy()
    ImageDraw.Draw(chk).rectangle([sx, sy, sx + sw, sy + sh_], outline=(255, 0, 0, 255), width=6)
    return chk


def filigran():
    im = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    im.alpha_composite(coin(150))
    im.save(OUT / "filigran-150x150.png")


def main():
    OUT.mkdir(exist_ok=True)
    profil()
    chk = banner()
    filigran()
    return chk


if __name__ == "__main__":
    import sys
    chk = main()
    if len(sys.argv) > 1:
        chk.convert("RGB").save(sys.argv[1])
    print("✓", *sorted(p.name for p in OUT.iterdir()))
