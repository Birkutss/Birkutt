"""
3D Shorts #44: "Sonsuz Tost Sarmalı" (F10): iki kollu sarmalda tost dilimleri domino gibi devrilir. Arkadan sade kızarmış
ekmek görünür; devrilince sürülmüş yüzü açılır: dalga geçtikçe sarmal renklenir (çilek, tereyağı, avokado, yaban mersini).

Döngü: iki kol da logaritmik sarmaldır. Bir tur (N dilim) sonra her dilim N öncekinin yerinde, boyunda ve sürülmüşünde;
kameranın salınımı da SURE'de kapanır: ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/tost_sarmal.py --cikti cikti/tost --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/tost --video videolar/3d-44-tost-sarmal.mp4 --imza-yok
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

FPS, SURE = 30, 8.0
KARE = int(FPS * SURE)
N = 28                                # bir turdaki dilim (sürülmüş sayısının katı)
G = 3.3                               # bir turda büyüme; iki kol arası karekökü
g = G ** (1 / N)
DT = 2 * math.pi / N
H, EN, W = 0.47, 0.46, 0.055          # yarıçap 1'deki dilimin boyu, eni, kalınlığı
ARA = math.hypot(DT, math.log(g))
ICERI, DISARI = 4 * N, 2 * N
YON = -1                              # sarmal saat yönünde
SURULMUS = [("cilek", (0.80, 0.015, 0.03)), ("tereyag", (1.0, 0.62, 0.04)),
            ("avokado", (0.27, 0.50, 0.03)), ("mersin", (0.17, 0.05, 0.45))]


def egimler(p):
    """Dilim i'nin eğimi (rad): öndeki devrilir, arkadakiler onun sırtına yaslanır."""
    on = math.floor(p)
    a = math.asin((ARA - W) / H) * (p - on) ** 1.6
    out = {on: a}
    for i in range(on - 1, on - ICERI - 2, -1):
        x = (ARA * math.cos(a) - W) / H
        a = min(math.radians(84), a + math.asin(max(0.0, min(1.0, x))))
        out[i] = a
    return out


def anahat(pay=0.0, n=14):
    """Tost dilimi: düz taban, hafif bombeli iki kubbe (y: en, z: boy). pay kadar içeri çekilir."""
    e, h = EN / 2, H
    pts = []

    def yay(cy, cz, r, a0, a1):
        for k in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n)
            pts.append((cy + (r - pay) * math.cos(a), cz + (r - pay) * math.sin(a)))
    yay(e - 0.090, 0.045, 0.045, -90, 0)            # gövde dar, üstteki iki kubbe yanlara taşar
    yay(e - 0.115, h - 0.115, 0.115, -52, 80)
    yay(-e + 0.115, h - 0.115, 0.115, 100, 232)
    yay(-e + 0.090, 0.045, 0.045, 180, 270)
    return pts


def tost_mesh(ad, mats):
    """x: kalınlık (0 = ön alt kenar, menteşe). mats: kabuk, ekmek içi, sürülmüş. Sürülmüş yüz arkada (-x): devrilince üste gelir."""
    v, f, m, yum = [], [], [], []

    def halkalar(dizi, mat, kapak):
        n = len(dizi[0][1])
        b = len(v)
        for x, pts in dizi:
            v.extend((x, y, z) for y, z in pts)
        for h in range(len(dizi) - 1):
            for k in range(n):
                a, c = b + h * n + k, b + h * n + (k + 1) % n
                f.append((a, a + n, c + n, c))
                m.append(mat)
                yum.append(True)
        for h, ters in kapak:
            q = [b + h * n + k for k in range(n)]
            f.append(tuple(q[::-1] if ters else q))
            m.append(mat)
            yum.append(False)
    c = 0.010
    halkalar([(-c, anahat(0.022)), (-c * 0.3, anahat(0.006)), (-W * 0.3, anahat()), (-W * 0.7, anahat()),
              (-W + c * 0.3, anahat(0.006)), (-W + c, anahat(0.022))], 0, [])
    ic = anahat(0.022)
    for x, ters in ((-c, False), (-W + c, True)):               # ekmeğin içi, kabuktan hafif gömük
        halkalar([(x, ic)], 1, [(0, ters)])
    # sürülmüş: kabarık, kenarı dalgalı
    def dalga(pay, gen):
        pts = anahat(pay)
        return [(y * (1 + gen * math.sin(9 * 2 * math.pi * k / len(pts))),
                 H / 2 + (z - H / 2) * (1 + gen * math.sin(7 * 2 * math.pi * k / len(pts) + 1))) for k, (y, z) in enumerate(pts)]
    s = -W + c
    halkalar([(s + 0.001, dalga(0.040, 0.03)), (s - 0.010, dalga(0.042, 0.03)), (s - 0.016, dalga(0.052, 0.03)),
              (s - 0.018, dalga(0.068, 0.03))], 2, [(3, True)])
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    for mt in mats:
        me.materials.append(mt)
    for poly, k, y in zip(me.polygons, m, yum):
        poly.material_index, poly.use_smooth = k, y
    me.update()
    return me


