"""
3D Shorts #17: "Halka Ksilofon" (Name the song #6) - çember şeklinde dizilmiş renkli ksilofon tahtaları.
Işıklı bir top çember boyunca tam bir tur atar ve üzerinden geçtiği her tahtaya dokunur; tahtalar
notaların zamanına göre dizildiğinden ritim çemberde boşluklar olarak görünür (uzun nota = geniş
aralık). Kısa tahta = ince ses. Vurulan tahta aşağı esner ve parlar, merkezdeki çekirdek notanın
renginde nabız atar.

Melodi: "In the Hall of the Mountain King" (Edvard Grieg, Peer Gynt, 1875; kamu malı) ana teması,
la minöre aktarılmış. Top 8 saniyede tam bir tur atar: döngü kusursuz, son nota döngünün %84'ünde,
ardından kısa bir sessiz yay ve tema baştan.

Kullanım:
    python3 blender3d/halka_ksilofon.py --cikti cikti/ksilofon --onizleme --kareler 1,40,120,200,230
    python3 blender3d/halka_ksilofon.py --cikti cikti/ksilofon
    python3 blender3d/montaj.py cikti/ksilofon --video videolar/3d-17-halka-ksilofon.mp4 --yazi "CAN YOU NAME\\nTHIS SONG?"
"""
import argparse
import colorsys
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zigzag_yaris import fc_doldur, kutu, malzeme, yumusak  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)
SEKIZLIK = 0.235
T0 = 0.1

FREK = {"A4": 440.0, "Bb4": 466.16, "B4": 493.88, "C5": 523.25, "D5": 587.33, "D#5": 622.25,
        "E5": 659.25, "G5": 783.99, "A5": 880.0}
SIRA = ["A4", "Bb4", "B4", "C5", "D5", "D#5", "E5", "G5", "A5"]
# (nota, sekizlik uzunluk)
MELODI = [("A4", 1), ("B4", 1), ("C5", 1), ("D5", 1), ("E5", 1), ("C5", 1), ("E5", 2),
          ("D#5", 1), ("B4", 1), ("D#5", 2), ("D5", 1), ("Bb4", 1), ("D5", 2),
          ("A4", 1), ("B4", 1), ("C5", 1), ("D5", 1), ("E5", 1), ("C5", 1), ("E5", 1), ("A5", 1),
          ("G5", 1), ("E5", 1), ("C5", 1), ("E5", 1), ("G5", 4)]

R = 1.55          # topun dolaştığı çember
TAHTA_EN = 0.12
TAHTA_KAL = 0.07
TAHTA_Z = 0.42    # tahta üst yüzü
TOP_R = 0.1


def notalar():
    out, t = [], T0
    for ad, u in MELODI:
        out.append((t, ad, u))
        t += u * SEKIZLIK
    return out, t


def aci(t):
    """Topun t anındaki açısı (saat yönünün tersi, kameraya en yakın noktadan başlar)."""
    return -math.pi / 2 + 2 * math.pi * (t - T0) / SURE


def tahta_boy(ad):
    i = SIRA.index(ad)
    return 0.95 - 0.055 * i


def renk(ad):
    i = SIRA.index(ad)
    return colorsys.hsv_to_rgb((0.0 + 0.8 * i / (len(SIRA) - 1)) % 1.0, 0.78, 1.0)


def top_konum(T):
    n, _ = notalar()
    Tt = T if T >= T0 else T + SURE
    a = aci(Tt)
    x, y = R * math.cos(a), R * math.sin(a)
    # tahtadan tahtaya küçük sıçrama
    for k in range(len(n)):
        t1 = n[k][0]
        t2 = n[k + 1][0] if k + 1 < len(n) else n[0][0] + SURE
        if t1 <= Tt < t2:
            u = (Tt - t1) / (t2 - t1)
            h = 0.05 + 0.045 * (t2 - t1) / SEKIZLIK
            if k == len(n) - 1:
                h = 0.12
            z = TAHTA_Z + TOP_R + 4 * h * u * (1 - u)
            return x, y, z, u, (t2 - t1)
    raise RuntimeError(T)


