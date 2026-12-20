"""
3D Shorts #10: "Top Piyano" (Şarkıyı bil #3) - yukarıdan düşen renkli toplar dev bir piyanonun tuşlarına
çarparak melodiyi çalar; tuş basılır ve parlar, top geriye seker ve kadrajdan çıkar. Hafif kar yağar.

Melodi: Jingle Bells (James Lord Pierpont, 1857, kamu malı) nakarat ilk cümlesi, 14 vuruş, 120 BPM = 7 sn (son akor 2 vuruş: sonuçtan sonra ölü süre yok, sıradaki top akor çalarken düşmeye başlar).
Son nota tek top yerine C-E-G akoru: üç top aynı anda düşer (final).
Her top kendi notasının vuruşundan T_DUS saniye önce kadrajın üstünden girer; döngü kusursuzdur
(olaylar SURE modunda hesaplanır, kar taneleri SURE'de tam bir tur düşer; kamera SURE periyotla hafifçe salınır).

Kullanım:
    python3 blender3d/piyano_toplar.py --cikti cikti/piyano --onizleme --kareler 1,40,120,200
    python3 blender3d/piyano_toplar.py --cikti cikti/piyano
    python3 blender3d/montaj.py cikti/piyano --video videolar/3d-10-piyano-toplar.mp4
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
SURE = 7.0
KARE = int(FPS * SURE)
VURUS_SN = 0.5

# Beyaz tuşlar C5..C6
TUSLAR = ["C5", "D5", "E5", "F5", "G5", "A5", "B5", "C6"]
HZ = {"C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.0, "B5": 987.77,
      "C6": 1046.5}
RENK = {
    "C5": (1.0, 0.25, 0.3), "D5": (1.0, 0.55, 0.15), "E5": (1.0, 0.85, 0.1), "F5": (0.35, 0.85, 0.2),
    "G5": (0.1, 0.8, 0.65), "A5": (0.15, 0.55, 1.0), "B5": (0.5, 0.35, 1.0), "C6": (0.95, 0.3, 0.85),
}
# (vuruş, [notalar], süre vuruş)
MELODI = [
    (0, ["E5"], 1), (1, ["E5"], 1), (2, ["E5"], 2),
    (4, ["E5"], 1), (5, ["E5"], 1), (6, ["E5"], 2),
    (8, ["E5"], 1), (9, ["G5"], 1), (10, ["C5"], 1.5), (11.5, ["D5"], 0.5),
    (12, ["E5", "G5", "C6"], 2),
]

TUS_GEN = 0.46
TUS_ARA = 0.03
TUS_BOY = 2.2
TUS_KAL = 0.28
RT = 0.2
G = 14.0
Z0 = 6.5                  # topun belirdiği yükseklik (kadraj üstü)
Z_TUS = TUS_KAL           # tuş üst yüzü
T_DUS = math.sqrt(2 * (Z0 - Z_TUS - RT) / G)   # ~0.9 sn
T_SEK = 0.4               # çarpmadan sonra sekip küçülerek kaybolma süresi
VZ_SEK = 2.6
VY_SEK = 0.0
Y_CARP = -0.55            # tuşun ön yarısı


def tus_x(ad):
    i = TUSLAR.index(ad)
    return (i - (len(TUSLAR) - 1) / 2) * (TUS_GEN + TUS_ARA)


def toplar():
    """Her top: (ad, vuruş zamanı sn)."""
    out = []
    for b, notalar, _ in MELODI:
        for n in notalar:
            out.append((n, b * VURUS_SN))
    return out


GIZLI = (0.0, -60.0, 60.0)   # kamera arkası


def top_konum(nota, t0, T):
    """t0'da tuşa çarpan topun T anındaki konumu (döngüsel)."""
    x = tus_x(nota)
    for kay in (-SURE, 0.0, SURE):
        dt = T - kay - t0
        if -T_DUS <= dt < 0:
            z = Z_TUS + RT + 0.5 * G * dt * dt
            return (x, Y_CARP, z)
        if 0 <= dt < T_SEK:
            z = Z_TUS + RT + VZ_SEK * dt - 0.5 * G * dt * dt
            y = Y_CARP + VY_SEK * dt
            return (x, y, z)
    return GIZLI


def top_olcek(t0, T):
    for kay in (-SURE, 0.0, SURE):
        dt = T - kay - t0
        if 0 <= dt < T_SEK:
            u = dt / T_SEK
            return max(0.0, 1.0 + 0.35 * math.sin(math.pi * min(u * 2, 1)) - u * u) if u < 1 else 0.0
    return 1.0