def malzeme(ad, rgb, rough, kat=0.0, ton=None):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = kat
    b.inputs["Coat Roughness"].default_value = 0.12
    if ton:                                                      # kızarma lekeleri (nesne koordinatı: ölçekten bağımsız)
        k, g_, r = (n.new(f"ShaderNode{x}") for x in ("TexCoord", "TexNoise", "ValToRGB"))
        g_.inputs["Scale"].default_value, g_.inputs["Detail"].default_value = 9, 4
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.66
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*rgb, 1), (*ton, 1)
        l.new(k.outputs["Object"], g_.inputs["Vector"])
        l.new(g_.outputs["Fac"], r.inputs[0])
        l.new(r.outputs[0], b.inputs["Base Color"])
    return m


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
    sc.view_settings.exposure = -0.35
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.94, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.05
    sc.world = w
    gn = bpy.data.lights.new("Gunes", "SUN")
    gn.energy, gn.angle, gn.color = 4.2, math.radians(5), (1.0, 0.96, 0.90)
    go = bpy.data.objects.new("Gunes", gn)
    go.rotation_euler = (math.radians(24), math.radians(20), math.radians(20))
    sc.collection.objects.link(go)
    zm = bpy.data.meshes.new("zemin")
    zm.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)])
    zm.materials.append(malzeme("zemin", (0.50, 0.80, 0.90), 0.6))
    sc.collection.objects.link(bpy.data.objects.new("zemin", zm))
    kabuk = malzeme("kabuk", (0.62, 0.25, 0.06), 0.65)
    ekmek = malzeme("ekmek", (1.0, 0.74, 0.40), 0.8, ton=(0.86, 0.43, 0.13))
    ag = [tost_mesh(k, (kabuk, ekmek, malzeme(k, c, 0.25, 0.6))) for k, c in SURULMUS]
    nesne = [bpy.data.objects.new(f"t{i}", ag[0]) for i in range(2 * (ICERI + DISARI))]
    for o in nesne:
        o.rotation_mode = "XYZ"
        sc.collection.objects.link(o)
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = 50, "VERTICAL", 36
    ko = bpy.data.objects.new("Kamera", kam)
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ag, ko


def yerlesim(p):
    """(i, konum, dönme, ölçek) listesi; p: 1. kolda devrilen dilimin sürekli sırası, 2. kol yarım dilim önde ve karşıda."""
    out = []
    sapma = math.atan2(math.log(g), DT)
    for kol in (0, 1):
        pk = p + 0.5 * kol
        on, eg = math.floor(pk), egimler(pk)
        for i in range(on - ICERI, on + DISARI):
            s, th = g ** (i - pk), YON * (i * DT) - math.pi / 2 + kol * math.pi
            yaw = th + math.pi / 2 - sapma if YON > 0 else th - math.pi / 2 + sapma
            out.append((i + 2 * kol, (s * math.cos(th), s * math.sin(th), 0), (0, eg.get(i, 0.0), yaw), s))
    return out


def kamera(t):
    a = 2 * math.pi * t / SURE
    az = math.radians(-14) + math.radians(13) * math.sin(a)
    yuk = math.radians(60) + math.radians(6) * math.cos(a)
    d = 6.3
    yer = Vector((d * math.cos(yuk) * math.sin(az), -d * math.cos(yuk) * math.cos(az), d * math.sin(yuk)))
    return yer, (Vector((0, 0.06, 0.05)) - yer).to_track_quat("-Z", "Y").to_euler()


def yerlestir(nesne, ag, ko, t):
    for o, (i, yer, don, s) in zip(nesne, yerlesim(N * t / SURE)):
        o.data = ag[i % len(SURULMUS)]
        o.location, o.rotation_euler, o.scale = yer, don, (s, s, s)
    ko.location, ko.rotation_euler = kamera(t)


def olaylar():
    nota = [392.0, 493.88, 587.33, 659.25, 587.33, 493.88, 440.0]
    out = []
    for i in range(N):
        out.append({"kare": round(i * KARE / N, 2), "tur": "tus", "nota": nota[i % 7], "guc": 1.25 if i % 7 == 0 else 0.95})
        out.append({"kare": round((i + 0.5) * KARE / N, 2), "tur": "tus", "nota": nota[(i + 3) % 7] / 2, "guc": 0.8})
    out += [{"kare": i * KARE / 4, "tur": "nota", "nota": [196.0, 246.94, 293.66, 246.94][i], "uzunluk": 0.5} for i in range(4)]
    return sorted(out, key=lambda o: o["kare"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", default="cikti/tost")
    ap.add_argument("--onizleme", action="store_true")
    ap.add_argument("--ornek", type=int, default=20)
    ap.add_argument("--carpan", type=float, default=0.75)
    ap.add_argument("--kareler")
    a = ap.parse_args(gpu_ayar.argv())
    assert N % len(SURULMUS) == 0
    for u, v in zip(yerlesim(0.0), yerlesim(float(N))):          # döngü birebir
        assert (v[0] - u[0]) % len(SURULMUS) == 0 and abs(u[3] - v[3]) < 1e-9
        assert all(abs(x - y) < 1e-9 for x, y in zip(u[1], v[1])) and abs(u[2][1] - v[2][1]) < 1e-9
        assert (Matrix.Rotation(u[2][2], 3, "Z").col[0] - Matrix.Rotation(v[2][2], 3, "Z").col[0]).length < 1e-5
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