def sahne_kur(carpan, ornek_sayi):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek_sayi
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.02, 0.02, 0.05, 1)
    bg.inputs[1].default_value = 0.5
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]
    n, _ = notalar()

    kutu("Zemin", (0, 0, -0.02), (30, 30, 0.04), malzeme("Zemin", (0.02, 0.02, 0.035), rough=0.22, coat=0.7), pah=0)

    # çerçeve: iki ince ray halkası + ayaklar
    ray_m = malzeme("Ray", (0.75, 0.6, 0.35), rough=0.25, coat=0.6)
    for rr in (R - 0.24, R + 0.24):
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.025, major_segments=128,
                                         minor_segments=12, location=(0, 0, TAHTA_Z - TAHTA_KAL - 0.03))
        o = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        o.data.materials.append(ray_m)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        for rr in (R - 0.24, R + 0.24):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=TAHTA_Z - TAHTA_KAL - 0.03, vertices=12,
                                                location=(rr * math.cos(a), rr * math.sin(a),
                                                          (TAHTA_Z - TAHTA_KAL - 0.03) / 2))
            bpy.context.active_object.data.materials.append(ray_m)

    # merkez çekirdek: notanın renginde nabız
    cek_m = malzeme("Cekirdek", (1, 1, 1), rough=0.1, coat=1.0, alfa_emis=True, carpan=10.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, segments=48, ring_count=24, location=(0, 0, 0.55))
    cek = bpy.context.active_object
    cek.name = "Cekirdek"
    bpy.ops.object.shade_smooth()
    cek.data.materials.append(cek_m)
    kutu("Kaide", (0, 0, 0.12), (0.5, 0.5, 0.24), malzeme("Kaide", (0.06, 0.06, 0.09), rough=0.3, coat=0.8),
         pah=0.04)
    cek.keyframe_insert("color", frame=1)
    cek.keyframe_insert("scale", frame=1)
    cr, cg, cb, ca, cs = [], [], [], [], []
    for T in zamanlar:
        son = None
        for t, ad, _ in n:
            for kay in (0.0, -SURE):
                d = T - (t + kay)
                if d >= 0 and (son is None or d < son[0]):
                    son = (d, ad)
        d, ad = son
        r_ = renk(ad)
        p = math.exp(-d / 0.25)
        cr.append(r_[0])
        cg.append(r_[1])
        cb.append(r_[2])
        ca.append(0.25 + 0.9 * p)
        cs.append(1.0 + 0.12 * p)
    for j, v in enumerate((cr, cg, cb, ca)):
        fc_doldur(cek, "color", j, v)
    for j in range(3):
        fc_doldur(cek, "scale", j, cs)

    # tahtalar
    for k, (t, ad, u) in enumerate(n):
        a = aci(t)
        L = tahta_boy(ad)
        r_ = renk(ad)
        m = malzeme(f"Tahta_{k}", tuple(0.75 * c for c in r_), rough=0.28, coat=0.9, alfa_emis=True, carpan=6.0)
        o = kutu(f"Tahta_{k}", (R * math.cos(a), R * math.sin(a), TAHTA_Z - TAHTA_KAL / 2),
                 (L, TAHTA_EN, TAHTA_KAL), m, pah=0.015)
        o.rotation_euler = (0, 0, a)
        o.color = (*r_, 0)
        o.keyframe_insert("color", frame=1)
        o.keyframe_insert("location", frame=1)
        par, zz = [], []
        for T in zamanlar:
            p, es = 0.04, 0.0
            for kay in (0.0, SURE, -SURE):
                d = T - (t + kay)
                if d >= 0:
                    p += math.exp(-d / 0.3)
                    es += math.exp(-d / 0.09) * math.cos(d * 38)
            par.append(min(1.3, p))
            zz.append(TAHTA_Z - TAHTA_KAL / 2 - 0.035 * es)
        fc_doldur(o, "color", 3, par)
        fc_doldur(o, "location", 2, zz)

    # top
    tm = malzeme("Top", (1.0, 0.95, 0.85), rough=0.1, coat=1.0, emis=5.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=TOP_R, segments=48, ring_count=24)
    top = bpy.context.active_object
    top.name = "Top"
    bpy.ops.object.shade_smooth()
    top.data.materials.append(tm)
    tl = bpy.data.lights.new("TopIsik", "POINT")
    tl.energy = 30
    tl.shadow_soft_size = 0.06
    tl.color = (1.0, 0.9, 0.75)
    tlo = bpy.data.objects.new("TopIsik", tl)
    tlo.parent = top
    sc.collection.objects.link(tlo)
    top.keyframe_insert("location", frame=1)
    top.keyframe_insert("scale", frame=1)
    xs, ys, zs, ex, ez = [], [], [], [], []
    for T in zamanlar:
        x, y, z, u, _ = top_konum(T % SURE)
        xs.append(x)
        ys.append(y)
        zs.append(z)
        e = max(math.exp(-u / 0.05), math.exp(-(1 - u) / 0.04))
        ez.append(1 - 0.2 * e)
        ex.append(1 + 0.1 * e)
    fc_doldur(top, "location", 0, xs)
    fc_doldur(top, "location", 1, ys)
    fc_doldur(top, "location", 2, zs)
    for j, v in ((0, ex), (1, ex), (2, ez)):
        fc_doldur(top, "scale", j, v)

    cam_ = bpy.data.cameras.new("Kamera")
    cam_.lens = 30
    co = bpy.data.objects.new("Kamera", cam_)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.25, 0.1)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    co.keyframe_insert("location", frame=1)
    fc_doldur(co, "location", 0, [0.3 * math.sin(2 * math.pi * T / SURE) for T in zamanlar])
    fc_doldur(co, "location", 1, [-5.2] * len(zamanlar))
    fc_doldur(co, "location", 2, [4.1 + 0.08 * math.sin(4 * math.pi * T / SURE) for T in zamanlar])

    for ad_, en, boy, konum, rot in [
        ("Anahtar", 850, 4.0, (-3.0, -3.0, 5.0), (40, 0, -45)),
        ("Dolgu", 350, 4.0, (3.5, -2.5, 3.0), (60, 0, 50)),
        ("Arka", 400, 4.0, (0.0, 4.0, 4.0), (-45, 0, 180)),
    ]:
        isik = bpy.data.lights.new(ad_, "AREA")
        isik.energy = en
        isik.size = boy
        isik.color = (1.0, 0.92, 0.85) if ad_ != "Arka" else (0.7, 0.8, 1.0)
        io = bpy.data.objects.new(ad_, isik)
        io.location = konum
        io.rotation_euler = tuple(math.radians(v) for v in rot)
        sc.collection.objects.link(io)
    return sc


def olaylar():
    n, _ = notalar()
    return [{"kare": round(t * FPS) % KARE, "tur": "nota", "nota": FREK[ad], "uzunluk": 0.2 * u}
            for t, ad, u in n]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/ksilofon")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    n, t_son = notalar()
    son_t = n[-1][0]
    print(f"  {len(n)} nota, son nota {son_t:.2f} sn (%{100 * son_t / SURE:.0f}), tema biter {t_son:.2f}")
    assert 0.8 <= son_t / SURE <= 0.95 and t_son < SURE
    a0, a1 = top_konum(0.0), top_konum(SURE % SURE)
    assert all(abs(p_ - q) < 1e-9 for p_, q in zip(a0[:3], a1[:3]))
    x0 = top_konum(0.0)
    x8 = top_konum(SURE - 1e-9)
    assert math.dist(x0[:3], x8[:3]) < 0.01, "döngü"

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    if a.render_yok:
        return
    kareler = range(1, KARE + 1)
    if a.kareler:
        kareler = [int(k) for k in a.kareler.split(",")]
    for k in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
