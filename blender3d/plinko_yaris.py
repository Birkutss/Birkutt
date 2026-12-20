"""
3D Shorts #16: "Plinko Yarışı" (Hangisi kazanır #5) - dört şerit, her birinde aynı çivi tahtası.
Kapılar açılır, dört renkli top çivilere çarparak aşağı iner; bitiş çizgisini ilk geçen kazanır.
Fizik: plinko_sim.py (2B, deterministik). Tohum, liderliğin yarışta en az iki kez el değiştirdiği
ve bitişlerin birbirinden ayrık olduğu bir yarış için seçildi (Mavi önde başlar, Sarı
öne geçer, Yeşil araya girer, Mavi son anda kazanır).

Döngü: dördüncü top bittikten sonra toplar kovalarda küçülerek kaybolur, kapılar kapanır, yeni toplar
yukarıdan kapıların üstüne düşer; kare 1 ile kare 241 aynıdır.

Kullanım:
    python3 blender3d/plinko_yaris.py --cikti cikti/plinko --onizleme --kareler 1,20,90,160,196,226
    python3 blender3d/plinko_yaris.py --cikti cikti/plinko
    python3 blender3d/montaj.py cikti/plinko --video videolar/3d-16-plinko-yaris.mp4 --yazi "WHICH COLOR\\nWINS?"
"""
import argparse
import json
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plinko_sim as ps  # noqa: E402
from zigzag_yaris import fc_doldur, kutu, malzeme, malzeme_top, yumusak  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

G = 5.0
TOHUM = 142
T_KAPI = 0.35            # kapılar açılır
HEDEF_KAZANAN = 6.45     # kazananın bitiş anı (döngünün %81'i)
T_KAYBOL = (7.58, 7.8)
T_KAPI_KAPAN = (7.55, 7.75)
T_DUS = (7.8, 8.12)     # yeni toplar kapıya düşer (döngü sarmalı)
DUS_Z = 0.55             # kapının ne kadar üstünden düşer

ADIM = ps.SERIT_G + 0.08
TOPLAR = [
    ("Kirmizi", (1.0, 0.12, 0.15)),
    ("Sari", (1.0, 0.72, 0.05)),
    ("Mavi", (0.12, 0.42, 1.0)),
    ("Yesil", (0.15, 0.85, 0.3)),
]
RUTBE_RENK = [(1.0, 0.78, 0.2), (0.85, 0.88, 0.95), (0.9, 0.55, 0.3), (0.55, 0.58, 0.68)]
Z_BAS = ps.UST_Z + 0.45
KAPI_Z = Z_BAS - ps.TOP_R - 0.035


def serit_x(i):
    return (i - 1.5) * ADIM


def hesapla():
    rnd = random.Random(1000 + TOHUM)
    ham = []
    for k in range(4):
        x0 = rnd.uniform(-0.05, 0.05)
        vur = []
        yol, bit = ps.simule(x0, 0.0, G, 7919 * TOHUM + k, vuruslar=vur)
        ham.append((yol, bit, vur))
    kk = (HEDEF_KAZANAN - T_KAPI) / min(b for _, b, _ in ham)

    def sim_t(T):
        return (T - T_KAPI) / kk

    sonuc = []
    for k, (yol, bit, vur) in enumerate(ham):
        x0 = yol[0][1]
        kareler = []
        aci, onceki = 0.0, None
        for f in range(KARE + 1):
            T = f / FPS
            olc = 1.0
            if T < T_KAPI:
                if T < T_DUS[1] - SURE:
                    u = (T + SURE - T_DUS[0]) / (T_DUS[1] - T_DUS[0])
                    x, z = x0, Z_BAS + DUS_Z * (1 - u * u)
                else:
                    x, z = x0, Z_BAS
            elif T < T_DUS[0]:
                ts = sim_t(T)
                i = min(len(yol) - 1, int(ts / ps.DT))
                _, x, z = yol[i]
            else:
                u = (T - T_DUS[0]) / (T_DUS[1] - T_DUS[0])
                x, z = x0, Z_BAS + DUS_Z * (1 - u * u)
            if T_KAYBOL[0] <= T < T_DUS[0]:
                olc = 1 - yumusak((T - T_KAYBOL[0]) / (T_KAYBOL[1] - T_KAYBOL[0]))
                olc = max(olc, 0.001)
            elif T >= T_DUS[0]:
                olc = yumusak((T - T_DUS[0]) / 0.18)
            elif T < T_DUS[1] - SURE:
                olc = yumusak((T + SURE - T_DUS[0]) / 0.18)
            if onceki is not None and T_KAPI < T < T_KAYBOL[0]:
                aci += (x - onceki) / ps.TOP_R
            if T < T_KAPI or T >= T_KAYBOL[1]:
                aci_k = 0.0
            else:
                aci_k = aci
            onceki = x
            kareler.append((serit_x(k) + x, z, aci_k, olc))
        bitis = T_KAPI + bit * kk
        vur_s = [(T_KAPI + t * kk, ci, h) for t, ci, h in vur if T_KAPI + t * kk < T_KAYBOL[0]]
        sonuc.append({"kareler": kareler, "bitis": bitis, "vur": vur_s})
    return sonuc


