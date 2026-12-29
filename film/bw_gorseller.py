"""
Burn Window kanal görselleri: kovalamaca sahnesinden profil, banner, filigran.

    /opt/studyo/ortam/bin/python film/bw_gorseller.py
"""
import os
import sys

import bpy
from mathutils import Vector
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bw01_kovalamaca as bw  # noqa: E402

GECICI, HEDEF = os.path.abspath("cikti/bwgorsel"), "burn_window"


def cek(ad, en, boy, kare, konum, bakis, mercek):
    """Kamera, kuryenin o karedeki yerine göre konumlanır."""
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = en, boy
    q, _ = bw.yol(kare)
    c = s.camera
    c.data.sensor_fit, c.data.lens = "AUTO", mercek
    c.location = q + Vector(konum)
    c.rotation_euler = (q + Vector(bakis) - c.location).to_track_quat("-Z", "Y").to_euler()
    s.frame_set(kare)
    s.render.filepath = f"{GECICI}/{ad}.png"
    bpy.ops.render.render(write_still=True)
    r = Image.open(s.render.filepath).convert("RGB")
    p = r.point(lambda v: max(0, v - 130) * 2).filter(ImageFilter.GaussianBlur(en / 60))   # parıltı
    return ImageChops.screen(r, p.point(lambda v: int(v * 0.6)))


def main():
    os.makedirs(GECICI, exist_ok=True)
    os.makedirs(HEDEF, exist_ok=True)
    kam = bw.kur()
    s = bpy.context.scene
    s.cycles.samples, s.render.use_motion_blur, s.camera = 48, False, kam[0]
    kam[0].animation_data_clear()

    p = cek("profil", 800, 800, 23, (0.35, 3.0, -0.1), (0.0, 0, -0.05), 48)
    p.save(f"{HEDEF}/profil-800x800.png")
    p.resize((150, 150), Image.LANCZOS).save(f"{HEDEF}/filigran-150x150.png")

    b = cek("banner", 1280, 720, 23, (1.9, 5.2, -0.3), (1.5, 0, 0.35), 30).resize((2560, 1440), Image.LANCZOS)
    d = ImageDraw.Draw(b)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 96)
    for i, satir in enumerate(("BURN", "WINDOW")):   # 1546x423 güvenli alanın solu
        for kay, renk in ((5, (0, 0, 0)), (0, (255, 236, 214))):
            d.text((545 + kay, 665 + i * 108 + kay), satir, font=f, fill=renk, anchor="lm")
    b.save(f"{HEDEF}/banner-2560x1440.png")


if __name__ == "__main__":
    main()
