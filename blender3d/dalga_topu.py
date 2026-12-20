"""
3D Shorts: "Dalga Topu" - kusursuz döngülü, tatmin edici (satisfying) animasyon.

Blender'ı Python modülü olarak kullanır (pip install bpy).
Sahneyi tamamen kodla kurar, kareleri Cycles (CPU) ile render eder.

Kullanım:
    python3 blender3d/dalga_topu.py --cikti cikti/dalga --onizleme   # hızlı düşük çözünürlük
    python3 blender3d/dalga_topu.py --cikti cikti/dalga              # 1080x1920 final
    python3 blender3d/dalga_topu.py --blend cikti/dalga.blend --render-yok  # sadece .blend kaydet

Ardından: python3 blender3d/montaj.py cikti/dalga
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

FPS = 30
SURE_SN = 12
KARE = FPS * SURE_SN  # 360 kare, son kare = ilk kare (döngü)

# Izgara
NX, NY = 19, 34
ARALIK = 0.42
KUP = 0.36

# Topun düştüğü noktalar (ızgara koordinatı, metre) - döngü kapanır
DARBELER = [(-1.2, 2.4), (1.4, -0.6), (-0.9, -3.0), (1.0, 3.4)]
DARBE_ARALIGI = KARE // len(DARBELER)  # 90 kare
ZIPLAMA_YUKSEKLIGI = 3.2

# Dalga parametreleri
HIZ = 0.075        # metre / kare
GENISLIK = 0.55
GENLIK = 0.9
SONUM = 55.0       # kare


def darbe_kareleri():
    return [i * DARBE_ARALIGI for i in range(len(DARBELER))]


def yukseklik(x, y, t):
    """Kare t'de (x,y) konumundaki küpün yüksekliği. Döngü için önceki turu da toplar."""
    h = 0.0
    for (dx, dy), t0 in zip(DARBELER, darbe_kareleri()):
        for tur in (0, -KARE):
            dt = t - (t0 + tur)
            if dt < 0 or dt > KARE:
                continue
            r = math.hypot(x - dx, y - dy)
            on = r - HIZ * dt
            halka = math.exp(-(on / GENISLIK) ** 2)
            ikinci = 0.45 * math.exp(-((on + 0.9) / GENISLIK) ** 2)
            h += GENLIK * (halka - ikinci) * math.exp(-dt / SONUM)
    return h


