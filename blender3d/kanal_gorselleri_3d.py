"""
Pixel Drop kanal görselleri, Boşluk Topu sahnesinden Blender ile render edilir.

Çıktı (kanal3d/):
    profil-800x800.png      top boşluğun hemen üstünde, yukarıdan yakın çekim
    banner-2560x1440.png    geniş açı + "PIXEL DROP" yazısı güvenli alanda
    filigran-150x150.png    profil resminin küçüğü

Kullanım: python3 blender3d/kanal_gorselleri_3d.py
"""
import os
import sys

import bpy
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bosluk_topu as bt  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(KOK, "kanal3d")
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT2 = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
KARE = 153  # top boşluğa inerken, tam üstünde


def render(yol, w, h, kamera, hedef, lens, ornek=32):
    sc = bt.sahne_kur(1.0, ornek)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam = bpy.data.objects["Kamera"]
    cam.data.lens = lens
    cam.location = kamera
    bpy.data.objects["Hedef"].location = hedef
    sc.frame_set(KARE)
    sc.render.filepath = yol
    bpy.ops.render.render(write_still=True)


def yazi_golge(img, xy, metin, font, renk, golge=(40, 20, 80, 160), ofs=6, anchor="mm"):
    katman = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(katman).text((xy[0] + ofs, xy[1] + ofs), metin, font=font, fill=golge, anchor=anchor)
    katman = katman.filter(ImageFilter.GaussianBlur(8))
    img.alpha_composite(katman)
    ImageDraw.Draw(img).text(xy, metin, font=font, fill=renk, anchor=anchor)


def main():
    os.makedirs(OUT, exist_ok=True)
    gx, gy = bt.GX, bt.GY

    profil = os.path.join(OUT, "profil-800x800.png")
    render(profil, 800, 800, (gx + 0.35, gy - 1.5, 3.4), (gx, gy + 0.15, 0.25), 45)

    ham = os.path.join(OUT, "_banner_ham.png")
    render(ham, 2560, 1440, (gx - 1.3, gy - 2.9, 3.3), (gx - 1.25, gy + 0.9, 0.0), 30, ornek=24)
    b = Image.open(ham).convert("RGBA")
    # Güvenli alan (tüm cihazlarda görünür): ortadaki 1546x423
    cx, cy = 1280, 720
    sol = 560
    yazi_golge(b, (sol, cy - 45), "PIXEL DROP", ImageFont.truetype(FONT, 170), (255, 255, 255, 255), anchor="lm")
    yazi_golge(b, (sol + 6, cy + 85), "satisfying 3D loops · coded in Blender",
               ImageFont.truetype(FONT2, 52), (255, 236, 200, 255), ofs=3, anchor="lm")
    b.convert("RGB").save(os.path.join(OUT, "banner-2560x1440.png"))
    os.remove(ham)

    Image.open(profil).resize((150, 150), Image.LANCZOS).save(os.path.join(OUT, "filigran-150x150.png"))
    print("Hazır:", OUT)


if __name__ == "__main__":
    main()
