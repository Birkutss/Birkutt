"""
3D Shorts #8: "Domino Melodi" (Şarkıyı bil #2) - halka şeklinde dizilmiş dominolar düşerken bir melodi çalar.

Melodi: Für Elise (Beethoven, kamu malı beste) açılış cümlesi, 32 onaltılık = 8 sn.
Her domino bir nota: domino k, notası çaldığı anda devrilmeye başlar ve tam bir sonraki notanın
anında sıradakine çarpar. Bu yüzden dominolar arası boşluk, notalar arası süreyle orantılı:
ritim gözle görülür.
Halka kapalı: dalga 8 saniyede bir tur atar. Devrilen dominolar ~4,6 sn sonra kendiliğinden
ayağa kalkar ve dalga onlara geri döndüğünde yeniden dikilmiş olur: kusursuz döngü.

Kullanım:
    python3 blender3d/domino_melodi.py --cikti cikti/domino --onizleme --kareler 1,40,120,200
    python3 blender3d/domino_melodi.py --cikti cikti/domino
    python3 blender3d/montaj.py cikti/domino --video videolar/3d-08-domino-melodi.mp4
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
SURE = 8.0
KARE = int(FPS * SURE)   # 240
BIRIM = 32               # onaltılık sayısı
BIRIM_SN = SURE / BIRIM  # 0.25 sn

HZ = {"A4": 440.0, "B4": 493.88, "C5": 523.25, "D5": 587.33, "D#5": 622.25, "E5": 659.25,
      "C4": 261.63, "E4": 329.63, "G#4": 415.30}
# (nota, süre birim). Son A uzun: cümle başa sarıp yeniden başlar (eserin kendisi de böyle tekrarlar).
NOTALAR = [
    ("E5", 1), ("D#5", 1), ("E5", 1), ("D#5", 1), ("E5", 1), ("B4", 1), ("D5", 1), ("C5", 1),
    ("A4", 2), ("C4", 1), ("E4", 1), ("A4", 1),
    ("B4", 2), ("E4", 1), ("G#4", 1), ("B4", 1),
    ("C5", 2), ("E4", 1),
    ("E5", 1), ("D#5", 1), ("E5", 1), ("D#5", 1), ("E5", 1), ("B4", 1), ("D5", 1), ("C5", 1),
    ("A4", 3),
]
assert sum(n[1] for n in NOTALAR) == BIRIM, sum(n[1] for n in NOTALAR)
N = len(NOTALAR)

# Perdeye göre doygun pastel renkler (pes = sıcak, tiz = soğuk)
RENK = {
    "C4": (1.0, 0.12, 0.15), "E4": (1.0, 0.35, 0.05), "G#4": (1.0, 0.65, 0.02),
    "A4": (1.0, 0.88, 0.05), "B4": (0.3, 0.85, 0.12), "C5": (0.05, 0.8, 0.55),
    "D5": (0.05, 0.55, 1.0), "D#5": (0.3, 0.3, 1.0), "E5": (0.75, 0.2, 1.0),
}

H = 1.0          # domino yüksekliği
KAL = 0.10       # kalınlık
GEN = 0.5        # genişlik
ADIM = 0.27      # bir birimlik boşluk (ön yüzden ön yüze)
CEVRE = ADIM * BIRIM
R = CEVRE / (2 * math.pi)  # ~1.375
KALKIS_SONRA = 4.6   # devrildikten kaç sn sonra kalkmaya başlar
KALKIS_SURE = 0.8

BAS = []
_b = 0
for _n in NOTALAR:
    BAS.append(_b)
    _b += _n[1]


def t_nota(k):
    return BAS[k % N] * BIRIM_SN + SURE * (k // N)


def bosluk(k):
    return NOTALAR[k % N][1] * ADIM


def aci_konum(k):
    """Dominonun ön (devrilme) kenarının halka üzerindeki açısı."""
    return 2 * math.pi * BAS[k] / BIRIM


def temas_acisi(k):
    return math.asin(min(0.98, (bosluk(k) - KAL) / H))


def son_aci(k):
    return math.acos(min(0.99, KAL / bosluk(k)))


def yumusak(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def devrilme(k, T):
    """Domino k'nın T anındaki eğim açısı (radyan, 0 = dik). T: 0..8, döngüsel."""
    t0 = t_nota(k)
    t1 = t0 + NOTALAR[k][1] * BIRIM_SN           # sıradakine çarptığı an
    t2 = t1 + NOTALAR[(k + 1) % N][1] * BIRIM_SN  # sıradaki de dayandığında
    th1, th2 = temas_acisi(k), son_aci(k)
    best = 0.0
    for kay in (-SURE, 0.0, SURE):  # döngü: önceki/sonraki turdaki olayları da hesaba kat
        tt = T - kay
        if tt < t0:
            a = 0.0
        elif tt < t1:
            s = (tt - t0) / (t1 - t0)
            a = th1 * s * s  # yerçekimiyle hızlanan devrilme
        elif tt < t2:
            s = (tt - t1) / (t2 - t1)
            a = th1 + (th2 - th1) * (1 - (1 - s) ** 2)
        else:
            a = th2
        # kalkış
        k0 = t0 + KALKIS_SONRA
        if tt > k0:
            a *= 1 - yumusak((tt - k0) / KALKIS_SURE)
        if tt >= t0 and tt < k0 + KALKIS_SURE:
            best = max(best, a)
    return best


def parlama(k, T):
    best = 0.0
    for kay in (-SURE, 0.0, SURE):
        dt = T - kay - t_nota(k)
        if dt >= 0:
            best = max(best, math.exp(-dt / 0.35))
    return best


