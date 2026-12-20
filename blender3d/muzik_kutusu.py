"""
3D Shorts #12: "Müzik Kutusu" (Name the song #4) - açık bir müzik kutusu: pirinç silindir döner,
üstündeki altın pimler çelik tarağın dişlerini tek tek çeker; çekilen diş kendi renginde parlar,
titreşir ve tepesinden ışıklı bir nota kıvılcımı yükselir. Melodi: Brahms Ninnisi (Wiegenlied,
Op. 49 No. 4, 1868; kamu malı) ilk iki dizesi, son nota G-B-D akoru (üç pim birden).

Döngü: silindir döngü başına tam 1 tur döner, pimlerin açıları notaların zamanından hesaplanır;
kare 1 ile kare 226 aynıdır (assert). Krank kolu da senkron döner.

Kullanım:
    python3 blender3d/muzik_kutusu.py --cikti cikti/kutu --onizleme --kareler 1,40,120,200
    python3 blender3d/muzik_kutusu.py --cikti cikti/kutu
    python3 blender3d/montaj.py cikti/kutu --video videolar/3d-12-muzik-kutusu.mp4 --yazi "CAN YOU NAME\\nTHIS SONG?"
"""
import argparse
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
SURE = 7.5
KARE = int(FPS * SURE)
OMEGA = 2 * math.pi / SURE      # silindir: döngü başına 1 tur

VURUS = 0.62                    # sn / vuruş (~97 BPM: ninninin doğal temposu)
T0 = 0.1
# Brahms Ninnisi: "Lullaby and good night, with roses bedight" (vuruş cinsinden süreler)
MELODI = [("E5", .5), ("E5", .5), ("G5", 1.5), ("E5", .5), ("E5", 1), ("G5", 1.5),
          ("E5", .5), ("G5", .5), ("C6", 1), ("B5", 1.5), ("A5", .5), ("A5", 1), ("G5", 1)]
SON_AKOR = ["G5", "B5", "D6"]

# tarak: C5..C7 diyatonik 15 diş
ADLAR = ["C", "D", "E", "F", "G", "A", "B"]
DISLER = [f"{ADLAR[i % 7]}{5 + i // 7}" for i in range(15)]
YARIM = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

R = 0.52          # silindir yarıçapı
SIL_Z = 1.0       # silindir ekseni yüksekliği
ARALIK = 0.165    # diş aralığı
PIM_UZ = 0.11


def frek(ad):
    return 440.0 * 2 ** ((YARIM[ad[0]] + 12 * (int(ad[1:]) + 1) - 69) / 12)


def dis_x(ad):
    return (DISLER.index(ad) - 7) * ARALIK


def renk(ad):
    """Diş/nota rengi: perdeye göre gökkuşağı."""
    h = DISLER.index(ad) / len(DISLER)
    import colorsys
    return colorsys.hsv_to_rgb(0.95 - 0.85 * h, 0.75, 1.0)


def olay_listesi():
    """[(zaman, nota adı, son mu)]"""
    out = []
    t = T0
    for i, (ad, v) in enumerate(MELODI):
        son = i == len(MELODI) - 1
        if son:
            for a in SON_AKOR:
                out.append((t, a, True))
        else:
            out.append((t, ad, False))
        t += v * VURUS
    return out


