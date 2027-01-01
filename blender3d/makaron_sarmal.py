"""
3D Shorts #48: "Sonsuz Makaronlar" (F9: sonsuz katman) - her makaronun üstüne minik bir makaron zıplar, kenarının üstünde
madeni para gibi döner, yatar ve şişip eskisini örter. Üç renk, ekranın ortasından dönen üç kollu bir sarmal çizer.

3d-41/45/47'den farkı: nesne (üst üste dizilen makaron kuleleri), hareket (para gibi dönüp yatma), dalga (dönen sarmal),
kamera (ne döner ne ilerler, hafifçe yaklaşıp uzaklaşır).

Döngü: gecikme açıyla 2*pi'de tam 3 katman artar; 3 renk olduğu için sarmalın dikiş yeri yoktur. Kuleler sabit hızla
alçalır. t = SURE'de her hücre tam 3 katman kayar: ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/makaron_sarmal.py --cikti cikti/makaron --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/makaron --video videolar/3d-48-makaron-sarmal.mp4 --imza-yok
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

FPS, SURE = 30, 9.0
KARE = int(FPS * SURE)
KAT = 3
HIZ = KAT / SURE
SIRA = math.sqrt(3) / 2
RENK = [(0.95, 0.10, 0.27), (0.22, 0.62, 0.16), (0.20, 0.16, 0.80)]      # çilek, fıstık, yaban mersini
R, DZ = 0.515, 0.56                     # makaron yarıçapı, kalınlık = katman farkı (hücre aralığı 1)
HALKA = 0.42                           # merkezden uzaklık başına gecikme (katman birimi)
FAZ = 0.30
BUYUME = 0.60
KATMAN = 5
TILT, KAM_D, LENS = math.radians(36), 10.2, 56


def hucreler():
    out = []
    for j in range(-8, 13):
        for i in range(-8, 9):
            x, y = i + 0.5 * (j % 2), j * SIRA
            if abs(x) > 3.3 + 0.25 * max(0.0, y + 4):
                continue
            rng = np.random.default_rng(4800 + 100 * (i + 20) + j + 20)
            orta = (i, j) == (0, 0)
            out.append(dict(i=i, j=j, x=x, y=y, d=math.hypot(x, y), sap=0.0 if orta else rng.uniform(-0.04, 0.04),
                            yon=rng.uniform(0, 6.28, KAT), kay=rng.uniform(-0.012, 0.012, (KAT, 2)), don=rng.uniform(0, 6.28, KAT)))
    return out


HUCRE = hucreler()


def gecikme(h):
    a = KAT * math.atan2(h["y"], h["x"]) / (2 * math.pi) if h["d"] else 0.0
    return HALKA * h["d"] - a + h["sap"] - FAZ


def yumusak(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def durum(h, n, t):
    """Katman n: (orta konum, ölçek, dönme matrisi). Kule sabit hızla alçalır."""
    f = min(1.0, max(0.0, (t * HIZ - gecikme(h) - n) / BUYUME))
    m = n % KAT
    taban = (n - (t * HIZ - gecikme(h))) * DZ                  # bu katmanın oturduğu yüzey
    s = (0.42 * (1 - (1 - min(1, f / 0.14)) ** 3) + 0.58 * yumusak((f - 0.50) / 0.40)) if f > 0 else 0.0
    s *= 1 + 0.07 * math.sin(math.pi * min(1, max(0, (f - 0.72) / 0.28)))      # şişerken hafif taşar
    yat = yumusak((f - 0.34) / 0.34)                           # 0 kenarının üstünde, 1 yatık
    titre = 0.13 * math.sin(math.pi * min(1, max(0, (f - 0.62) / 0.34))) * math.cos(26 * f)
    aci = math.pi / 2 * (1 - yat) + titre
    zip_ = 0.55 * 4 * (f / 0.30) * (1 - f / 0.30) if f < 0.30 else 0.0          # eski makaronun üstünden zıplar
    yuk = s * (R * abs(math.sin(aci)) + DZ / 2 * abs(math.cos(aci)))
    donus = h["yon"][m] + math.radians(900) * (1 - yumusak(f / 0.80)) ** 1.4
    don = Matrix.Rotation(donus, 3, "Z") @ Matrix.Rotation(aci, 3, "X") @ Matrix.Rotation(h["don"][m], 3, "Z")
    o = yat
    return (h["x"] + o * h["kay"][m][0], h["y"] + o * h["kay"][m][1], taban + yuk + zip_), s, don


def makaron_mesh(ad, kabuk, etek, krema, n=128):
    """Yarıçap R, kalınlık DZ: iki parlak kubbe kabuk, pütürlü etekleri, arada krema."""
    rng = np.random.default_rng(3)
    dalga = np.zeros(n)
    for fr in range(9, 34):
        dalga += rng.normal(0, 1) * np.cos(2 * np.pi * (fr * np.arange(n) / n + rng.uniform()))
    dalga /= np.abs(dalga).max()
    H = DZ / 2
    prof = [(R * 0.965 * math.sin(a), 0.115 + (H - 0.115) * math.cos(a) ** 0.80, 0, 0.0) for a in np.linspace(0.06, math.pi / 2 * 0.995, 18)]
    prof += [(R * 0.975, 0.112, 1, 0.3), (R * 1.0, 0.098, 1, 1.0), (R * 1.0, 0.078, 1, 1.0), (R * 0.97, 0.062, 1, 0.6), (R * 0.90, 0.055, 1, 0.0)]
    prof += [(R * 0.90, 0.052, 2, 0.0), (R * 0.925, 0.025, 2, 0.0), (R * 0.93, 0.0, 2, 0.0)]
    tam = prof + [(r, -z, m, d) for r, z, m, d in prof[-2::-1]]
    v, f, mi = [(0, 0, H)], [], []
    for r, z, m, d in tam:
        kay = np.roll(dalga, 37 if z < 0 else 0)
        for k in range(n):
            q = r + 0.022 * d * kay[k]
            v.append((q * math.cos(2 * math.pi * k / n), q * math.sin(2 * math.pi * k / n), z + 0.010 * d * kay[(k * 3) % n]))
    v.append((0, 0, -H))
    son = len(v) - 1
    for k in range(n):
        k2 = (k + 1) % n
        f.append((0, 1 + k, 1 + k2))
        mi.append(0)
        for h in range(len(tam) - 1):
            a = 1 + h * n
            f.append((a + k, a + n + k, a + n + k2, a + k2))
            mi.append(max(tam[h][2], tam[h + 1][2]) if tam[h][1] > 0 else max(tam[h][2], tam[h + 1][2]))
        a = 1 + (len(tam) - 1) * n
        f.append((a + k, son, a + k2))
        mi.append(0)
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    for x in (kabuk, etek, krema):
        me.materials.append(x)
    me.polygons.foreach_set("material_index", mi)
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
    sc.view_settings.exposure = -0.20
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.95, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sc.world = w
    g = bpy.data.lights.new("Gunes", "SUN")
    g.energy, g.angle, g.color = 4.2, math.radians(7), (1.0, 0.95, 0.88)
    go = bpy.data.objects.new("Gunes", g)
    go.rotation_euler = Euler((math.radians(40), math.radians(-14), math.radians(-60)))
    sc.collection.objects.link(go)
    krema = plastik("krema", (0.93, 0.86, 0.74), 0.5)
    ag = [makaron_mesh(f"m{c}", plastik(f"renk{c}", rgb, 0.36), plastik(f"etek{c}", tuple(min(1, x * 0.8 + 0.10) for x in rgb), 0.7), krema)
          for c, rgb in enumerate(RENK)]
    nesne = []
    for i, _ in enumerate(HUCRE):
        uc = [bpy.data.objects.new(f"m{i}_{k}", ag[0]) for k in range(KATMAN)]
        for o in uc:
            sc.collection.objects.link(o)
        nesne.append(uc)
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = LENS, "VERTICAL", 36
    ko = bpy.data.objects.new("Kamera", kam)
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ag, ko


def kamera(t):
    c = math.cos(2 * math.pi * t / SURE)
    rot = Matrix.Rotation(math.radians(6) * math.sin(2 * math.pi * t / SURE), 4, "Z") @ Matrix.Rotation(TILT, 4, "X")
    return Matrix.Translation(rot @ Vector((0, 0, KAM_D - 0.7 * c)) + Vector((0, 0.1, 0))) @ rot


def yerlestir(nesne, ag, ko, t):
    for h, uc in zip(HUCRE, nesne):
        ust = math.floor(t * HIZ - gecikme(h) + 1e-9)
        for k, o in enumerate(uc):
            n = ust - k
            yer, s, don = durum(h, n, t)
            s = max(s, 1e-4)
            o.data = ag[n % KAT]
            o.matrix_world = Matrix.Translation(yer) @ don.to_4x4() @ Matrix.Diagonal((s, s, s, 1))
    ko.matrix_world = kamera(t)


def denetle():
    for h in HUCRE:
        for n in range(-5, 6):
            u, v = durum(h, n, 0.0), durum(h, n + KAT, SURE)
            assert all(abs(p - q) < 1e-6 for p, q in zip(u[0], v[0])) and abs(u[1] - v[1]) < 1e-9, (h, n)
            assert max(abs(x) for s in (u[2] - v[2]) for x in s) < 1e-5
        assert gecikme(h) > -4
    assert max(abs(x) for s in (kamera(0) - kamera(SURE)) for x in s) < 1e-6


def olaylar():
    """Ortadaki makaronlar yattıkça pıt: merkezden dışa alçalan pentatonik dizi, uzaklaştıkça kısılır."""
    nota = [1174.66, 1046.5, 880.0, 783.99, 659.25, 587.33, 523.25, 440.0]
    aday = []
    for h in HUCRE:
        if h["d"] > 2.1:
            continue
        for n in range(-5, 8):
            t = (n + gecikme(h) + 0.66 * BUYUME) / HIZ
            if 0 <= t < SURE:
                aday.append((t * FPS, h["d"]))
    out, son = [], -9
    for k, d in sorted(aday):
        if k - son < 2.5:
            continue
        son = k
        out.append({"kare": round(k, 2) % KARE, "tur": "damla", "nota": nota[min(7, int(d * 3.6))], "guc": 1.5 if d == 0 else 1.25 - 0.22 * d})
    for c in range(KAT):
        out.append({"kare": c * KARE / KAT, "tur": "nota", "nota": [587.33, 523.25, 659.25][c], "uzunluk": 0.6})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/makaron")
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
