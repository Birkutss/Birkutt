"""
3D Shorts #41: "Sonsuz Çiçekler" (F9: sonsuz katman) - ekranı dolduran çiçek tarlası; her çiçeğin göbeği şişer, yeni
çiçek olur, eskisini örter, onun göbeğinden de yenisi çıkar. Dalga çaprazlama yürür, hiç bitmez.

Döngü: 3 renk, renk başına SURE/3. Katman n'in büyümesi b(t*3/SURE - gecikme(hücre) - n); t = SURE'de katmanlar tam 3
kayar ve sahne 3*DZ yükselir, kamera da onunla yükselir: ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/cicek_katman.py --cikti cikti/cicek2 --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/cicek2 --video videolar/3d-41-cicek-katman.mp4 --imza-yok
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from klavye_tik import plastik  # noqa: E402

FPS, SURE = 30, 12.0
KARE = int(FPS * SURE)
KAT = 3                          # döngüdeki renk (katman) sayısı
RENK = [(0.95, 0.045, 0.22), (1.0, 0.40, 0.0), (0.90, 0.88, 0.86)]   # pembe, sarı, beyaz
R, RZ, DZ = 0.75, 0.50, 0.20     # tam açılmış çiçeğin yarıçapı, kubbe yüksekliği, katman farkı (hücre aralığı 1)
DALGA = (0.07, 0.125)            # hücre başına gecikme (katman birimi), x ve y yönünde
BUYUME = 1.25                    # bir çiçeğin göbekten tam açılmaya geçişi (katman birimi)
TILT, YAW, KAM_D, LENS = math.radians(40), math.radians(-14), 11.0, 60


def hucreler():
    out = []
    for j in range(-9, 17):
        for i in range(-9, 10):
            x, y = i + 0.5 * (j % 2), j * math.sqrt(3) / 2
            if abs(x) < 3.6 + 0.34 * (y + 7):
                out.append((x, y))
    return out


HUCRE = hucreler()


def gecikme(x, y):
    return DALGA[0] * x + DALGA[1] * y


def buyu(f):
    """0..1 -> ölçek: göbek olarak belirir, bir süre göbek kalır, sonra açılır."""
    f = min(1.0, max(0.0, f))
    if f == 0:
        return 0.0
    gobek = 0.24 * (1 - (1 - min(1, f / 0.22)) ** 3)
    q = min(1.0, max(0.0, (f - 0.16) / 0.84))
    return gobek + (1 - 0.24) * q * q * (3 - 2 * q)


def cicek_mesh(ad, n=120, m=26):
    """Altı taç yapraklı, yapraklar arasında yumuşak oluk olan şişkin kubbe (birim yarıçap)."""
    v, yuz = [(0, 0, 1.0)], []
    for h in range(1, m + 1):
        a = math.pi * 0.62 * h / m
        for k in range(n):
            t = 2 * math.pi * k / n
            oluk = 1 - abs(math.cos(3 * t)) ** 0.75
            w = math.sin(min(a, math.pi / 2)) ** 1.5
            r = math.sin(a) * (1 - 0.17 * oluk * w)
            v.append((r * math.cos(t), r * math.sin(t), math.cos(a) - 0.20 * oluk * w * math.sin(a)))
    for k in range(n):
        yuz.append((0, 1 + k, 1 + (k + 1) % n))
        for h in range(m - 1):
            a, b = 1 + h * n + k, 1 + h * n + (k + 1) % n
            yuz.append((a, a + n, b + n, b))
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], yuz)
    me.shade_smooth()
    return me


def durum(x, y, n, t):
    """Katman n'in (z, ölçek, dönme): t saniye. Kamera ile yükselen eksende."""
    p = t * KAT / SURE - gecikme(x, y)
    f = (p - n) / BUYUME
    s = buyu(f)
    q = max(0.0, min(1.0, (s - 0.24) / 0.76))
    tepe = (n - 1) * DZ + RZ - 0.10          # göbek eski çiçeğin tepesine oturur
    z = tepe + (n * DZ - tepe) * q
    return z - t * KAT / SURE * DZ, s, math.radians(60) * (1 - q) + math.radians(60 / KAT) * n   # KAT katmanda 60 derece = 6 yapraklı çiçekte aynı görüntü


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
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.94, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.world = w
    g = bpy.data.lights.new("Gunes", "SUN")
    g.energy, g.angle, g.color = 4.4, math.radians(6), (1.0, 0.95, 0.88)
    go = bpy.data.objects.new("Gunes", g)
    go.rotation_euler = (math.radians(56), math.radians(-20), math.radians(-60))
    sc.collection.objects.link(go)
    ag = []
    for c, rgb in enumerate(RENK):
        me = cicek_mesh(f"cicek{c}")
        me.materials.append(plastik(f"renk{c}", rgb, 0.38))
        ag.append(me)
    nesne = [[bpy.data.objects.new(f"c{i}_{k}", ag[0]) for k in range(3)] for i in range(len(HUCRE))]
    for uc in nesne:
        for o in uc:
            sc.collection.objects.link(o)
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = LENS, "VERTICAL", 36
    ko = bpy.data.objects.new("Kamera", kam)
    from mathutils import Matrix, Vector
    rot = Matrix.Rotation(YAW, 4, "Z") @ Matrix.Rotation(TILT, 4, "X")
    ko.matrix_world = Matrix.Translation(rot @ Vector((0, 0, KAM_D)) + Vector((0, 0.4, 0.2))) @ rot
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ag


def yerlestir(nesne, ag, t):
    for (x, y), uc in zip(HUCRE, nesne):
        ust = math.floor(t * KAT / SURE - gecikme(x, y))        # büyümeye en son başlayan katman
        for k, o in enumerate(uc):
            n = ust - k
            z, s, a = durum(x, y, n, t)
            o.data = ag[n % KAT]
            o.location, o.rotation_euler = (x, y, z), (0, 0, a)
            s = max(s, 1e-4)
            o.scale = (R * s, R * s, RZ * s)


def olaylar():
    """Dalga cephesi ekranı süpürürken sıra sıra yumuşak pıt: her katmanda yükselen pentatonik dizi."""
    nota = [392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    out, adet = [], 16
    for c in range(KAT):
        for i in range(adet):
            t = (c + i / adet) * SURE / KAT
            out.append({"kare": round(t * FPS, 2) % KARE, "tur": "damla", "nota": nota[(i + 2 * c) % 8], "guc": 1.0 + 0.4 * (i % 4 == 0)})
        out.append({"kare": c * KARE / KAT, "tur": "nota", "nota": [523.25, 587.33, 659.25][c], "uzunluk": 0.6})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/cicek")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    for x, y in HUCRE[::37]:                       # döngü: t = SURE, KAT katman ötesi t = 0 ile aynı
        u, v = durum(x, y, 0, 0.0), durum(x, y, KAT, SURE)
        assert abs(u[0] - v[0]) < 1e-9 and abs(u[1] - v[1]) < 1e-9
        fark = math.degrees(v[2] - u[2]) % 60
        assert min(fark, 60 - fark) < 1e-6
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    sc, nesne, ag = sahne_kur(0.35 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    for k in [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        yerlestir(nesne, ag, (k - 1) / FPS)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