def top_konumu(t):
    t = t % KARE
    i = int(t // DARBE_ARALIGI)
    s = (t - i * DARBE_ARALIGI) / DARBE_ARALIGI
    a = DARBELER[i]
    b = DARBELER[(i + 1) % len(DARBELER)]
    x = a[0] + (b[0] - a[0]) * s
    y = a[1] + (b[1] - a[1]) * s
    z = 0.22 + ZIPLAMA_YUKSEKLIGI * 4 * s * (1 - s)
    return x, y, z


def temizle():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def malzeme_kup():
    m = bpy.data.materials.new("KupMalzeme")
    m.use_nodes = True
    nt = m.node_tree
    n = nt.nodes
    l = nt.links
    n.clear()
    cikis = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bilgi = n.new("ShaderNodeObjectInfo")
    ayir = n.new("ShaderNodeSeparateXYZ")
    harita = n.new("ShaderNodeMapRange")
    harita.inputs["From Min"].default_value = -0.05
    harita.inputs["From Max"].default_value = 0.75
    rampa = n.new("ShaderNodeValToRGB")
    e = rampa.color_ramp.elements
    e[0].position = 0.0
    e[0].color = (0.035, 0.02, 0.16, 1)
    e[1].position = 1.0
    e[1].color = (1.0, 0.85, 0.35, 1)
    for pos, renk in [(0.25, (0.05, 0.25, 0.9, 1)), (0.55, (0.1, 0.9, 0.8, 1)), (0.78, (1.0, 0.2, 0.6, 1))]:
        el = e.new(pos)
        el.color = renk
    parlama = n.new("ShaderNodeMath")
    parlama.operation = "POWER"
    parlama.inputs[1].default_value = 2.0
    carp = n.new("ShaderNodeMath")
    carp.operation = "MULTIPLY"
    carp.inputs[1].default_value = 6.0

    l.new(bilgi.outputs["Location"], ayir.inputs[0])
    l.new(ayir.outputs["Z"], harita.inputs["Value"])
    l.new(harita.outputs["Result"], rampa.inputs["Fac"])
    l.new(rampa.outputs["Color"], bsdf.inputs["Base Color"])
    l.new(rampa.outputs["Color"], bsdf.inputs["Emission Color"])
    l.new(harita.outputs["Result"], parlama.inputs[0])
    l.new(parlama.outputs[0], carp.inputs[0])
    l.new(carp.outputs[0], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Roughness"].default_value = 0.35
    l.new(bsdf.outputs[0], cikis.inputs[0])
    return m


def malzeme_top():
    m = bpy.data.materials.new("TopMalzeme")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.95, 0.85, 1)
    bsdf.inputs["Emission Strength"].default_value = 12.0
    return m


def kup_animasyonu(obj, x, y):
    obj.animation_data_create()
    act = bpy.data.actions.new(f"A_{obj.name}")
    obj.animation_data.action = act
    # Blender 4.4+ katmanlı action: fcurve'ü keyframe_insert ile açıp sonra toplu dolduruyoruz
    obj.location.z = 0.0
    obj.keyframe_insert("location", index=2, frame=1)
    fc = None
    for f in _fcurveler(obj):
        if f.data_path == "location" and f.array_index == 2:
            fc = f
    vals = []
    for t in range(KARE + 1):
        vals += [t + 1, yukseklik(x, y, t)]
    fc.keyframe_points.clear()
    fc.keyframe_points.add(KARE + 1)
    fc.keyframe_points.foreach_set("co", vals)
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
    fc.update()


def _fcurveler(obj):
    act = obj.animation_data.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def sahne_kur(cozunurluk_carpani=1.0, ornek=32):
    temizle()
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = KARE  # 361. kare = 1. kare, döngü için dahil etmiyoruz
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.use_adaptive_sampling = True
    sc.render.use_persistent_data = True
    sc.render.resolution_x = int(1080 * cozunurluk_carpani)
    sc.render.resolution_y = int(1920 * cozunurluk_carpani)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    dunya = bpy.data.worlds.new("Dunya")
    dunya.use_nodes = True
    dunya.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.003, 0.015, 1)
    sc.world = dunya

    # Küp ızgarası: tek mesh paylaşılır
    bpy.ops.mesh.primitive_cube_add(size=KUP)
    sablon = bpy.context.active_object
    # sütun: üst yüz z=0'da, aşağı 1.5 m uzanır
    for v in sablon.data.vertices:
        if v.co.z < 0:
            v.co.z = -1.5
        else:
            v.co.z = 0.0
    bev = sablon.modifiers.new("Pah", "BEVEL")
    bev.width = 0.03
    bev.segments = 3
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    sablon.data.materials.append(malzeme_kup())
    mesh = sablon.data
    bpy.data.objects.remove(sablon)

    kol = bpy.data.collections.new("Izgara")
    sc.collection.children.link(kol)
    for i in range(NX):
        for j in range(NY):
            x = (i - (NX - 1) / 2) * ARALIK
            y = (j - (NY - 1) / 2) * ARALIK
            o = bpy.data.objects.new(f"K_{i}_{j}", mesh)
            o.location = (x, y, 0)
            kol.objects.link(o)
            kup_animasyonu(o, x, y)

    # Top
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, segments=48, ring_count=24)
    top = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    top.data.materials.append(malzeme_top())
    for t in range(KARE + 1):
        top.location = top_konumu(t)
        # darbe anında hafif ezilme
        faz = (t % DARBE_ARALIGI) / DARBE_ARALIGI
        ez = max(0.0, 1 - min(faz, 1 - faz) * 12)
        top.scale = (1 + 0.25 * ez, 1 + 0.25 * ez, 1 - 0.3 * ez)
        top.keyframe_insert("location", frame=t + 1)
        top.keyframe_insert("scale", frame=t + 1)
    isik = bpy.data.lights.new("TopIsik", "POINT")
    isik.energy = 120
    isik.color = (1.0, 0.9, 0.75)
    isik.shadow_soft_size = 0.2
    io = bpy.data.objects.new("TopIsik", isik)
    sc.collection.objects.link(io)
    io.parent = top

    # Ana ışık
    alan = bpy.data.lights.new("Alan", "AREA")
    alan.energy = 400
    alan.size = 6
    alan.color = (0.6, 0.7, 1.0)
    ao = bpy.data.objects.new("Alan", alan)
    ao.location = (-3, -4, 7)
    ao.rotation_euler = (math.radians(35), 0, math.radians(-35))
    sc.collection.objects.link(ao)

    # Kamera: döngüye uyumlu hafif salınım
    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 30
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = 2.8
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    sc.collection.objects.link(hedef)
    cam.dof.focus_object = hedef
    iz = co.constraints.new("TRACK_TO")
    iz.target = hedef
    iz.track_axis = "TRACK_NEGATIVE_Z"
    iz.up_axis = "UP_Y"
    for t in range(0, KARE + 1, 6):
        a = 2 * math.pi * t / KARE
        co.location = (1.0 + 0.6 * math.sin(a), -5.2, 10.5 + 0.3 * math.cos(a))
        co.keyframe_insert("location", frame=t + 1)
    hedef.location = (0, 1.6, 0)
    return sc


def darbe_bilgisi(yol):
    """Ses senkronu için darbe anlarını kaydet."""
    with open(yol, "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "darbeler": darbe_kareleri()}, f)


def main():
    argv = gpu_ayar.argv()
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/dalga")
    p.add_argument("--onizleme", action="store_true", help="1/4 çözünürlük, az örnek")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.5, help="1080x1920 çarpanı; montaj 1080x1920'ye büyütür")
    p.add_argument("--blend", help=".blend dosyası olarak da kaydet")
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler", help="ör. 1-60 veya 1,90,180")
    a = p.parse_args(argv)

    carpan = 0.25 if a.onizleme else a.carpan
    ornek = 8 if a.onizleme else a.ornek
    sc = sahne_kur(carpan, ornek)
    os.makedirs(a.cikti, exist_ok=True)
    darbe_bilgisi(os.path.join(a.cikti, "darbeler.json"))
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.render_yok:
        return

    kareler = range(sc.frame_start, sc.frame_end + 1)
    if a.kareler:
        if "-" in a.kareler:
            b, s = a.kareler.split("-")
            kareler = range(int(b), int(s) + 1)
        else:
            kareler = [int(k) for k in a.kareler.split(",")]
    for k in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue  # kaldığı yerden devam
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{sc.frame_end}]", flush=True)


if __name__ == "__main__":
    main()