def kalkis_isigi(k, T):
    """Kalkarken hafif yumuşak parıltı."""
    best = 0.0
    for kay in (-SURE, 0.0, SURE):
        dt = T - kay - (t_nota(k) + KALKIS_SONRA)
        if 0 <= dt <= KALKIS_SURE:
            best = max(best, 0.35 * math.sin(math.pi * dt / KALKIS_SURE))
    return best


def kamera(T):
    """Dalga cephesini önden izleyen, 8 sn'de bir tam tur dönen kamera."""
    a = 2 * math.pi * T / SURE + math.radians(-35)
    uz = 3.7
    konum = (uz * math.cos(a), uz * math.sin(a), 3.8)
    hedef = (0.15 * math.cos(a), 0.15 * math.sin(a), 0.15)
    return konum, hedef


def malzeme_domino():
    m = bpy.data.materials.new("Domino")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    info = n.new("ShaderNodeObjectInfo")
    carp = n.new("ShaderNodeMath")
    carp.operation = "MULTIPLY"
    carp.inputs[1].default_value = 5.0
    l.new(info.outputs["Color"], b.inputs["Base Color"])
    l.new(info.outputs["Color"], b.inputs["Emission Color"])
    l.new(info.outputs["Alpha"], carp.inputs[0])
    l.new(carp.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.3
    b.inputs["Coat Weight"].default_value = 0.6
    return m


def malzeme(ad, renk, rough=0.4, coat=0.3):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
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
    bg.inputs[0].default_value = (0.22, 0.17, 0.42, 1)
    bg.inputs[1].default_value = 0.6
    sc.world = w

    # Zemin: yumuşak pastel disk + halka yolu
    bpy.ops.mesh.primitive_cylinder_add(radius=6, depth=0.2, vertices=128, location=(0, 0, -0.1))
    zemin = bpy.context.active_object
    zemin.data.materials.append(malzeme("Zemin", (0.36, 0.28, 0.62), rough=0.6, coat=0.0))
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=0.33, major_segments=160,
                                     minor_segments=16, location=(0, 0, -0.27))
    yol = bpy.context.active_object
    yol.scale = (1, 1, 0.9)
    bpy.ops.object.shade_smooth()
    yol.data.materials.append(malzeme("Yol", (0.92, 0.9, 1.0), rough=0.35, coat=0.4))
    # Orta: ses dalgası gibi nabız atan küçük kubbe yok; sade bir disk
    bpy.ops.mesh.primitive_cylinder_add(radius=0.75, depth=0.12, vertices=96, location=(0, 0, 0.06))
    orta = bpy.context.active_object
    bev = orta.modifiers.new("Pah", "BEVEL")
    bev.width = 0.05
    bev.segments = 4
    bpy.ops.object.shade_smooth()
    orta.data.materials.append(malzeme("Orta", (1.0, 0.5, 0.72), rough=0.3, coat=0.6))

    # Domino şablonu: pivot ön-alt kenarda (devrilme ekseni)
    bpy.ops.mesh.primitive_cube_add(size=1)
    s = bpy.context.active_object
    s.scale = (KAL, GEN, H)
    bpy.ops.object.transform_apply(scale=True)
    for v in s.data.vertices:
        v.co.x -= KAL / 2   # ön yüz x=0'da, gövde geride (-x)
        v.co.z += H / 2
    bev = s.modifiers.new("Pah", "BEVEL")
    bev.width = 0.025
    bev.segments = 3
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    s.data.materials.append(malzeme_domino())
    mesh = s.data
    bpy.data.objects.remove(s)

    zamanlar = [t / FPS for t in range(KARE + 1)]
    for k, (ad, _) in enumerate(NOTALAR):
        a = aci_konum(k)
        # domino halkaya teğet bakar; ön yüzü dalganın gittiği yöne (+açı yönü)
        o = bpy.data.objects.new(f"D_{k}", mesh)
        o.location = (R * math.cos(a), R * math.sin(a), 0)
        o.rotation_euler = (0, 0, a + math.pi / 2)  # yerel +x = teğet (ilerleme yönü)
        sc.collection.objects.link(o)
        r, g, b = RENK[ad]
        o.color = (r, g, b, 0)
        o.keyframe_insert("color", frame=1)
        o.keyframe_insert("rotation_euler", index=1, frame=1)
        fc_doldur(o, "color", 3, [min(1.0, parlama(k, T) + kalkis_isigi(k, T)) for T in zamanlar])
        fc_doldur(o, "rotation_euler", 1, [devrilme(k, T) for T in zamanlar])

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 27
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
        kk, hh = kamera(T)
        co.location = kk
        hedef.location = hh
        co.keyframe_insert("location", frame=t + 1)
        hedef.keyframe_insert("location", frame=t + 1)
    for o in (co, hedef):
        for f in _fcurveler(o):
            for kp in f.keyframe_points:
                kp.interpolation = "LINEAR"

    isik = bpy.data.lights.new("Anahtar", "AREA")
    isik.energy = 420
    isik.size = 5
    io = bpy.data.objects.new("Anahtar", isik)
    io.parent = co
    io.location = (-2.5, 2.5, 0.5)
    sc.collection.objects.link(io)
    ust = bpy.data.lights.new("Ust", "SUN")
    ust.energy = 1.6
    ust.angle = math.radians(25)
    uo = bpy.data.objects.new("Ust", ust)
    uo.rotation_euler = (math.radians(20), math.radians(10), 0)
    sc.collection.objects.link(uo)
    return sc


def olaylar():
    return [{"kare": round(t_nota(k) * FPS), "tur": "nota", "nota": HZ[ad],
             "uzunluk": d * BIRIM_SN * 1.6}
            for k, (ad, d) in enumerate(NOTALAR)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/domino")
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
