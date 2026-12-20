"""
3D Shorts #14: "Bardak Merdiveni" (Name the song #5) - altı cam bardak merdiven gibi dizilmiş
(soldan sağa, aşağıdan yukarıya C5..A5; çok su = pes ses). Işıklı bir top bardakların ön kenarına
sekerek melodiyi çalar: vurduğu bardağın suyu parlar, su yüzeyinde halka yayılır.
Melodi: "Twinkle Twinkle Little Star" (Fransız halk ezgisi "Ah! vous dirai-je, maman", 1761;
kamu malı) ilk dize. Melodi merdivende çıkıp iner; son nota C ilk bardakta biter ve ilk nota da
C olduğundan sıfırlama görünmez (top aynı bardakta zıplayıp yeni tura başlar).

Kullanım:
    python3 blender3d/bardak_melodi.py --cikti cikti/bardak --onizleme --kareler 1,40,120,215
    python3 blender3d/bardak_melodi.py --cikti cikti/bardak
    python3 blender3d/montaj.py cikti/bardak --video videolar/3d-14-bardak-melodi.mp4 --yazi "CAN YOU NAME\\nTHIS SONG?"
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
VURUS = 0.5
T0 = 0.15
MELODI = [("C", 1), ("C", 1), ("G", 1), ("G", 1), ("A", 1), ("A", 1), ("G", 2),
          ("F", 1), ("F", 1), ("E", 1), ("E", 1), ("D", 1), ("D", 1), ("C", 2)]
NOTALAR = ["C", "D", "E", "F", "G", "A"]
FREK = {"C": 523.25, "D": 587.33, "E": 659.25, "F": 698.46, "G": 783.99, "A": 880.0}

ADIM_X = 0.5
ADIM_Z = 0.5
BR = 0.2          # bardak yarıçapı
BH = 0.62         # bardak yüksekliği
TOP_R = 0.075


def bardak_konum(ad):
    i = NOTALAR.index(ad)
    return (i - 2.5) * ADIM_X, i * ADIM_Z      # x, taban z


def renk(ad):
    h = NOTALAR.index(ad) / len(NOTALAR)
    return colorsys.hsv_to_rgb(0.98 - 0.8 * h, 0.8, 1.0)


def vuruslar():
    out, t = [], T0
    for ad, v in MELODI:
        out.append((t, ad, v))
        t += v * VURUS
    assert abs(t - T0 - SURE) < 1e-9
    return out


def vurus_noktasi(ad):
    x, z = bardak_konum(ad)
    return x, -BR + 0.03, z + BH + TOP_R


def top_yolu(T):
    """Top konumu: vuruşlar arası parabolik sıçrama (döngü sarmalı)."""
    v = vuruslar()
    n = len(v)
    for k in range(n):
        t1, a1, d1 = v[k]
        t2 = v[(k + 1) % n][0] + (SURE if k == n - 1 else 0)
        Tt = T if T >= T0 else T + SURE
        if t1 <= Tt < t2:
            u = (Tt - t1) / (t2 - t1)
            a2 = v[(k + 1) % n][1]
            x1, y1, z1 = vurus_noktasi(a1)
            x2, y2, z2 = vurus_noktasi(a2)
            h = 0.18 + 0.22 * (d1 - 1) + 0.08 * abs(NOTALAR.index(a2) - NOTALAR.index(a1))
            tepe = max(z1, z2) + h
            # z: iki uçtan geçen, tepesi 'tepe' olan parabol
            za = z1 + (z2 - z1) * u + 4 * (tepe - (z1 + z2) / 2) * u * (1 - u)
            # basma: vuruş anında hafif ezilme için hız bilgisi
            return x1 + (x2 - x1) * u, y1 + (y2 - y1) * u, za, u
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
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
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
    bg.inputs[0].default_value = (0.02, 0.025, 0.06, 1)
    bg.inputs[1].default_value = 0.7
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]
    vv = vuruslar()

    # zemin (parlak koyu) ve arka duvar
    zemin_m = malzeme("Zemin", (0.03, 0.03, 0.05), rough=0.25, coat=0.6)
    kutu("Zemin", (0, 0.5, -0.05), (12, 8, 0.1), zemin_m, pah=0)
    duvar_m = malzeme("Duvar", (0.04, 0.045, 0.09), rough=0.8, coat=0)
    kutu("Duvar", (0, 2.2, 2.5), (12, 0.1, 8), duvar_m, pah=0)

    # cam malzeme
    cam = bpy.data.materials.new("Cam")
    cam.use_nodes = True
    b = cam.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["IOR"].default_value = 1.12

    kaide_m = malzeme("Kaide", (0.08, 0.075, 0.1), rough=0.35, coat=0.8)
    for ad in NOTALAR:
        x, z = bardak_konum(ad)
        r_ = renk(ad)
        # kaide (basamak)
        if z > 0:
            kutu(f"Kaide_{ad}", (x, 0, z / 2), (ADIM_X * 0.92, 0.62, z), kaide_m, pah=0.02)
        serit = malzeme(f"Serit_{ad}", r_, rough=0.4, coat=0, emis=3.0)
        kutu(f"Serit_{ad}", (x, -0.315, max(z, 0.02) - 0.015), (ADIM_X * 0.92, 0.012, 0.025), serit, pah=0)

        # bardak: açık üstlü silindir + kalınlık
        bpy.ops.mesh.primitive_cylinder_add(radius=BR, depth=BH, vertices=64, end_fill_type="NGON",
                                            location=(x, 0, z + BH / 2))
        g = bpy.context.active_object
        g.name = f"Bardak_{ad}"
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="DESELECT")
        bpy.ops.object.mode_set(mode="OBJECT")
        for p in g.data.polygons:
            if p.normal.z > 0.9:
                p.select = True
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.delete(type="FACE")
        bpy.ops.object.mode_set(mode="OBJECT")
        s = g.modifiers.new("Kalinlik", "SOLIDIFY")
        s.thickness = 0.01
        s.offset = -1
        g.modifiers.new("Yumusak", "BEVEL").width = 0.006
        bpy.ops.object.shade_smooth()
        g.data.materials.append(cam)

        # su: çok su = pes (C en dolu)
        i = NOTALAR.index(ad)
        su_h = 0.5 - 0.06 * i
        sm = malzeme(f"Su_{ad}", tuple(0.55 * c for c in r_), rough=0.05, coat=0.0, alfa_emis=True, carpan=7.0)
        bsdf = sm.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Transmission Weight"].default_value = 0.35
        bsdf.inputs["IOR"].default_value = 1.05
        bpy.ops.mesh.primitive_cylinder_add(radius=BR - 0.022, depth=su_h, vertices=64,
                                            location=(x, 0, z + 0.022 + su_h / 2))
        su = bpy.context.active_object
        su.name = f"Su_{ad}"
        bpy.ops.object.shade_smooth()
        su.data.materials.append(sm)

        # parlama: vuruştan sonra sönen ışık
        su.color = (*r_, 0)
        su.keyframe_insert("color", frame=1)
        hit = [t for t, a, _ in vv if a == ad]
        par = []
        son_vurus = []
        for T in zamanlar:
            p_, en_yakin = 0.0, None
            for tv in hit:
                for kay in (0.0, SURE, -SURE):
                    d = T - (tv + kay)
                    if d >= 0:
                        p_ += math.exp(-d / 0.32)
                        if en_yakin is None or d < en_yakin:
                            en_yakin = d
            par.append(min(1.3, 0.05 + p_))
            son_vurus.append(en_yakin)
        fc_doldur(su, "color", 3, par)

        # su yüzeyinde yayılan halka
        hm = malzeme(f"Halka_{ad}", r_, rough=0.3, coat=0, emis=8.0)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.03, major_segments=48,
                                         minor_segments=8, location=(x, 0, z + 0.022 + su_h + 0.004))
        hl = bpy.context.active_object
        hl.name = f"Halka_{ad}"
        hl.data.materials.append(hm)
        hl.keyframe_insert("scale", frame=1)
        sx, sz = [], []
        for d in son_vurus:
            if d is not None and d < 0.6:
                u = d / 0.6
                rr = 0.03 + (BR - 0.04) * (1 - (1 - u) ** 2)
                kal = (1 - u) ** 1.5
                sx.append(rr)
                sz.append(max(0.001, kal))
            else:
                sx.append(0.001)
                sz.append(0.001)
        fc_doldur(hl, "scale", 0, sx)
        fc_doldur(hl, "scale", 1, sx)
        fc_doldur(hl, "scale", 2, sz)

    # top
    tm = malzeme("Top", (1.0, 0.92, 0.7), rough=0.15, coat=1.0, emis=4.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=TOP_R, segments=48, ring_count=24)
    top = bpy.context.active_object
    top.name = "Top"
    bpy.ops.object.shade_smooth()
    top.data.materials.append(tm)
    tl = bpy.data.lights.new("TopIsik", "POINT")
    tl.energy = 25
    tl.shadow_soft_size = 0.05
    tl.color = (1.0, 0.85, 0.6)
    tlo = bpy.data.objects.new("TopIsik", tl)
    tlo.parent = top
    sc.collection.objects.link(tlo)
    top.keyframe_insert("location", frame=1)
    top.keyframe_insert("scale", frame=1)
    xs, ys, zs, ez, ex = [], [], [], [], []
    for T in zamanlar:
        x, y, z, u = top_yolu(T % SURE)
        xs.append(x)
        ys.append(y)
        zs.append(z)
        # vuruş anında hafif ezilme
        e = max(math.exp(-u / 0.06), math.exp(-(1 - u) / 0.04))
        ez.append(1 - 0.22 * e)
        ex.append(1 + 0.12 * e)
    fc_doldur(top, "location", 0, xs)
    fc_doldur(top, "location", 1, ys)
    fc_doldur(top, "location", 2, zs)
    fc_doldur(top, "scale", 0, ex)
    fc_doldur(top, "scale", 1, ex)
    fc_doldur(top, "scale", 2, ez)

    cam_ = bpy.data.cameras.new("Kamera")
    cam_.lens = 46
    co = bpy.data.objects.new("Kamera", cam_)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.0, 1.85)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    co.keyframe_insert("location", frame=1)
    fc_doldur(co, "location", 0, [0.25 * math.sin(2 * math.pi * T / SURE) for T in zamanlar])
    fc_doldur(co, "location", 1, [-7.6] * len(zamanlar))
    fc_doldur(co, "location", 2, [2.9 + 0.06 * math.sin(4 * math.pi * T / SURE) for T in zamanlar])

    for ad_, en, boy, konum, rot in [
        ("Anahtar", 700, 4.0, (-3.0, -3.5, 5.0), (50, 0, -40)),
        ("Dolgu", 250, 4.0, (3.5, -3.0, 2.5), (70, 0, 50)),
        ("Arka", 600, 3.0, (0.0, 1.6, 4.5), (-35, 0, 180)),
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
    return [{"kare": round(t * FPS) % KARE, "tur": "cam", "nota": FREK[ad], "uzunluk": 0.5 * v}
            for t, ad, v in vuruslar()]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/bardak")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    v = vuruslar()
    son_t = v[-1][0]
    print(f"  son nota {son_t:.2f} sn (döngünün %{100 * son_t / SURE:.0f}), sonrası {SURE - son_t:.2f} sn")
    assert 0.8 <= son_t / SURE <= 0.95
    # döngü: kare 1 ve kare KARE+1 aynı konum
    a0, a1 = top_yolu(0.0), top_yolu(SURE % SURE)
    assert all(abs(p_ - q) < 1e-9 for p_, q in zip(a0[:3], a1[:3]))
    assert MELODI[0][0] == MELODI[-1][0]   # görünmez sıfırlama: aynı bardakta biter/başlar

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
