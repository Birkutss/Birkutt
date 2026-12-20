"""
3D Shorts: "Halka Atma" (Will it fit?) - üç halka atılır: ikisi direğe çarpıp seker, üçüncüsü oturur.

8 saniyelik kusursuz döngü:
  0.3 sn  1. halka soldan gelir (1,6 sn'de direğin tepesine çarpar, sağa seker)
  2.3 sn  2. halka sağdan gelir (3,7 sn'de direğin yanına çarpar, sola seker)
  4.3 sn  3. halka gelir, 5,5 sn'de direğe tam geçer, kayarak iner
  6.7 sn  direk halkayla birlikte kaideye gömülür, boş olarak geri çıkar

Kullanım:
    python3 blender3d/halka_atma.py --cikti cikti/atma --onizleme --kareler 1,48,110,166,180,210,240
    python3 blender3d/halka_atma.py --cikti cikti/atma
    python3 blender3d/montaj.py cikti/atma --video videolar/3d-07-halka-atma.mp4 --baslangic 42 --yazi-y 0.72 --yazi "WILL IT LAND\nON THE PEG?"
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
from dalga_topu import _fcurveler  # noqa: E402

FPS = 30
KARE = 240

KAIDE_Z = 0.0          # kaidenin üst yüzü
DIREK_H = 1.6
DIREK_R = 0.11
HALKA_R, HALKA_r = 0.42, 0.075
UST = KAIDE_Z + DIREK_H

T1_BAS, T1_CARP, T1_SON = 8, 48, 84
T2_BAS, T2_CARP, T2_SON = 68, 110, 146
T3_BAS, T3_GIR, T3_DIP = 128, 165, 178
GOM_BAS, GOM_SON = 200, 216
CIK_BAS, CIK_SON = 220, 236


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def parabol(a, b, s, h):
    return tuple(a[k] + (b[k] - a[k]) * s + (4 * h * s * (1 - s) if k == 2 else 0) for k in range(3))


def balistik(a, b, s):
    """Yerçekimiyle düşüş: yatayda doğrusal, dikeyde ivmeli."""
    return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s * s + 1.2 * s * (1 - s))


def direk_dz(t):
    if t < GOM_BAS:
        return 0.0
    if t <= GOM_SON:
        return -(DIREK_H + 0.3) * smooth(GOM_BAS, GOM_SON, t)
    if t < CIK_BAS:
        return -(DIREK_H + 0.3)
    return -(DIREK_H + 0.3) * (1 - smooth(CIK_BAS, CIK_SON, t))


def halka1(t):
    """Soldan gelir, kenarı direğin tepesine çarpar, sağa seker ve kadrajdan düşer."""
    carp = (0.47, 0.0, UST + 0.05)
    if t < T1_BAS:
        return None
    if t <= T1_CARP:
        s = (t - T1_BAS) / (T1_CARP - T1_BAS)
        return parabol((-3.6, 0.3, 5.2), carp, s, 1.2), (0.2 + 0.1 * s, -0.25 * s, 0)
    if t <= T1_SON:
        s = (t - T1_CARP) / (T1_SON - T1_CARP)
        return balistik(carp, (2.9, -0.4, -4.5), s), (0.3 - 1.2 * s, -0.25 - 5.5 * s, 0)
    return None


def halka2(t):
    """Sağdan gelir, direğin gövdesine çarpar, sola seker."""
    carp = (DIREK_R + HALKA_R - 0.02, 0.0, UST - 0.5)
    if t < T2_BAS:
        return None
    if t <= T2_CARP:
        s = (t - T2_BAS) / (T2_CARP - T2_BAS)
        return parabol((3.7, 0.2, 5.0), carp, s, 1.0), (0.15, 0.2 * s, 0)
    if t <= T2_SON:
        s = (t - T2_CARP) / (T2_SON - T2_CARP)
        return balistik(carp, (-3.0, -0.6, -4.5), s), (0.15 + 2.5 * s, 0.2 + 4.0 * s, 0)
    return None


def halka3(t):
    """Tam isabet: direğe geçer, kayar, dipte titreyip durur, direkle birlikte gömülür."""
    giris = (0.0, 0.0, UST + 0.35)
    dip = KAIDE_Z + HALKA_r + 0.01
    if t < T3_BAS or t > GOM_SON + 1:
        return None
    if t <= T3_GIR:
        s = (t - T3_BAS) / (T3_GIR - T3_BAS)
        return parabol((-3.4, 0.6, 5.6), giris, s, 1.4), (0.25 * (1 - s), 0.15 * (1 - s), 0)
    if t <= T3_DIP:
        s = (t - T3_GIR) / (T3_DIP - T3_GIR)
        return (0, 0, giris[2] + (dip - giris[2]) * s * s), (0.0, 0.0, 0)
    dt = t - T3_DIP
    salla = 0.16 * math.exp(-dt / 7) * math.sin(dt * 0.9)
    z = dip + 0.04 * abs(math.sin(dt * 0.9)) * math.exp(-dt / 5) + direk_dz(t)
    return (0, 0, z), (salla, 0.6 * salla, 0)


def malzeme(ad, renk, rough=0.3, coat=0.6, emis=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Emission Color"].default_value = (*renk, 1)
    b.inputs["Emission Strength"].default_value = emis
    return m


def halka_anim(obj, fn):
    for t in range(KARE + 1):
        r = fn(t)
        gizli = r is None
        if not gizli:
            obj.location, obj.rotation_euler = r[0], r[1]
        obj.hide_render = gizli
        obj.keyframe_insert("location", frame=t + 1)
        obj.keyframe_insert("rotation_euler", frame=t + 1)
        obj.keyframe_insert("hide_render", frame=t + 1)
    for fc in _fcurveler(obj):
        if fc.data_path != "hide_render":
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
    bg.inputs[0].default_value = (0.45, 0.82, 0.78, 1)
    bg.inputs[1].default_value = 0.7
    sc.world = w

    # kaide: uzun silindir (alt kısmı kadraj dışı), ortasında direğin gömüldüğü kör delik
    bpy.ops.mesh.primitive_cylinder_add(radius=1.25, depth=3.0, vertices=96,
                                        location=(0, 0, KAIDE_Z - 1.5))
    kaide = bpy.context.active_object
    bpy.ops.mesh.primitive_cylinder_add(radius=0.62, depth=3.0, vertices=96, location=(0, 0, KAIDE_Z - 1.0 + 0.5))
    oyuk = bpy.context.active_object
    bm = kaide.modifiers.new("Delik", "BOOLEAN")
    bm.operation = "DIFFERENCE"
    bm.object = oyuk
    bpy.context.view_layer.objects.active = kaide
    bpy.ops.object.modifier_apply(modifier="Delik")
    bpy.data.objects.remove(oyuk)
    bv = kaide.modifiers.new("Pah", "BEVEL")
    bv.width = 0.04
    bv.segments = 4
    bv.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth()
    kaide.data.materials.append(malzeme("Kaide", (1.0, 0.78, 0.7), rough=0.35))

    # isabet ışığı: kaidenin kenarında halka şeklinde şerit
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25, minor_radius=0.035, major_segments=128,
                                     minor_segments=12, location=(0, 0, KAIDE_Z - 0.02))
    serit = bpy.context.active_object
    sm = malzeme("Serit", (0.35, 1.0, 0.55), rough=0.2, emis=0.0)
    serit.data.materials.append(sm)
    sok = sm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for t in range(0, KARE + 1, 2):
        a = smooth(T3_DIP - 2, T3_DIP + 3, t) * (1 - smooth(GOM_BAS, GOM_SON + 6, t))
        sok.default_value = 0.2 + 7.0 * a
        sok.keyframe_insert("default_value", frame=t + 1)

    # direk
    bpy.ops.mesh.primitive_cylinder_add(radius=DIREK_R, depth=DIREK_H + 0.3, vertices=48,
                                        location=(0, 0, KAIDE_Z + DIREK_H / 2 - 0.15))
    direk = bpy.context.active_object
    bpy.ops.mesh.primitive_cylinder_add(radius=0.58, depth=0.08, vertices=96, location=(0, 0, KAIDE_Z - 0.04))
    tabla = bpy.context.active_object
    bpy.ops.mesh.primitive_uv_sphere_add(radius=DIREK_R, segments=48, ring_count=24, location=(0, 0, UST))
    tepe = bpy.context.active_object
    tepe.select_set(True)
    tabla.select_set(True)
    direk.select_set(True)
    bpy.context.view_layer.objects.active = direk
    bpy.ops.object.join()
    bpy.ops.object.shade_smooth()
    direk.data.materials.append(malzeme("Direk", (1.0, 0.45, 0.5), rough=0.2, coat=1.0))
    z0 = direk.location.z
    for t in range(KARE + 1):
        direk.location.z = z0 + direk_dz(t)
        direk.keyframe_insert("location", index=2, frame=t + 1)

    renkler = [(0.35, 0.55, 1.0), (1.0, 0.75, 0.2), (0.6, 0.4, 1.0)]
    for n, (fn, renk) in enumerate(zip((halka1, halka2, halka3), renkler)):
        bpy.ops.mesh.primitive_torus_add(major_radius=HALKA_R, minor_radius=HALKA_r,
                                         major_segments=96, minor_segments=24)
        h = bpy.context.active_object
        h.name = f"Halka_{n}"
        bpy.ops.object.shade_smooth()
        h.data.materials.append(malzeme(f"Halka_{n}", renk, rough=0.15, coat=1.0))
        halka_anim(h, fn)

    alan = bpy.data.lights.new("Anahtar", "AREA")
    alan.energy = 1000
    alan.size = 4
    alan.color = (1.0, 0.96, 0.92)
    ao = bpy.data.objects.new("Anahtar", alan)
    ao.location = (-3, -3.5, 6)
    ao.rotation_euler = (math.radians(35), math.radians(-25), 0)
    sc.collection.objects.link(ao)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 44
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.5, -6.8, 2.7)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0, 0, 0.8)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return sc


def olaylar():
    return [
        {"kare": T1_CARP, "tur": "zip", "nota": 392.0},
        {"kare": T2_CARP, "tur": "zip", "nota": 349.23},
        {"kare": T3_DIP, "tur": "final"},
        {"kare": GOM_BAS, "tur": "firlat"},
    ]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/atma")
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
