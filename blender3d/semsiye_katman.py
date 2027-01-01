"""
3D Shorts #47: "Sonsuz Şemsiyeler" (F9: sonsuz katman) - her şemsiyenin ucundan kapalı bir şemsiye fırlar, dönerek
pat diye açılır ve eskisini örter. V biçimli dalga izleyiciye doğru yuvarlanır, kamera tarlanın üstünde ileri süzülür.

3d-45 mantardan farkı: nesne (8 dilimli, çizgili, katlanan kumaş), hareket (dönerek açılma), dalga (V, izleyiciye gelir),
kamera (dönmez, ileri gider).

Döngü: kamera SURE'de dizilimin tam bir periyodu (4 sıra) ilerler ve 3 katman yükselir. Sabit bir hücrede 2, dalganın
periyot başına verdiği 1 ile toplam 3 katman kayar: renkler ve rastgele eğimler aynen eşleşir, ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/semsiye_katman.py --cikti cikti/semsiye --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/semsiye --video videolar/3d-47-semsiye-katman.mp4 --imza-yok
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from klavye_tik import plastik  # noqa: E402

FPS, SURE = 30, 8.0
KARE = int(FPS * SURE)
KAT, DUR = 3, 2                        # renk sayısı; sabit bir hücrede döngü başına katman
HIZ = DUR / SURE
SIRA = math.sqrt(3) / 2
YOL = 4 * SIRA                         # kameranın döngü başına yolu
EGIM_Y, EGIM_X = 1 / YOL, 0.22         # dalganın gecikmesi (katman birimi / birim uzunluk)
FAZ = 0.30
RENK = [(1.0, 0.64, 0.01), (0.90, 0.03, 0.10), (0.0, 0.17, 0.72)]      # sarı, kırmızı, mavi; aralar beyaz
R, DZ = 0.80, 0.56
BUYUME = 0.62
KATMAN, ASAMA = 3, 40                  # aynı anda duran katman; açılma ağı sayısı
TILT, KAM_D, LENS = math.radians(44), 9.6, 56


def hucreler():
    out = []
    for j in range(-7, 22):
        for i in range(-9, 10):
            x, y = i + 0.5 * (j % 2), j * SIRA
            if abs(x) > 3.4 + 0.30 * max(0.0, y + 4):
                continue
            rng = np.random.default_rng(4700 + 100 * (i + 20) + j % 4)
            out.append(dict(i=i, j=j, x=x, y=y, sap=rng.uniform(-0.05, 0.05), yon=rng.uniform(0, 6.28, KAT),
                            egim=rng.uniform(0.04, 0.17, KAT), don=rng.uniform(0, 1.57, KAT)))
    return out


HUCRE = hucreler()


def gecikme(h):
    return -EGIM_Y * h["y"] + EGIM_X * abs(h["x"]) + h["sap"] - FAZ


def yumusak(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def durum(h, n, t):
    """Katman n: (uç z, boy ölçeği, açılma 0..1, dönme matrisi, sap dibi z)."""
    f = min(1.0, max(0.0, (t * HIZ - gecikme(h) - n) / BUYUME))
    eski = (n - 1) * DZ                                        # eski şemsiyenin ucu
    cik = 1 - (1 - min(1, f / 0.26)) ** 3                      # kapalı şemsiye fırlar
    q = min(1.0, max(0.0, (f - 0.30) / 0.34))
    ac = min(1.0, max(0.0, 1 + 2.7 * (q - 1) ** 3 + 1.7 * (q - 1) ** 2))
    z = eski + 1.02 * cik
    z += (n * DZ - z) * yumusak((f - 0.50) / 0.50)             # açılınca yerine oturur
    m = n % KAT
    don = Matrix.Rotation(h["yon"][m], 3, "Z") @ Matrix.Rotation(h["egim"][m] * yumusak(f / 0.7), 3, "Y") @ Matrix.Rotation(
        -h["yon"][m] + h["don"][m] + math.radians(300) * (1 - yumusak((f - 0.10) / 0.72)), 3, "Z")
    return z, 0.15 + 0.85 * cik if f > 0 else 0.0, ac, don, eski - 0.1


def kumas(ad, w, mats, top, dilim=8, n=10, m=18):
    """w: 0 kapalı (pileli, ince), 1 açık (tarak kenarlı kubbe). Uç (0,0,0)'da, aşağı doğru uzar."""
    s = np.linspace(0, 1, m + 1)
    acik, kapali = np.radians(86 - 50 * s ** 1.3), np.radians(7 + 6 * s)
    fi = kapali + (acik - kapali) * w
    r, z = np.zeros(m + 1), np.zeros(m + 1)
    for i in range(1, m + 1):
        o = (fi[i] + fi[i - 1]) / 2
        r[i], z[i] = r[i - 1] + math.sin(o) / m * 1.17, z[i - 1] - math.cos(o) / m * (1.17 - 0.25 * (1 - w))
    v, f, mi = [(0, 0, 0)], [], []
    N = dilim * n
    for i in range(1, m + 1):
        for k in range(N):
            u = (k % n) / n
            ara = math.sin(math.pi * u) ** 0.8                 # telden uzaklık: 0 tel, 1 dilim ortası
            rr = r[i] * (1 - ara * ((0.10 * s[i] ** 1.5) * w + 0.45 * (1 - w)))
            zz = z[i] + ara * (0.085 * s[i] ** 3 * w) - 0.035 * ara * w * math.sin(math.pi * s[i])
            t = 2 * math.pi * k / N + 0.5 * (1 - w) * (1 - w) * s[i]
            v.append((rr * math.cos(t), rr * math.sin(t), zz))
    for k in range(N):
        f.append((0, 1 + k, 1 + (k + 1) % N))
        mi.append((k // n) % 2)
        for i in range(m - 1):
            a, b = 1 + i * N + k, 1 + i * N + (k + 1) % N
            f.append((a, a + N, b + N, b))
            mi.append((k // n) % 2)

    def kure(c, q, mat, a=12, b=7):
        b0 = len(v)
        for i in range(b + 1):
            for k in range(a):
                e, t = math.pi * i / b, 2 * math.pi * k / a
                v.append((c[0] + q * math.sin(e) * math.cos(t), c[1] + q * math.sin(e) * math.sin(t), c[2] + q * math.cos(e)))
        for i in range(b):
            for k in range(a):
                f.append((b0 + i * a + k, b0 + i * a + a + k, b0 + i * a + a + (k + 1) % a, b0 + i * a + (k + 1) % a))
                mi.append(mat)
    kure((0, 0, 0.035), 0.062, 2, 20, 10)
    for d in range(dilim):
        kure(v[1 + (m - 1) * N + d * n], 0.026, 2)
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    for x in (*mats, top):
        me.materials.append(x)
    me.polygons.foreach_set("material_index", mi)
    me.shade_smooth()
    return me


def sap_mesh(mat, n=20):
    v = [(0.030 * math.cos(2 * math.pi * k / n), 0.030 * math.sin(2 * math.pi * k / n), z) for z in (0, 1) for k in range(n)]
    me = bpy.data.meshes.new("sap")
    me.from_pydata(v, [], [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)])
    me.materials.append(mat)
    me.shade_smooth()
    return me


def sahne_kur(carpan, ornek):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 1
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = int(1080 * carpan), int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Very High Contrast"
    sc.view_settings.exposure = -0.55
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.95, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.world = w
    g = bpy.data.lights.new("Gunes", "SUN")
    g.energy, g.angle, g.color = 4.3, math.radians(5), (1.0, 0.95, 0.87)
    go = bpy.data.objects.new("Gunes", g)
    go.rotation_euler = Euler((math.radians(48), math.radians(-12), math.radians(-62)))
    sc.collection.objects.link(go)
    beyaz, altin = plastik("beyaz", (0.90, 0.88, 0.84), 0.42), plastik("uc", (0.95, 0.60, 0.16), 0.25)
    ag = []
    for c, rgb in enumerate(RENK):
        mat = plastik(f"renk{c}", rgb, 0.36)
        ag.append([kumas(f"k{c}_{q}", q / (ASAMA - 1), (mat, beyaz), altin) for q in range(ASAMA)])
    sap = sap_mesh(altin)
    nesne = []
    for i, _ in enumerate(HUCRE):
        cift = []
        for k in range(KATMAN):
            a, b = bpy.data.objects.new(f"s{i}_{k}", ag[0][0]), bpy.data.objects.new(f"p{i}_{k}", sap)
            sc.collection.objects.link(a)
            sc.collection.objects.link(b)
            cift.append((a, b))
        nesne.append(cift)
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = LENS, "VERTICAL", 36
    ko = bpy.data.objects.new("Kamera", kam)
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ag, ko


def kamera(t):
    rot = Matrix.Rotation(TILT, 4, "X")
    return Matrix.Translation(rot @ Vector((0, 0, KAM_D)) + Vector((0, 0.35 + YOL * t / SURE, 0.25 + KAT * DZ * t / SURE))) @ rot


def yerlestir(nesne, ag, ko, t):
    for h, cift in zip(HUCRE, nesne):
        ust = math.floor(t * HIZ - gecikme(h) + 1e-9)
        for k, (a, b) in enumerate(cift):
            n = ust - k
            z, boy, ac, don, dip = durum(h, n, t)
            boy = max(boy, 1e-4)
            a.data = ag[n % KAT][round(ac * (ASAMA - 1))]
            a.matrix_world = Matrix.Translation((h["x"], h["y"], z)) @ don.to_4x4() @ Matrix.Diagonal((R * boy, R * boy, R * boy, 1))
            b.matrix_world = Matrix.Translation((h["x"], h["y"], dip)) @ Matrix.Diagonal((boy, boy, max(1e-4, z - dip - 0.03), 1))
    ko.matrix_world = kamera(t)


def denetle():
    """t = SURE'de 4 sıra ötedeki hücrenin n + 3. katmanı, t = 0'daki hücrenin n. katmanıyla aynı mı (kameraya göre)."""
    yer, say = {(h["i"], h["j"]): h for h in HUCRE}, 0
    for h in HUCRE:
        g = yer.get((h["i"], h["j"] + 4))
        if not g:
            continue
        say += 1
        assert abs(g["x"] - h["x"]) < 1e-9 and abs(g["y"] - h["y"] - YOL) < 1e-9
        for n in range(-5, 8):
            u, v = durum(h, n, 0.0), durum(g, n + KAT, SURE)
            assert abs(v[0] - u[0] - KAT * DZ) < 1e-6 and abs(v[4] - u[4] - KAT * DZ) < 1e-6
            assert abs(u[1] - v[1]) < 1e-6 and abs(u[2] - v[2]) < 1e-6
            assert max(abs(x) for s in (u[3] - v[3]) for x in s) < 1e-5
    assert say > 200
    fark = kamera(SURE) - kamera(0)
    assert abs(fark[1][3] - YOL) < 1e-5 and abs(fark[2][3] - KAT * DZ) < 1e-5


def olaylar():
    """Kameranın önündeki sıralar açıldıkça pat: V'nin ortası önce, kollar sonra; sıra sıra inen pentatonik dizi."""
    nota = [1046.5, 880.0, 783.99, 659.25, 587.33, 523.25, 440.0, 392.0]
    grup = {}
    for h in HUCRE:
        if abs(h["x"]) > 1.6:
            continue
        for n in range(-3, 9):
            t = (n + 0.47 * BUYUME + gecikme(h)) / HIZ         # açılmanın ortası
            if 0 <= t < SURE:
                yk = h["y"] - YOL * t / SURE
                if -2.2 < yk < 2.6:
                    grup[round(t * FPS, 2)] = (h, yk)
    out, son = [], -9
    for k in sorted(grup):
        if k - son < 2.0:
            continue
        son = k
        h, yk = grup[k]
        i = min(7, max(0, int((2.6 - yk) / 4.8 * 8)))
        out.append({"kare": k % KARE, "tur": "damla", "nota": nota[i], "guc": 1.35 - 0.25 * abs(h["x"])})
    for c in range(KAT):
        out.append({"kare": c * KARE / KAT, "tur": "nota", "nota": [523.25, 659.25, 587.33][c], "uzunluk": 0.6})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/semsiye")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    denetle()
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    sc, nesne, ag, ko = sahne_kur(0.35 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    for k in [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        yerlestir(nesne, ag, ko, (k - 1) / FPS)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