def malzeme_metal(ad, renk_, rough=0.25):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk_, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = rough
    return m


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
    bg.inputs[0].default_value = (0.06, 0.035, 0.05, 1)
    bg.inputs[1].default_value = 0.6
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]
    olaylar_ = olay_listesi()

    # Kutu: koyu ceviz gövde, bordo kadife iç
    ceviz = malzeme("Ceviz", (0.13, 0.05, 0.025), rough=0.35, coat=0.9)
    kadife = malzeme("Kadife", (0.32, 0.02, 0.06), rough=0.9, coat=0.0)
    kutu("Taban", (0, 0.25, 0.12), (3.3, 2.2, 0.24), ceviz, pah=0.05)
    kutu("Ic", (0, 0.25, 0.25), (3.0, 1.9, 0.04), kadife, pah=0.0)
    for dx in (-1, 1):
        kutu(f"Yan_{dx}", (dx * 1.6, 0.25, 0.55), (0.1, 2.2, 0.85), ceviz, pah=0.03)
    kutu("Arka", (0, 1.3, 0.55), (3.3, 0.1, 0.85), ceviz, pah=0.03)
    kutu("On", (0, -0.8, 0.4), (3.3, 0.1, 0.55), ceviz, pah=0.03)
    # Açık kapak (arka üstte, geriye yatık), içi kadife
    kapak = kutu("Kapak", (0, 1.95, 1.75), (3.3, 0.08, 1.9), ceviz, pah=0.04)
    kapak.rotation_euler = (math.radians(-18), 0, 0)
    ayna = kutu("KapakIc", (0, 1.89, 1.77), (2.9, 0.01, 1.6), kadife, pah=0.0)
    ayna.rotation_euler = (math.radians(-18), 0, 0)

    # Silindir (X ekseni boyunca) + yataklar
    pirinc = malzeme_metal("Pirinc", (0.85, 0.6, 0.28), 0.5)
    bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=15 * ARALIK + 0.25, vertices=96, location=(0, 0, SIL_Z))
    sil = bpy.context.active_object
    sil.name = "Silindir"
    sil.rotation_euler = (0, math.radians(90), 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bpy.ops.object.shade_smooth()
    sil.data.materials.append(pirinc)
    for dx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=R + 0.06, depth=0.06, vertices=48,
                                            location=(dx * (15 * ARALIK + 0.3) / 2, 0, SIL_Z),
                                            rotation=(0, math.radians(90), 0))
        f = bpy.context.active_object
        f.data.materials.append(pirinc)
        f.parent = sil
        f.matrix_parent_inverse = sil.matrix_world.inverted()
        kutu(f"Yatak_{dx}", (dx * 1.48, 0, (SIL_Z + 0.25) / 2), (0.12, 0.25, SIL_Z - 0.1), pirinc, pah=0.02)

    # Pimler: yerel açı beta = pi/2 + OMEGA*t (dönüşle t anında tepeye gelir)
    altin = malzeme_metal("Altin", (1.0, 0.82, 0.4), 0.15)
    for i, (t, ad, _) in enumerate(olaylar_):
        beta = math.pi / 2 + OMEGA * t
        y, z = math.cos(beta) * (R + PIM_UZ / 2), math.sin(beta) * (R + PIM_UZ / 2)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.032, depth=PIM_UZ, vertices=16,
                                            location=(dis_x(ad), y, SIL_Z + z),
                                            rotation=(beta - math.pi / 2, 0, 0))
        pim = bpy.context.active_object
        pim.name = f"Pim_{i}"
        pim.data.materials.append(altin)
        pim.parent = sil
        pim.matrix_parent_inverse = sil.matrix_world.inverted()
    # dekor: kullanılmayan sabit pimler yerine ince halkalar
    sil.keyframe_insert("rotation_euler", frame=1)
    fc_doldur(sil, "rotation_euler", 0, [-OMEGA * T for T in zamanlar])

    # Krank (sağ dışta)
    krank = bpy.data.objects.new("Krank", None)
    krank.location = (1.72, 0, SIL_Z)
    sc.collection.objects.link(krank)
    kol = kutu("KrankKol", (1.72, 0, SIL_Z + 0.25), (0.05, 0.07, 0.5), pirinc, pah=0.015)
    kol.parent = krank
    kol.matrix_parent_inverse = krank.matrix_world.inverted()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=0.22, location=(1.84, 0, SIL_Z + 0.48),
                                        rotation=(0, math.radians(90), 0))
    tut = bpy.context.active_object
    tut.data.materials.append(ceviz)
    tut.parent = krank
    tut.matrix_parent_inverse = krank.matrix_world.inverted()
    krank.keyframe_insert("rotation_euler", frame=1)
    fc_doldur(krank, "rotation_euler", 0, [-OMEGA * T for T in zamanlar])

    # Tarak: arka plaka + 15 diş (kök arkada, uç silindirin tepesinde)
    celik = malzeme_metal("Celik", (0.82, 0.84, 0.88), 0.18)
    kutu("TarakPlaka", (0, 0.95, SIL_Z + R + 0.05), (15 * ARALIK + 0.2, 0.5, 0.12), celik, pah=0.02)
    uc_z = SIL_Z + R + 0.07
    for j, ad in enumerate(DISLER):
        uz = 0.95 - 0.012 * j          # tiz diş daha kısa
        kok_y = 0.72
        pivot = bpy.data.objects.new(f"DisPivot_{ad}", None)
        pivot.location = (dis_x(ad), kok_y, uc_z)
        sc.collection.objects.link(pivot)
        r_ = renk(ad)
        dm = malzeme(f"Dis_{ad}", tuple(0.75 + 0.1 * c for c in r_), rough=0.2, coat=0.6, alfa_emis=True,
                     carpan=9.0)
        dm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.85
        dis = kutu(f"Dis_{ad}", (dis_x(ad), kok_y - uz / 2, uc_z), (ARALIK * 0.72, uz, 0.035), dm, pah=0.008)
        dis.parent = pivot
        dis.matrix_parent_inverse = pivot.matrix_world.inverted()
        dis.color = (*r_, 0)
        dis.keyframe_insert("color", frame=1)
        pivot.keyframe_insert("rotation_euler", frame=1)
        vurus = [t for t, a, _ in olaylar_ if a == ad]
        aci, par = [], []
        for T in zamanlar:
            a_, p_ = 0.0, 0.0
            for tv in vurus:
                for kay in (0.0, SURE, -SURE):       # döngü sarması
                    d = T - (tv + kay)
                    if -0.07 <= d < 0:              # pim dişi kaldırıyor
                        a_ += math.radians(5) * yumusak((d + 0.07) / 0.07)
                    elif d >= 0:
                        a_ += math.radians(5) * math.cos(2 * math.pi * 7 * d) * math.exp(-d / 0.18)
                        p_ += math.exp(-d / 0.45)
            aci.append(a_)
            par.append(min(1.2, p_))
        fc_doldur(pivot, "rotation_euler", 0, [-v for v in aci])   # eksi: uç yukarı kalkar
        fc_doldur(dis, "color", 3, par)

    # Nota kıvılcımları: her vuruşta diş ucundan yükselen ışıklı küre
    for i, (t, ad, son) in enumerate(olaylar_):
        r_ = renk(ad)
        km = malzeme(f"Kivilcim_{i}", r_, rough=0.3, coat=0.0, emis=6.0)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.1 if not son else 0.14, subdivisions=3)
        kv = bpy.context.active_object
        kv.name = f"Kivilcim_{i}"
        bpy.ops.object.shade_smooth()
        kv.data.materials.append(km)
        kv.keyframe_insert("location", frame=1)
        kv.keyframe_insert("scale", frame=1)
        xs, ys, zs, ol = [], [], [], []
        omur = 1.6 if son else 1.2
        for T in zamanlar:
            d = (T - t) % SURE
            if d < omur:
                u = d / omur
                xs.append(dis_x(ad) + 0.12 * math.sin(6 * u + i))
                ys.append(0.05 - 0.2 * u)
                zs.append(uc_z + 0.08 + 1.5 * (1 - (1 - u) ** 2))
                ol.append(yumusak(min(1, d / 0.08)) * (1 - u) ** 0.7)
            else:
                xs.append(dis_x(ad))
                ys.append(0.05)
                zs.append(uc_z)
                ol.append(0.0)
        fc_doldur(kv, "location", 0, xs)
        fc_doldur(kv, "location", 1, ys)
        fc_doldur(kv, "location", 2, zs)
        for j in range(3):
            fc_doldur(kv, "scale", j, ol)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 40
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -4.4, 3.9)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.25, 1.3)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    # çok hafif kamera salınımı (döngüye oturur)
    co.keyframe_insert("location", frame=1)
    fc_doldur(co, "location", 0, [0.22 * math.sin(2 * math.pi * T / SURE) for T in zamanlar])
    fc_doldur(co, "location", 1, [-4.4] * len(zamanlar))
    fc_doldur(co, "location", 2, [3.9 + 0.08 * math.sin(4 * math.pi * T / SURE) for T in zamanlar])

    for ad_, en, boy, konum, rot in [
        ("Anahtar", 650, 3.5, (-2.5, -3.0, 4.5), (50, 0, -35)),
        ("Dolgu", 260, 4.0, (3.0, -2.5, 2.0), (70, 0, 45)),
        ("Arka", 500, 2.5, (0.0, 3.5, 3.5), (-60, 0, 180)),
    ]:
        isik = bpy.data.lights.new(ad_, "AREA")
        isik.energy = en
        isik.size = boy
        isik.color = (1.0, 0.88, 0.75) if ad_ != "Arka" else (0.75, 0.8, 1.0)
        io = bpy.data.objects.new(ad_, isik)
        io.location = konum
        io.rotation_euler = tuple(math.radians(v) for v in rot)
        sc.collection.objects.link(io)
    return sc


def olaylar():
    o = []
    for t, ad, son in olay_listesi():
        o.append({"kare": round(t * FPS) % KARE, "tur": "kutu", "nota": frek(ad), "uzunluk": 1.5 if son else 0.5})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/kutu")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    ol = olay_listesi()
    son_t = ol[-1][0]
    print(f"  son akor {son_t:.2f} sn (döngünün %{100 * son_t / SURE:.0f}), sonrası {SURE - son_t:.2f} sn")
    assert abs(OMEGA * SURE - 2 * math.pi) < 1e-9   # döngü: silindir tam tur
    assert 0.8 <= son_t / SURE <= 0.95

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