def lider_serisi(veri):
    ser = []
    for f in range(int(T_KAPI * FPS) + 15, int(min(v["bitis"] for v in veri) * FPS)):
        zs = [v["kareler"][f][1] for v in veri]
        lid = min(range(4), key=lambda i: zs[i])
        if not ser or ser[-1][0] != lid:
            ser.append([lid, 1])
        else:
            ser[-1][1] += 1
    out = []
    for i, n in ser:
        if n >= 9 and (not out or out[-1] != i):
            out.append(i)
    return out


def metin(ad, govde, konum, boyut, mat):
    bpy.ops.object.text_add(location=konum, rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    o.name = ad
    o.data.body = govde
    o.data.align_x = "CENTER"
    o.data.align_y = "CENTER"
    o.data.size = boyut
    o.data.extrude = 0.02
    o.data.bevel_depth = 0.004
    o.data.materials.append(mat)
    return o


def sahne_kur(carpan, ornek_sayi, veri):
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
    bg.inputs[0].default_value = (0.02, 0.03, 0.08, 1)
    bg.inputs[1].default_value = 0.5
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]
    sira = sorted(range(4), key=lambda i: veri[i]["bitis"])
    genis = ADIM * 4 + 0.1

    # arka pano, zemin ve kaide
    kutu("Pano", (0, 0.2, 2.6), (genis + 0.3, 0.1, 6.4), malzeme("Pano", (0.03, 0.035, 0.08), rough=0.55, coat=0.2),
         pah=0)
    kaide_m = malzeme("Kaide", (0.07, 0.08, 0.13), rough=0.3, coat=0.8)
    kutu("Kaide", (0, 0.0, -0.17), (genis + 0.2, 0.5, 0.42), kaide_m, pah=0.03)
    kutu("Zemin", (0, 1.5, -0.4), (14, 6, 0.04), malzeme("Zemin", (0.02, 0.02, 0.04), rough=0.3, coat=0.5), pah=0)

    ayrac = malzeme("Ayrac", (0.78, 0.82, 0.92), rough=0.18, coat=0.7)
    for i in range(5):
        x = (i - 2) * ADIM
        kutu(f"Ayrac_{i}", (x, 0.0, (Z_BAS + 0.35) / 2 + 0.02), (0.05, 0.3, Z_BAS + 0.35), ayrac, pah=0.01)
    # bitiş çizgisi
    bitis_m = malzeme("Bitis", (1.0, 1.0, 1.0), rough=0.3, coat=0, emis=4.0)
    for i in range(4):
        for j in range(6):
            if j % 2 == 0:
                kutu(f"Bitis_{i}_{j}", (serit_x(i) - ps.SERIT_G / 2 + (j + 0.5) * ps.SERIT_G / 6, -0.13,
                                        ps.BITIS_Z), (ps.SERIT_G / 6, 0.02, 0.03), bitis_m, pah=0)

    for i, (ad, renk) in enumerate(TOPLAR):
        xc = serit_x(i)
        # şerit renk şeridi (tepede) ve kova tabanı
        kutu(f"Baslik_{ad}", (xc, -0.13, Z_BAS + 0.42), (ps.SERIT_G - 0.06, 0.03, 0.06),
             malzeme(f"Baslik_{ad}", renk, rough=0.3, coat=0, emis=3.0), pah=0)
        km = malzeme(f"Kova_{ad}", tuple(0.3 * c for c in renk), rough=0.2, coat=0.8, alfa_emis=True, carpan=7.0)
        kova = kutu(f"Kova_{ad}", (xc, 0.0, ps.KOVA_TABAN - 0.04), (ps.SERIT_G, 0.3, 0.08), km, pah=0.01)
        kova.color = (*renk, 0)
        kova.keyframe_insert("color", frame=1)
        rutbe = sira.index(i)
        par = []
        for T in zamanlar:
            b = veri[i]["bitis"]
            if b <= T < T_KAYBOL[1]:
                p = (1.0 if rutbe == 0 else 0.35) * (1 + 1.2 * math.exp(-(T - b) / 0.25))
                if T >= T_KAYBOL[0]:
                    p *= 1 - yumusak((T - T_KAYBOL[0]) / (T_KAYBOL[1] - T_KAYBOL[0]))
            else:
                p = 0.0
            par.append(p)
        fc_doldur(kova, "color", 3, par)

        # sıra rakamı (şeridin tepesinde, başlangıç boşalınca)
        rm = malzeme(f"Rutbe_{ad}", RUTBE_RENK[rutbe], rough=0.3, coat=0.5, emis=2.5 if rutbe == 0 else 1.2)
        rk = metin(f"Rutbe_{ad}", str(rutbe + 1), (xc, -0.2, Z_BAS - 0.02), 0.42, rm)
        rk.keyframe_insert("scale", frame=1)
        sl = []
        for T in zamanlar:
            b = veri[i]["bitis"]
            if b <= T < T_KAYBOL[1]:
                u = min(1.0, (T - b) / 0.22)
                s = 1.0 + 0.35 * math.sin(math.pi * u) if u < 1 else 1.0
                s *= yumusak(u * 1.6)
                if T >= T_KAYBOL[0]:
                    s *= 1 - yumusak((T - T_KAYBOL[0]) / (T_KAYBOL[1] - T_KAYBOL[0]))
            else:
                s = 0.0
            sl.append(max(s, 0.001))
        for j in range(3):
            fc_doldur(rk, "scale", j, sl)

        # çiviler: vurulunca topun renginde parlar
        cm = malzeme(f"Civi_{ad}", (0.85, 0.88, 0.95), rough=0.15, coat=0.6, alfa_emis=True, carpan=9.0)
        vur = veri[i]["vur"]
        for ci, (cx, cz) in enumerate(ps.CIVILER):
            bpy.ops.mesh.primitive_cylinder_add(radius=ps.CIVI_R, depth=0.26, vertices=20,
                                                location=(xc + cx, 0.0, cz), rotation=(math.radians(90), 0, 0))
            c = bpy.context.active_object
            c.name = f"Civi_{ad}_{ci}"
            bpy.ops.object.shade_smooth()
            c.data.materials.append(cm)
            vt = [(t, h) for t, cj, h in vur if cj == ci and h > 0.15]
            c.color = (*renk, 0)
            c.keyframe_insert("color", frame=1)
            par = []
            for T in zamanlar:
                p = 0.0
                for t, h in vt:
                    d = T - t
                    if d >= 0:
                        p += min(1.0, 0.35 + 0.4 * h) * math.exp(-d / 0.22)
                par.append(min(1.4, p))
            fc_doldur(c, "color", 3, par)

        # kapı: topun altındaki çubuk, panoya geri çekilir
        kapi = kutu(f"Kapi_{ad}", (xc, 0.0, KAPI_Z), (ps.SERIT_G - 0.04, 0.24, 0.04), ayrac, pah=0.01)
        kapi.keyframe_insert("location", frame=1)
        kx = []
        for T in zamanlar:
            if T < T_KAPI:
                u = 0.0
            elif T < T_KAPI_KAPAN[0]:
                u = yumusak((T - T_KAPI) / 0.12)
            else:
                u = 1 - yumusak((T - T_KAPI_KAPAN[0]) / (T_KAPI_KAPAN[1] - T_KAPI_KAPAN[0]))
            kx.append(0.45 * u)
        # kapı arka panonun içine çekilir
        fc_doldur(kapi, "location", 1, kx)

        # top
        bpy.ops.mesh.primitive_uv_sphere_add(radius=ps.TOP_R, segments=40, ring_count=20)
        top = bpy.context.active_object
        top.name = f"Top_{ad}"
        bpy.ops.object.shade_smooth()
        tm = malzeme_top(f"Top_{ad}", renk)
        tm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.0
        top.data.materials.append(tm)
        k = veri[i]["kareler"]
        top.keyframe_insert("location", frame=1)
        top.keyframe_insert("rotation_euler", frame=1)
        top.keyframe_insert("scale", frame=1)
        fc_doldur(top, "location", 0, [p[0] for p in k])
        fc_doldur(top, "location", 1, [-0.02] * len(k))
        fc_doldur(top, "location", 2, [p[1] for p in k])
        fc_doldur(top, "rotation_euler", 1, [p[2] for p in k])
        for j in range(3):
            fc_doldur(top, "scale", j, [p[3] for p in k])

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 84
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -15.8, 1.92)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.0, 1.92)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    for ad_, en, boy, konum, rot in [
        ("Anahtar", 2600, 7.0, (-4.0, -8.0, 7.5), (55, 0, -25)),
        ("Dolgu", 900, 7.0, (5.0, -7.0, 2.0), (75, 0, 30)),
    ]:
        isik = bpy.data.lights.new(ad_, "AREA")
        isik.energy = en
        isik.size = boy
        io = bpy.data.objects.new(ad_, isik)
        io.location = konum
        io.rotation_euler = tuple(math.radians(v) for v in rot)
        sc.collection.objects.link(io)
    return sc


