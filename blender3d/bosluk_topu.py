"""
3D Shorts #2: "Boşluk Topu" - top iki kez boşluğun yanına düşer, üçüncüde tam içine girer.

8 saniyelik kusursuz döngü, pastel "tofu" görünüm. Gerilim + ödül yapısı:
  0.0 sn  top yukarıdan girer, uzak bir küpe düşer
  2.9 sn  boşluğun çaprazına düşer (ıska)
  4.3 sn  boşluğun öbür çaprazına düşer (ıska)
  5.3 sn  boşluğa girer -> kutlama dalgası
  6.7 sn  boşluğun dibi topu fırlatır, top kadrajdan çıkar -> başa döner

Kullanım (dalga_topu.py ile aynı):
    python3 blender3d/bosluk_topu.py --cikti cikti/bosluk --onizleme --kareler 1,88,160,175
    python3 blender3d/bosluk_topu.py --cikti cikti/bosluk
    python3 blender3d/montaj.py cikti/bosluk --video videolar/3d-02-bosluk-topu.mp4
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
from dalga_topu import _fcurveler  # noqa: E402

FPS = 30
KARE = 240

NX, NY = 13, 27
ARALIK = 0.52
KUP = 0.47
BOSLUK = (6, 9)
R = 0.2               # top yarıçapı
TABAN_Z = -0.55       # boşluğun dibindeki parçanın üst yüzü
YUZEY = 0.0


def tile_xy(i, j):
    return ((i - (NX - 1) / 2) * ARALIK, (j - (NY - 1) / 2) * ARALIK)


GX, GY = tile_xy(*BOSLUK)

# (kare, karo, yükseklik tepe, ses notası Hz)
INISLER = [
    (40, (4, 13), None, 523.25),   # C5
    (88, (7, 10), 2.4, 659.25),     # E5  çapraz ıska
    (128, (5, 8), 1.9, 783.99),    # G5  öbür çapraz ıska
]
GIRIS_KARE = 160
FIRLAT_KARE = 200


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def top_konumu(t):
    """Topun merkezi, kare t (0..KARE)."""
    p1 = tile_xy(*INISLER[0][1])
    bas = (p1[0] - 0.6, p1[1] + 3.2, 3.8)
    duraklar = [(0, bas)]
    for k, karo, _, _ in INISLER:
        x, y = tile_xy(*karo)
        duraklar.append((k, (x, y, YUZEY + R)))
    duraklar.append((GIRIS_KARE, (GX, GY, TABAN_Z + R)))
    tepeler = [0, INISLER[1][2], INISLER[2][2], 1.5]

    if t <= GIRIS_KARE:
        for n in range(len(duraklar) - 1):
            k0, a = duraklar[n]
            k1, b = duraklar[n + 1]
            if k0 <= t <= k1:
                s = (t - k0) / (k1 - k0)
                if n == 0:
                    s2 = 0.75 * s + 0.25 * s * s  # hızlı giriş: ilk saniyede görünür
                    return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s2)
                h = tepeler[n]
                return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s,
                        a[2] + (b[2] - a[2]) * s + 4 * h * s * (1 - s))
    if t <= FIRLAT_KARE:
        return (GX, GY, TABAN_Z + R)
    # fırlatma: taban yükselir, top yukarı uçar ve kadrajdan çıkar
    s = (t - FIRLAT_KARE) / (KARE - FIRLAT_KARE)
    z = TABAN_Z + R + 13.0 * (1 - (1 - s) ** 2)
    return (GX, GY, z)


def taban_z(t):
    if t < FIRLAT_KARE:
        return TABAN_Z
    if t < FIRLAT_KARE + 6:
        return TABAN_Z + (0.0 - TABAN_Z) * smooth(FIRLAT_KARE, FIRLAT_KARE + 6, t)
    return TABAN_Z * smooth(FIRLAT_KARE + 6, KARE - 4, t)


def kup_yuksekligi(i, j, t):
    x, y = tile_xy(i, j)
    h = 0.0
    for k, karo, _, _ in INISLER:
        dt = t - k
        if dt < 0:
            continue
        d = max(abs(i - karo[0]), abs(j - karo[1]))
        a = 0.16 if d == 0 else (0.06 if d == 1 else 0.0)
        h -= a * math.exp(-dt / 9) * math.cos(dt * 0.38)
    dt = t - GIRIS_KARE
    if dt >= 0:
        r = math.hypot(x - GX, y - GY)
        on = r - 0.11 * dt
        h += 0.42 * math.exp(-(on / 0.5) ** 2) * math.exp(-dt / 28)
    return h * (1 - smooth(KARE - 25, KARE - 2, t))


def malzeme_kup():
    m = bpy.data.materials.new("Tofu")
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    b = n.new("ShaderNodeBsdfPrincipled")
    info = n.new("ShaderNodeObjectInfo")
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements
    palet = [(0.36, 0.78, 0.74), (1.0, 0.55, 0.48), (1.0, 0.9, 0.72), (0.7, 0.62, 0.95)]
    e[0].position = 0.0
    e[0].color = (*palet[0], 1)
    e[1].position = 0.75
    e[1].color = (*palet[3], 1)
    for pos, c in [(0.25, palet[1]), (0.5, palet[2])]:
        el = e.new(pos)
        el.color = (*c, 1)
    sep = n.new("ShaderNodeSeparateXYZ")
    mr = n.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.05
    mr.inputs["From Max"].default_value = 0.4
    mr.inputs["To Max"].default_value = 1.0
    l.new(info.outputs["Random"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], b.inputs["Base Color"])
    l.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    l.new(info.outputs["Location"], sep.inputs[0])
    l.new(sep.outputs["Z"], mr.inputs["Value"])
    l.new(mr.outputs["Result"], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Coat Weight"].default_value = 0.3
    l.new(b.outputs[0], out.inputs[0])
    return m


def malzeme_basit(ad, renk, emis=0.0, rough=0.2):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 1.0
    if emis:
        b.inputs["Emission Color"].default_value = (*renk, 1)
        b.inputs["Emission Strength"].default_value = emis
    return m


def z_anim(obj, fn):
    obj.animation_data_create()
    obj.animation_data.action = bpy.data.actions.new(f"A_{obj.name}")
    obj.keyframe_insert("location", index=2, frame=1)
    fc = [f for f in _fcurveler(obj) if f.data_path == "location" and f.array_index == 2][0]
    vals = []
    for t in range(KARE + 1):
        vals += [t + 1, fn(t)]
    fc.keyframe_points.clear()
    fc.keyframe_points.add(KARE + 1)
    fc.keyframe_points.foreach_set("co", vals)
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
    bg.inputs[0].default_value = (0.42, 0.36, 0.75, 1)
    bg.inputs[1].default_value = 0.45
    sc.world = w

    bpy.ops.mesh.primitive_cube_add(size=KUP)
    s = bpy.context.active_object
    for v in s.data.vertices:
        v.co.z = 0.0 if v.co.z > 0 else -2.5
    bev = s.modifiers.new("Pah", "BEVEL")
    bev.width = 0.07
    bev.segments = 4
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    s.data.materials.append(malzeme_kup())
    mesh = s.data
    bpy.data.objects.remove(s)

    kol = bpy.data.collections.new("Zemin")
    sc.collection.children.link(kol)
    random.seed(7)
    for i in range(NX):
        for j in range(NY):
            if (i, j) == BOSLUK:
                continue
            o = bpy.data.objects.new(f"K_{i}_{j}", mesh)
            o.location = (*tile_xy(i, j), 0)
            kol.objects.link(o)
            z_anim(o, lambda t, i=i, j=j: kup_yuksekligi(i, j, t))

    # Boşluğun dibi: hafif parlayan hedef
    taban = bpy.data.objects.new("Taban", mesh.copy())
    taban.data.materials.clear()
    taban.data.materials.append(malzeme_basit("Hedef", (1.0, 0.8, 0.25), emis=9.0, rough=0.4))
    taban.location = (GX, GY, TABAN_Z)
    sc.collection.objects.link(taban)
    z_anim(taban, taban_z)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=48, ring_count=24)
    top = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    top.data.materials.append(malzeme_basit("Top", (0.95, 0.05, 0.2), emis=0.0, rough=0.12))
    inis_kareleri = [k for k, *_ in INISLER] + [GIRIS_KARE]
    for t in range(KARE + 1):
        top.location = top_konumu(t)
        ez = 0.0
        for k in inis_kareleri:
            if abs(t - k) <= 2:
                ez = max(ez, 1 - abs(t - k) / 3)
        top.scale = (1 + 0.22 * ez, 1 + 0.22 * ez, 1 - 0.28 * ez)
        top.keyframe_insert("location", frame=t + 1)
        top.keyframe_insert("scale", frame=t + 1)

    alan = bpy.data.lights.new("Anahtar", "AREA")
    alan.energy = 1100
    alan.size = 3
    alan.color = (1.0, 0.95, 0.9)
    ao = bpy.data.objects.new("Anahtar", alan)
    ao.location = (-4, -3, 9)
    ao.rotation_euler = (math.radians(30), math.radians(-20), 0)
    sc.collection.objects.link(ao)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 32
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.5, -5.6, 5.4)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0, 0.2, 0)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return sc


def olaylar():
    o = [{"kare": k, "tur": "zip", "nota": f} for k, _, _, f in INISLER]
    o.append({"kare": GIRIS_KARE, "tur": "final"})
    o.append({"kare": FIRLAT_KARE, "tur": "firlat"})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/bosluk")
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
