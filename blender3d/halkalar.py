"""
3D Shorts: "Halkalar" (hipnotik) - iç içe 12 halka, sarkaç dalgası gibi farklı hızlarda döner.

Halka i, 8 saniyede (6+i) yarım tur atar. Halka 180 derecede kendisiyle aynı göründüğü için
döngü kusursuz kapanır. Ara anlarda halkalar 2, 3, 4 gruba ayrılır; döngünün başında hepsi
aynı düzlemde hizalanır.

Kullanım:
    python3 blender3d/halkalar.py --cikti cikti/halka --onizleme --kareler 1,60,80,120,160
    python3 blender3d/halkalar.py --cikti cikti/halka
    python3 blender3d/montaj.py cikti/halka --video videolar/3d-06-halkalar.mp4 --baslangic 90 --yazi-y 0.71 --yazi "WAIT FOR ALL 12\nTO LINE UP"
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
from dalga_topu import _fcurveler  # noqa: E402

FPS = 30
KARE = 240
N = 12
R0, DR = 0.42, 0.2
KALINLIK = 0.045


def aci(i, t):
    return math.pi * (6 + i) * t / KARE


def hizalanma(t):
    """0..1: halkaların ne kadar aynı düzlemde olduğu (merkez ışık için)."""
    s = sum(math.cos(aci(i, t)) ** 2 for i in range(N)) / N
    return max(0.0, (s - 0.5) * 2) ** 4


def malzeme(ad, renk, emis=0.0, rough=0.18):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*renk, 1)
    b.inputs["Emission Strength"].default_value = emis
    return m


def dogrusal(obj):
    for fc in _fcurveler(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def sahne_kur(carpan, ornek):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.render.use_persistent_data = True
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.16, 0.12, 0.3, 1)
    bg.inputs[1].default_value = 0.6
    sc.world = w

    for i in range(N):
        r = R0 + DR * i
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=KALINLIK,
                                         major_segments=160, minor_segments=24)
        h = bpy.context.active_object
        h.name = f"Halka_{i}"
        bpy.ops.object.shade_smooth()
        renk = colorsys.hsv_to_rgb((0.55 + i / N) % 1.0, 0.72, 1.0)
        h.data.materials.append(malzeme(f"H{i}", renk, emis=0.35))
        # halkalar dikey düzlemde (kameraya bakar), X ekseni etrafında döner
        for t in range(KARE + 1):
            h.rotation_euler = (math.pi / 2 + aci(i, t), 0, 0)
            h.keyframe_insert("rotation_euler", index=0, frame=t + 1)
        dogrusal(h)

    # merkezde hizalanınca parlayan küre
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, segments=48, ring_count=24)
    k = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    km = malzeme("Kalp", (1.0, 0.85, 0.55), emis=0.0, rough=0.1)
    k.data.materials.append(km)
    sok = km.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for t in range(KARE + 1):
        sok.default_value = 0.4 + 14.0 * hizalanma(t)
        sok.keyframe_insert("default_value", frame=t + 1)

    # yansıyan zemin
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -R0 - DR * (N - 1) - 0.35))
    z = bpy.context.active_object
    z.data.materials.append(malzeme("Zemin", (0.2, 0.16, 0.38), rough=0.25))

    alan = bpy.data.lights.new("Anahtar", "AREA")
    alan.energy = 900
    alan.size = 4
    ao = bpy.data.objects.new("Anahtar", alan)
    ao.location = (-3, -3, 5)
    ao.rotation_euler = (math.radians(40), math.radians(-30), 0)
    sc.collection.objects.link(ao)
    arka = bpy.data.lights.new("Arka", "AREA")
    arka.energy = 600
    arka.size = 5
    arka.color = (0.7, 0.6, 1.0)
    bo = bpy.data.objects.new("Arka", arka)
    bo.location = (2.5, 4, 3)
    bo.rotation_euler = (math.radians(-50), math.radians(25), 0)
    sc.collection.objects.link(bo)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 33
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (2.2, -8.4, 1.6)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0, 0, -0.3)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return sc


def olaylar():
    # tam hizalanma (döngü başı) ve gruplaşma anları
    o = [{"kare": 0, "tur": "final"}]
    notalar = {2: 659.25, 3: 783.99, 4: 880.0}
    for g, f in notalar.items():
        for m in range(1, g):
            if (m / g) * 2 % 1 == 0 and g != 2:
                continue  # 2/4 = 1/2 zaten var
            o.append({"kare": round(KARE * m / g), "tur": "nota", "nota": f, "uzunluk": 0.8})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/halka")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.5)
    p.add_argument("--blend")
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.render_yok:
        return
    kareler = range(1, KARE + 1)
    if a.kareler:
        if "-" in a.kareler:
            b, s = a.kareler.split("-")
            kareler = range(int(b), int(s) + 1)
        else:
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
