"""
3D Shorts #45: "Sonsuz Mantarlar" (F9: sonsuz katman) - her mantarın tepesinden yeni bir mantar fırlar, sapı uzar,
şapkası şemsiye gibi pat diye açılıp eskisini örter. Dalga ortadan halka halka yayılır, kamera tepenin çevresinde döner.

3d-41 çiçekten farkı: nesne (saplı, benekli mantar), büyüme (fırla, açıl, otur), dalga (çapraz değil halka), kamera (dönen).

Döngü: 3 renk, renk başına SURE/3. t = SURE'de katmanlar tam 3 kayar, sahne 3*DZ yükselir, kamera ve güneş 60 derece döner.
Altıgen dizilim, gecikmeler ve eğimler 60 derecelik dönmede aynen kendine gelir: ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/mantar_katman.py --cikti cikti/mantar --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/mantar --video videolar/3d-45-mantar-katman.mp4 --imza-yok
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

FPS, SURE = 30, 10.0
KARE = int(FPS * SURE)
KAT = 3
HIZ = KAT / SURE
RENK = [(0.86, 0.022, 0.018), (0.0, 0.36, 0.46), (0.30, 0.085, 0.62)]      # kırmızı, turkuaz, mor
R, RZ, DZ = 0.75, 0.42, 0.66      # açık şapkanın yarıçapı ve yüksekliği, katman farkı (hücre aralığı 1)
FAZ = 0.42                        # ilk karede ortadaki halka açılıyor olsun
HALKA = 0.30                      # merkezden uzaklık başına gecikme (katman birimi)
BUYUME = 1.0
KATMAN = 4                        # aynı anda duran katman
TILT, YAW, KAM_D, LENS = math.radians(46), math.radians(-12), 9.4, 56
DON = math.radians(60)


def _yoringe(q, r):
    """Hücrenin 60 derecelik dönmelerdeki 6 karşılığı."""
    out = []
    for _ in range(6):
        out.append((q, r))
        q, r = -r, q + r
    return out


def hucreler(yar=12.0):
    out = []
    for q in range(-14, 15):
        for r in range(-14, 15):
            x, y = q + 0.5 * r, r * math.sqrt(3) / 2
            if math.hypot(x, y) > yar:
                continue
            ana = min(_yoringe(q, r))
            rng = np.random.default_rng(45 + 1000 * (ana[0] + 50) + ana[1] + 50)
            out.append(dict(q=q, r=r, x=x, y=y, d=math.hypot(x, y), aci=math.atan2(y, x), ana=ana,
                            sap=rng.uniform(-0.06, 0.06) if (q, r) != (0, 0) else 0.0, yon=rng.uniform(0, 6.28, KAT),
                            egim=rng.uniform(0.05, 0.20, KAT), boy=rng.uniform(0.95, 1.06, KAT)))
    return out


HUCRE = hucreler()


def gecikme(h):
    return HALKA * min(h["d"], 4.6) + 0.10 * max(0.0, h["d"] - 4.6) + h["sap"] - FAZ      # uzakta yatıklaşır: ufuk görünmez


def yumusak(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def durum(h, n, t):
    """Katman n mantarı: (tepe altı z, en, yükseklik, dönme matrisi, sap altı z). Sahneyle birlikte alçalan eksende."""
    f = min(1.0, max(0.0, (t * HIZ - gecikme(h) - n) / BUYUME))
    alt = -t * HIZ * DZ
    tepe = (n - 1) * DZ + RZ                                   # eski şapkanın tepesi
    tomur = 1 - (1 - min(1, f / 0.20)) ** 3                    # tomurcuk fırlar
    q = min(1.0, max(0.0, (f - 0.24) / 0.46))                  # şapka açılır, biraz taşıp oturur
    ac = 1 + 2.9 * (q - 1) ** 3 + 1.9 * (q - 1) ** 2
    en = (0.25 * tomur + (R - 0.25) * ac) if f > 0 else 0.0
    yuk = (0.36 * tomur + (RZ - 0.36) * yumusak(q)) if f > 0 else 0.0
    ust = tepe - 0.16 + 0.42 * tomur + 0.38 * yumusak((f - 0.06) / 0.32)   # sap uzar
    z = ust + (n * DZ - ust) * yumusak((f - 0.42) / 0.58)      # açılınca yerine çöker
    m = n % KAT
    boy = h["boy"][m] if h["d"] > 0 else 1.0
    if h["d"] == 0:                                            # ortadaki: 3 katmanda 60 derece
        don = Matrix.Rotation(DON / KAT * n, 3, "Z")
    else:
        don = Matrix.Rotation(h["aci"], 3, "Z") @ Matrix.Rotation(h["egim"][m] * yumusak(f / 0.6), 3, "Y") @ Matrix.Rotation(h["yon"][m], 3, "Z")
    return z + alt, en * boy, yuk * boy, don, tepe - 0.12 + alt


def sapka_mesh(ad, mat, beyaz, krem, n=72):
    """Birim şapka: kubbe, içe kıvrık kenar, altı krem; üstünde kabarık beyaz benekler."""
    prof = [(math.sin(a), math.cos(a) ** 1.0) for a in np.linspace(0.05, math.pi / 2, 20)]
    prof += [(0.985, -0.07), (0.93, -0.11), (0.84, -0.09)]
    alt = [(0.6, 0.0), (0.2, 0.06)]
    v, f, mi = [(0, 0, 1.0)], [], []
    hepsi = prof + alt
    for r, z in hepsi:
        v += [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    f += [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    mi += [0] * n
    for h in range(len(hepsi) - 1):
        a = 1 + h * n
        f += [(a + k, a + n + k, a + n + (k + 1) % n, a + (k + 1) % n) for k in range(n)]
        mi += [0 if h < len(prof) - 1 else 2] * n
    rng = np.random.default_rng(7)
    benek = [(np.array([0.10, 0.05, 1.0]), 0.19)]
    for _ in range(4000):
        a, b, s = rng.uniform(0.35, 1.36), rng.uniform(0, 6.283), rng.uniform(0.075, 0.175)
        c = np.array([math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)])
        if all(np.linalg.norm(c - d / np.linalg.norm(d)) > s + e + 0.13 for d, e in benek):
            benek.append((c, s))
    for c, s in benek:
        c = c / np.linalg.norm(c)
        u = np.cross(c, (0.3, 0.9, 0.2))
        u /= np.linalg.norm(u)
        w = np.cross(c, u)
        b = len(v)
        hal, m = 6, 20
        for i in range(hal):
            g = math.pi / 2 * i / (hal - 1)
            for k in range(m):
                t = 2 * math.pi * k / m
                p = c + s * math.cos(g) * (math.cos(t) * u + math.sin(t) * w)
                v.append(tuple(p / np.linalg.norm(p) * (0.995 + 0.045 * math.sin(g) ** 0.7)))
        for i in range(hal - 1):
            f += [(b + i * m + k, b + i * m + (k + 1) % m, b + (i + 1) * m + (k + 1) % m, b + (i + 1) * m + k) for k in range(m)]
            mi += [1] * m
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    for x in (mat, beyaz, krem):
        me.materials.append(x)
    me.polygons.foreach_set("material_index", mi)
    me.shade_smooth()
    return me


def sap_mesh(mat, n=32):
    prof = [(0.150, 0.0), (0.135, 0.15), (0.115, 0.6), (0.12, 1.0)]
    v = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for r, z in prof for k in range(n)]
    f = [(h * n + k, h * n + (k + 1) % n, h * n + n + (k + 1) % n, h * n + n + k) for h in range(3) for k in range(n)]
    me = bpy.data.meshes.new("sap")
    me.from_pydata(v, [], f)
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
    sc.view_settings.exposure = -0.42
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.95, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    sc.world = w
    g = bpy.data.lights.new("Gunes", "SUN")
    g.energy, g.angle, g.color = 4.4, math.radians(6), (1.0, 0.95, 0.87)
    go = bpy.data.objects.new("Gunes", g)
    sc.collection.objects.link(go)
    beyaz, krem = plastik("beyaz", (0.92, 0.89, 0.82), 0.45), plastik("krem", (0.88, 0.74, 0.55), 0.55)
    ag = [sapka_mesh(f"sapka{c}", plastik(f"renk{c}", rgb, 0.30), beyaz, krem) for c, rgb in enumerate(RENK)]
    sap = sap_mesh(krem)
    nesne = []
    for i, _ in enumerate(HUCRE):
        cift = []
        for k in range(KATMAN):
            a, b = bpy.data.objects.new(f"s{i}_{k}", ag[0]), bpy.data.objects.new(f"p{i}_{k}", sap)
            sc.collection.objects.link(a)
            sc.collection.objects.link(b)
            cift.append((a, b))
        nesne.append(cift)
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = LENS, "VERTICAL", 36
    ko = bpy.data.objects.new("Kamera", kam)
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ag, ko, go


def kamera(t):
    don = Matrix.Rotation(DON * t / SURE, 4, "Z")
    rot = don @ Matrix.Rotation(YAW, 4, "Z") @ Matrix.Rotation(TILT, 4, "X")
    gun = don @ Euler((math.radians(50), math.radians(-14), math.radians(-70))).to_matrix().to_4x4()
    return Matrix.Translation(rot @ Vector((0, 0, KAM_D)) + don @ Vector((0, 0.25, 0.15))) @ rot, gun


def yerlestir(nesne, ag, ko, go, t):
    for h, cift in zip(HUCRE, nesne):
        ust = math.floor(t * HIZ - gecikme(h) + 1e-9)
        for k, (a, b) in enumerate(cift):
            n = ust - k
            z, en, yuk, don, dip = durum(h, n, t)
            en, yuk = max(en, 1e-4), max(yuk, 1e-4)
            a.data = ag[n % KAT]
            a.matrix_world = Matrix.Translation((h["x"], h["y"], z)) @ don.to_4x4() @ Matrix.Diagonal((en, en, yuk, 1))
            s = min(1.0, en / 0.25)
            b.matrix_world = Matrix.Translation((h["x"], h["y"], dip)) @ Matrix.Diagonal((s, s, max(1e-4, z + 0.10 * yuk - dip), 1))
    ko.matrix_world, go.matrix_world = kamera(t)


def denetle():
    """t = SURE'deki sahne, t = 0'daki sahnenin 60 derece dönmüşü mü: konum, ölçek, dönme, renk."""
    yer = {(h["q"], h["r"]): h for h in HUCRE}
    D = Matrix.Rotation(DON, 3, "Z")
    for h in HUCRE:
        g = yer[-h["r"], h["q"] + h["r"]]
        assert (D @ Vector((h["x"], h["y"], 0)) - Vector((g["x"], g["y"], 0))).length < 1e-5
        for n in range(-4, 2):
            u, v = durum(h, n, 0.0), durum(g, n + KAT, SURE)
            assert all(abs(u[i] - v[i]) < 1e-9 for i in (0, 1, 2, 4)), (h, n)
            assert max(abs(x) for s in (D @ u[3] - v[3]) for x in s) < 1e-5
            assert n % KAT == (n + KAT) % KAT
    for a, b in zip(kamera(0.0), kamera(SURE)):
        assert max(abs(x) for s in (D.to_4x4() @ a - b) for x in s) < 1e-5


def olaylar():
    """Her halka fırladığı anda bir pıt: ortadan dışa yükselen dizi, uzaklaştıkça kısılır."""
    nota = [392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.66, 1318.5, 1567.98]
    grup = {h["ana"]: h for h in HUCRE if h["d"] < 3.7}
    out = []
    for c in range(KAT):
        for i, h in enumerate(sorted(grup.values(), key=gecikme)):
            t = (c + gecikme(h) + 0.12 * BUYUME) / HIZ
            out.append({"kare": round(t * FPS, 2) % KARE, "tur": "damla", "nota": nota[min(i, 10)], "guc": 1.5 if i == 0 else 1.25 - 0.18 * h["d"]})
        t = (c + 0.62 * BUYUME) / HIZ                          # ortadaki şapka açılır
        out.append({"kare": round(t * FPS, 2) % KARE, "tur": "nota", "nota": [523.25, 659.25, 587.33][c], "uzunluk": 0.6})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/mantar")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    denetle()
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    sc, nesne, ag, ko, go = sahne_kur(0.35 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    for k in [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        yerlestir(nesne, ag, ko, go, (k - 1) / FPS)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
