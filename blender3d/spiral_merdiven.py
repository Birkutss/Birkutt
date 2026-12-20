"""
3D Shorts #3: "Spiral Merdiven" - bilye sonsuz spiral merdivenden iner, her basamak bir nota çalar.

Melodi: Ode to Joy (Beethoven, kamu malı beste), ilk cümle, 15 nota, 16 vuruş, 120 BPM = 8 sn.
Basamakların açısı ve yüksekliği notanın zamanına göre dizilir: ritim gözle görülür.
Merdiven her turda kendini tekrar eder; kamera bilyeyle birlikte bir tur döner ve iner,
böylece 8. saniyedeki görüntü 0. saniyedekiyle aynıdır (kusursuz döngü).

Kullanım:
    python3 blender3d/spiral_merdiven.py --cikti cikti/spiral --onizleme --kareler 1,40,120,200
    python3 blender3d/spiral_merdiven.py --cikti cikti/spiral
    python3 blender3d/montaj.py cikti/spiral --video videolar/3d-03-spiral-merdiven.mp4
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
VURUS = 16                    # bir tur = bir melodi cümlesi
SURE = 8.0                    # 120 BPM
KARE = int(FPS * SURE)        # 240
VURUS_SN = SURE / VURUS       # 0.5 sn

# (nota adı, Hz, süre vuruş) — Ode to Joy, ilk cümle
NOTALAR = [
    ("E", 659.25, 1), ("E", 659.25, 1), ("F", 698.46, 1), ("G", 783.99, 1),
    ("G", 783.99, 1), ("F", 698.46, 1), ("E", 659.25, 1), ("D", 587.33, 1),
    ("C", 523.25, 1), ("C", 523.25, 1), ("D", 587.33, 1), ("E", 659.25, 1),
    ("E", 659.25, 1.5), ("D", 587.33, 0.5), ("D", 587.33, 2),
]
assert sum(n[2] for n in NOTALAR) == VURUS

RENK = {  # pastel, perdeye göre
    "C": (1.0, 0.55, 0.5), "D": (1.0, 0.72, 0.45), "E": (1.0, 0.9, 0.55),
    "F": (0.55, 0.9, 0.7), "G": (0.45, 0.78, 0.9),
}

TUR_YUKSEKLIK = 4.0
YARICAP = 1.25
R_BILYE = 0.19
BASAMAK_KALINLIK = 0.22
TURLAR = range(-2, 5)  # görünen turlar (yukarıda 2, aşağıda 2)

BASLANGIC = []
_b = 0.0
for _n in NOTALAR:
    BASLANGIC.append(_b)
    _b += _n[2]


def aci(vurus):
    return 2 * math.pi * vurus / VURUS


def yukseklik(vurus):
    return -TUR_YUKSEKLIK * vurus / VURUS


def basamak_ust(k, tur):
    b = BASLANGIC[k] + VURUS * tur
    return aci(b), yukseklik(b)


def parlama(dt):
    """Basamağa vuruştan sonraki parlama (dt saniye)."""
    if dt < 0:
        return 0.0
    return math.exp(-dt / 0.45)


def cokme(dt):
    if dt < 0:
        return 0.0
    return -0.06 * math.exp(-dt / 0.12) * math.cos(dt * 30)


def bilye(T):
    """T saniye (0..8). Bilye merkezi."""
    T = T % SURE
    v = T / VURUS_SN
    k = max(i for i, b in enumerate(BASLANGIC) if b <= v + 1e-9)
    b0 = BASLANGIC[k]
    d = NOTALAR[k][2]
    s = (v - b0) / d
    a0, z0 = aci(b0), yukseklik(b0)
    a1, z1 = aci(b0 + d), yukseklik(b0 + d)
    a = a0 + (a1 - a0) * s
    h = 0.22 + 0.32 * d
    z = z0 + (z1 - z0) * s + 4 * h * s * (1 - s) + BASAMAK_KALINLIK / 2 + R_BILYE
    return (YARICAP * math.cos(a), YARICAP * math.sin(a), z)


def kamera(T):
    a = aci(T / VURUS_SN) - math.radians(30)
    z = yukseklik(T / VURUS_SN)
    konum = (4.1 * math.cos(a), 4.1 * math.sin(a), z + 3.7)
    hedef = (0.0, 0.0, z - 1.6)
    return konum, hedef


def malzeme_basamak():
    m = bpy.data.materials.new("Basamak")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    info = n.new("ShaderNodeObjectInfo")
    carp = n.new("ShaderNodeMath")
    carp.operation = "MULTIPLY"
    carp.inputs[1].default_value = 6.0
    l.new(info.outputs["Color"], b.inputs["Base Color"])
    l.new(info.outputs["Color"], b.inputs["Emission Color"])
    l.new(info.outputs["Alpha"], carp.inputs[0])
    l.new(carp.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.4
    b.inputs["Coat Weight"].default_value = 0.4
    return m


def malzeme(ad, renk, rough=0.3, coat=0.5, emis=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    if emis:
        b.inputs["Emission Color"].default_value = (*renk, 1)
        b.inputs["Emission Strength"].default_value = emis
    return m


def fc_doldur(obj, yol, indeks, degerler):
    fc = [f for f in _fcurveler(obj) if f.data_path == yol and f.array_index == indeks][0]
    v = []
    for t, d in enumerate(degerler):
        v += [t + 1, d]
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(degerler))
    fc.keyframe_points.foreach_set("co", v)
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
    fc.update()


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
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.42, 0.78, 1)
    bg.inputs[1].default_value = 0.5
    sc.world = w

    # Orta sütun (sonsuz görünmesi için uzun)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=TUR_YUKSEKLIK * 10, vertices=64,
                                        location=(0, 0, -TUR_YUKSEKLIK * 2))
    sutun = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    sutun.data.materials.append(malzeme("Sutun", (0.78, 0.72, 0.95), rough=0.5, coat=0.2))

    # Basamak şablonu
    bpy.ops.mesh.primitive_cube_add(size=1)
    s = bpy.context.active_object
    s.scale = (0.95, 0.44, BASAMAK_KALINLIK)
    bpy.ops.object.transform_apply(scale=True)
    bev = s.modifiers.new("Pah", "BEVEL")
    bev.width = 0.06
    bev.segments = 4
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    s.data.materials.append(malzeme_basamak())
    mesh = s.data
    bpy.data.objects.remove(s)

    zamanlar = [t / FPS for t in range(KARE + 1)]
    for tur in TURLAR:
        for k, (ad, _, _) in enumerate(NOTALAR):
            a, z = basamak_ust(k, tur)
            o = bpy.data.objects.new(f"B_{tur}_{k}", mesh)
            o.location = (YARICAP * math.cos(a), YARICAP * math.sin(a), z)
            o.rotation_euler = (0, 0, a)
            sc.collection.objects.link(o)
            vurus_sn = (BASLANGIC[k] + VURUS * tur) * VURUS_SN
            r, g, b = RENK[ad]
            o.color = (r, g, b, 0)
            o.keyframe_insert("color", frame=1)
            o.keyframe_insert("location", index=2, frame=1)
            fc_doldur(o, "color", 3, [parlama(T - vurus_sn) for T in zamanlar])
            fc_doldur(o, "location", 2, [z + cokme(T - vurus_sn) for T in zamanlar])

    bpy.ops.mesh.primitive_uv_sphere_add(radius=R_BILYE, segments=48, ring_count=24)
    top = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    top.data.materials.append(malzeme("Bilye", (0.92, 0.1, 0.4), rough=0.08, coat=1.0))
    for t, T in enumerate(zamanlar):
        top.location = bilye(T)
        top.keyframe_insert("location", frame=t + 1)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 28
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    for t, T in enumerate(zamanlar):
        k, h = kamera(T)
        co.location = k
        hedef.location = h
        co.keyframe_insert("location", frame=t + 1)
        hedef.keyframe_insert("location", frame=t + 1)
    for o in (co, hedef):
        for f in _fcurveler(o):
            for kp in f.keyframe_points:
                kp.interpolation = "LINEAR"

    # Işık kameraya bağlı: aydınlatma da döngüyle birlikte tekrar eder
    isik = bpy.data.lights.new("Anahtar", "AREA")
    isik.energy = 500
    isik.size = 4
    io = bpy.data.objects.new("Anahtar", isik)
    io.parent = co
    io.location = (-2.5, 2.5, 0.5)
    sc.collection.objects.link(io)
    return sc


def olaylar():
    return [{"kare": round((b * VURUS_SN) * FPS), "tur": "nota", "nota": hz, "uzunluk": d * VURUS_SN}
            for (_, hz, d), b in zip(NOTALAR, BASLANGIC)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/spiral")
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