def tus_basma(nota, T):
    """Tuşun aşağı dönüş açısı (radyan) ve parlama."""
    aci, par = 0.0, 0.0
    for ad, t0 in toplar():
        if ad != nota:
            continue
        for kay in (-SURE, 0.0, SURE):
            dt = T - kay - t0
            if dt >= 0:
                aci = max(aci, math.radians(4.5) * math.exp(-dt / 0.09) * (1 if dt > 0.02 else dt / 0.02))
                par = max(par, math.exp(-dt / 0.4))
    return aci, par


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


def malzeme_tus():
    """Tuş: beyaz gövde, Object Color ile renkli parlama (alfa = parlama)."""
    m = bpy.data.materials.new("Tus")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    info = n.new("ShaderNodeObjectInfo")
    karis = n.new("ShaderNodeMix")
    karis.data_type = "RGBA"
    karis.inputs["A"].default_value = (0.97, 0.95, 1.0, 1)
    l.new(info.outputs["Alpha"], karis.inputs["Factor"])
    l.new(info.outputs["Color"], karis.inputs["B"])
    l.new(karis.outputs["Result"], b.inputs["Base Color"])
    carp = n.new("ShaderNodeMath")
    carp.operation = "MULTIPLY"
    carp.inputs[1].default_value = 6.0
    l.new(info.outputs["Alpha"], carp.inputs[0])
    l.new(info.outputs["Color"], b.inputs["Emission Color"])
    l.new(carp.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.7
    return m


def fc_doldur(obj, yol, indeks, degerler, sabit=False):
    fc = [f for f in _fcurveler(obj) if f.data_path == yol and f.array_index == indeks][0]
    v = []
    for t, d in enumerate(degerler):
        v += [t + 1, d]
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(degerler))
    fc.keyframe_points.foreach_set("co", v)
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT" if sabit else "LINEAR"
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
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.03, 0.04, 0.16, 1)
    bg.inputs[1].default_value = 0.6
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]

    # Piyano gövdesi
    gen = len(TUSLAR) * (TUS_GEN + TUS_ARA) + 0.5
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.15, -0.35))
    govde = bpy.context.active_object
    govde.scale = (gen, TUS_BOY + 0.9, 0.7)
    bev = govde.modifiers.new("Pah", "BEVEL")
    bev.width = 0.08
    bev.segments = 4
    govde.data.materials.append(malzeme("Govde", (0.85, 0.05, 0.25), rough=0.25, coat=0.9))
    # Arka panel (toplar arkasına düşer, görünmez olur)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, TUS_BOY / 2 + 0.55, 0.35))
    arka = bpy.context.active_object
    arka.scale = (gen, 0.35, 0.9)
    bev = arka.modifiers.new("Pah", "BEVEL")
    bev.width = 0.08
    bev.segments = 4
    arka.data.materials.append(govde.data.materials[0])
    # Zemin
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -0.7))
    zemin = bpy.context.active_object
    zemin.data.materials.append(malzeme("Zemin", (0.05, 0.06, 0.2), rough=0.6, coat=0.0))

    # Beyaz tuşlar (pivot arka kenarda)
    mt = malzeme_tus()
    bpy.ops.mesh.primitive_cube_add(size=1)
    s = bpy.context.active_object
    s.scale = (TUS_GEN, TUS_BOY, TUS_KAL)
    bpy.ops.object.transform_apply(scale=True)
    for v in s.data.vertices:
        v.co.y -= TUS_BOY / 2     # gövde pivotun önünde (-y)
        v.co.z += TUS_KAL / 2
    bev = s.modifiers.new("Pah", "BEVEL")
    bev.width = 0.04
    bev.segments = 3
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    s.data.materials.append(mt)
    tus_mesh = s.data
    bpy.data.objects.remove(s)
    for ad in TUSLAR:
        o = bpy.data.objects.new(f"Tus_{ad}", tus_mesh)
        o.location = (tus_x(ad), TUS_BOY / 2, 0.0)
        sc.collection.objects.link(o)
        o.color = (*RENK[ad], 0)
        o.keyframe_insert("color", frame=1)
        o.keyframe_insert("rotation_euler", index=0, frame=1)
        degerler = [tus_basma(ad, T) for T in zamanlar]
        fc_doldur(o, "rotation_euler", 0, [-a for a, _ in degerler])
        fc_doldur(o, "color", 3, [p for _, p in degerler])
    # Siyah tuşlar (süs)
    siyah = malzeme("Siyah", (0.12, 0.08, 0.2), rough=0.25, coat=0.9)
    for i in (0, 1, 3, 4, 5):
        x = (tus_x(TUSLAR[i]) + tus_x(TUSLAR[i + 1])) / 2
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, TUS_BOY * 0.2, TUS_KAL + 0.1))
        k = bpy.context.active_object
        k.scale = (TUS_GEN * 0.55, TUS_BOY * 0.6, 0.2)
        bev = k.modifiers.new("Pah", "BEVEL")
        bev.width = 0.03
        bev.segments = 3
        k.data.materials.append(siyah)

    # Toplar
    for i, (nota, t0) in enumerate(toplar()):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=RT, segments=40, ring_count=20)
        top = bpy.context.active_object
        top.name = f"Top_{i}"
        bpy.ops.object.shade_smooth()
        top.data.materials.append(malzeme(f"Top_{i}", RENK[nota], rough=0.08, coat=1.0, emis=0.6))
        top.keyframe_insert("location", frame=1)
        top.keyframe_insert("scale", frame=1)
        ol = [top_olcek(t0, T) for T in zamanlar]
        for j in range(3):
            fc_doldur(top, "scale", j, ol)
        konumlar = [top_konum(nota, t0, T) for T in zamanlar]
        for j in range(3):
            fc_doldur(top, "location", j, [p[j] for p in konumlar])

    # Kar: SURE'de tam bir tur düşen küçük küreler
    rnd = random.Random(7)
    kar_m = malzeme("Kar", (1.0, 1.0, 1.0), rough=0.5, coat=0.0, emis=0.6)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.035, subdivisions=2)
    km = bpy.context.active_object.data
    bpy.data.objects.remove(bpy.context.active_object)
    km.materials.append(kar_m)
    ZK0, ZK1 = -0.6, 7.5
    for i in range(90):
        x = rnd.uniform(-3.2, 3.2)
        y = rnd.uniform(-2.5, 3.5)
        faz = rnd.random()
        tur = rnd.choice((1, 1, 2))   # SURE'de 1 ya da 2 tur: döngü korunur
        o = bpy.data.objects.new(f"Kar_{i}", km)
        sc.collection.objects.link(o)
        o.keyframe_insert("location", frame=1)
        zs, xs = [], []
        for T in zamanlar:
            u = (faz + tur * T / SURE) % 1.0
            zs.append(ZK1 - (ZK1 - ZK0) * u)
            xs.append(x + 0.12 * math.sin(2 * math.pi * (T / SURE * tur + faz)))
        fc_doldur(o, "location", 2, zs)
        fc_doldur(o, "location", 0, xs)
        fc_doldur(o, "location", 1, [y] * len(zamanlar))

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 24
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -4.6, 5.2)
    sc.collection.objects.link(co)
    sc.camera = co
    # hafif kamera salınımı (döngü periyodunda): sahne canlı dursun
    co.keyframe_insert("location", frame=1)
    fc_doldur(co, "location", 0, [0.35 * math.sin(2 * math.pi * T / SURE) for T in zamanlar])
    fc_doldur(co, "location", 1, [-4.6] * len(zamanlar))
    fc_doldur(co, "location", 2, [5.2 + 0.12 * math.sin(4 * math.pi * T / SURE) for T in zamanlar])
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.6, 1.75)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    isik = bpy.data.lights.new("Anahtar", "AREA")
    isik.energy = 900
    isik.size = 6
    io = bpy.data.objects.new("Anahtar", isik)
    io.location = (-3.0, -4.5, 6.5)
    io.rotation_euler = (math.radians(40), math.radians(-20), 0)
    sc.collection.objects.link(io)
    ust = bpy.data.lights.new("Ust", "SUN")
    ust.energy = 1.5
    ust.angle = math.radians(20)
    uo = bpy.data.objects.new("Ust", ust)
    uo.rotation_euler = (math.radians(20), math.radians(15), 0)
    sc.collection.objects.link(uo)
    return sc


def olaylar():
    o = []
    for b, notalar, d in MELODI:
        k = round(b * VURUS_SN * FPS)
        for n in notalar:
            o.append({"kare": k, "tur": "nota", "nota": HZ[n], "uzunluk": d * VURUS_SN})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/piyano")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    if a.render_yok:
        return
    kareler = range(1, KARE + 1)
    if a.kareler:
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