PENTA = [1567.98, 1318.51, 1174.66, 987.77, 880.0, 783.99, 659.25, 587.33, 493.88, 440.0, 392.0, 329.63]


def olaylar(veri):
    o = [{"kare": round(T_KAPI * FPS), "tur": "firlat"}]
    for v in veri:
        son = -1.0
        for t, ci, h in v["vur"]:
            if h < 0.35 or t - son < 0.07:
                continue
            son = t
            satir = ps.CIVILER[ci][1]
            r = round((ps.UST_Z - satir) / ps.SATIR_ARA)
            o.append({"kare": round(t * FPS) % KARE, "tur": "tik", "nota": PENTA[min(r, len(PENTA) - 1)],
                      "guc": min(1.0, 0.3 + 0.35 * h)})
    sira = sorted(range(4), key=lambda i: veri[i]["bitis"])
    for r, i in enumerate(sira):
        k = round(veri[i]["bitis"] * FPS)
        if r == 0:
            o.append({"kare": k, "tur": "final"})
        else:
            o.append({"kare": k, "tur": "nota", "nota": [0, 783.99, 659.25, 523.25][r], "uzunluk": 0.3})
    o.append({"kare": round((T_DUS[1] - SURE) * FPS) % KARE, "tur": "zip", "nota": 523.25})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/plinko")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    veri = hesapla()
    for i in sorted(range(4), key=lambda i: veri[i]["bitis"]):
        print(f"  {TOPLAR[i][0]}: bitiş {veri[i]['bitis']:.3f} sn")
    lid = lider_serisi(veri)
    print("  lider sırası:", [TOPLAR[i][0] for i in lid])
    assert len(lid) >= 3, "liderlik en az iki kez değişmeli"
    bs = sorted(v["bitis"] for v in veri)
    assert 0.78 <= bs[0] / SURE <= 0.9 and bs[-1] < T_KAYBOL[0] - 0.05
    for v in veri:
        a0, a1 = v["kareler"][0], v["kareler"][KARE]
        assert max(abs(a0[j] - a1[j]) for j in range(4)) < 1e-6, "döngü"

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek, veri)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar(veri)}, f)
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
