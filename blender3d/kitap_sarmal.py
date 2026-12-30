"""
3D Shorts #42: "Sonsuz Kitap Sarmalı" (F10): kitaplar domino gibi devrilir, her kitap öncekinden büyük, sarmal hiç bitmez.

Döngü: logaritmik sarmal kendine benzer. Kamera sabit, dünya merkeze doğru küçülür. Bir tur (N kitap) sonra her kitap
N önceki kitabın yerinde, boyunda ve renginde: ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/kitap_sarmal.py --cikti cikti/kitap --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/kitap --video videolar/3d-42-kitap-sarmal.mp4 --imza-yok
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from klavye_tik import plastik  # noqa: E402

FPS, SURE = 30, 8.0
KARE = int(FPS * SURE)
N = 48                                # bir turdaki kitap (renk sayısının katı)
G = 2.7                               # bir turda büyüme
g = G ** (1 / N)
DT = 2 * math.pi / N
H, EN, W = 0.50, 0.36, 0.062          # yarıçap 1'deki kitabın boyu, eni, kalınlığı
ARA = math.hypot(DT, math.log(g))     # yarıçap 1'de ardışık iki kitap arası
ICERI, DISARI = 4 * N, 2 * N
RENK = [(0.90, 0.035, 0.05), (1.0, 0.50, 0.0), (0.0, 0.30, 0.80)]


def egimler(p):
    """Kitap i'nin eğimi (rad): öndeki devrilir, arkadakiler onun sırtına yaslanır."""
    on = math.floor(p)
    a = math.asin((ARA - W) / H) * (p - on) ** 1.6
    out = {on: a}
    for i in range(on - 1, on - ICERI - 2, -1):
        x = (ARA * math.cos(a) - W) / H
        a = min(math.radians(84), a + math.asin(max(0.0, min(1.0, x))))
        out[i] = a
    return out


def kutu(v, f, m, x, y, z, k):
    b = len(v)
    v += [(X, Y, Z) for X in x for Y in y for Z in z]
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f.append(tuple(b + i for i in q))
        m.append(k)


def kitap_mesh(ad, kapak, sayfa, serit):
    """x: kalınlık (0 = ön alt kenar, menteşe), y: en, z: boy. Kapaklar + sırt + sayfa bloğu + sırt şeritleri."""
    v, f, m = [], [], []
    t = W * 0.16
    kutu(v, f, m, (-t, 0), (-EN / 2, EN / 2), (0, H), 0)
    kutu(v, f, m, (-W, -W + t), (-EN / 2, EN / 2), (0, H), 0)
    kutu(v, f, m, (-W + t, -t), (-EN / 2, -EN / 2 + t), (0, H), 0)
    kutu(v, f, m, (-W + t, -t), (-EN / 2 + t, EN / 2 - 0.018), (0.012, H - 0.012), 1)
    for z in (0.09, H - 0.12):
        kutu(v, f, m, (-W + 0.004, -0.004), (-EN / 2 - 0.004, -EN / 2 + 0.001), (z, z + 0.03), 2)
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    for mt in (kapak, sayfa, serit):
        me.materials.append(mt)
    for poly, k in zip(me.polygons, m):
        poly.material_index = k
    me.update()
    return me


def sahne_kur(carpan, ornek):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from mathutils import Vector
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
    sc.view_settings.exposure = -0.35
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.94, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.65
    sc.world = w
    gn = bpy.data.lights.new("Gunes", "SUN")
    gn.energy, gn.angle, gn.color = 4.2, math.radians(5), (1.0, 0.96, 0.90)
    go = bpy.data.objects.new("Gunes", gn)
    go.rotation_euler = (math.radians(40), math.radians(-24), math.radians(-30))
    sc.collection.objects.link(go)
    zm = bpy.data.meshes.new("zemin")
    zm.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    zm.materials.append(plastik("zemin", (0.80, 0.84, 0.88), 0.6))
    sc.collection.objects.link(bpy.data.objects.new("zemin", zm))
    sayfa, serit = plastik("sayfa", (0.90, 0.86, 0.76), 0.7), plastik("serit", (0.92, 0.90, 0.86), 0.4)
    ag = [kitap_mesh(f"kitap{k}", plastik(f"kapak{k}", c, 0.35), sayfa, serit) for k, c in enumerate(RENK)]
    nesne = [bpy.data.objects.new(f"k{i}", ag[0]) for i in range(ICERI + DISARI)]
    for o in nesne:
        o.rotation_mode = "XYZ"
        sc.collection.objects.link(o)
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = 50, "VERTICAL", 36
    ko = bpy.data.objects.new("Kamera", kam)
    ko.location = (0, -3.7, 4.7)
    ko.rotation_euler = (Vector((0, 0.10, 0.05)) - ko.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ag


def yerlesim(p):
    """(i, konum, dönme, ölçek) listesi; p: devrilmekte olan kitabın sürekli sırası."""
    on, eg, out = math.floor(p), egimler(p), []
    sapma = math.atan2(math.log(g), DT)            # sarmal teğeti çemberinkinden bu kadar dışa döner
    for i in range(on - ICERI, on + DISARI):
        s, th = g ** (i - p), i * DT - math.pi / 2
        out.append((i, (s * math.cos(th), s * math.sin(th), 0), (0, eg.get(i, 0.0), th + math.pi / 2 - sapma), s))
    return out


def yerlestir(nesne, ag, t):
    for o, (i, yer, don, s) in zip(nesne, yerlesim(N * t / SURE)):
        o.data = ag[i % len(RENK)]
        o.location, o.rotation_euler, o.scale = yer, don, (s, s, s)


def olaylar():
    nota = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 880.0, 783.99]
    out = [{"kare": round(i * KARE / N, 2), "tur": "ahsap", "nota": nota[i % 8], "guc": 1.25 if i % 8 == 0 else 0.9} for i in range(N)]
    out += [{"kare": i * KARE / 4, "tur": "nota", "nota": [261.63, 329.63, 392.0, 329.63][i], "uzunluk": 0.5} for i in range(4)]
    return sorted(out, key=lambda o: o["kare"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", default="cikti/kitap")
    ap.add_argument("--onizleme", action="store_true")
    ap.add_argument("--ornek", type=int, default=20)
    ap.add_argument("--carpan", type=float, default=0.75)
    ap.add_argument("--kareler")
    a = ap.parse_args(gpu_ayar.argv())
    for u, v in zip(yerlesim(0.0), yerlesim(float(N))):          # döngü birebir
        assert u[0] + N == v[0] and u[0] % 3 == v[0] % 3 and abs(u[3] - v[3]) < 1e-9
        assert all(abs(x - y) < 1e-9 for x, y in zip(u[1], v[1])) and abs(u[2][1] - v[2][1]) < 1e-9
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
