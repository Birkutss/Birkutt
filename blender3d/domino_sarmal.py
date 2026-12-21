"""
3D Shorts #20: "Sonsuz Domino Sarmalı" (hipnotik v2, fikir 20) - cilalı boyalı ahşap dominolar
logaritmik bir sarmal boyunca içe doğru devrilir; kamera dalganın arkasından merkeze dalar ve
sarmal hiç bitmez.

Kusursuz döngü fikri: logaritmik sarmal kendine benzerdir. Sarmal r = R0 * exp(-B * k * DTH)
üzerinde domino k, k+M'nin tam exp(2*pi*B) katı büyüklüğündedir (M = bir turdaki domino sayısı).
Domino k, k*TAU anında devrilmeye başlar. Kamera sabit kalır, bütün dünya (bir boş nesne) zamanla
büyür ve döner: bir döngü (M*TAU sn) sonunda dünya tam exp(2*pi*B) kat büyümüş ve tam bir tur
dönmüştür, yani domino k+M, domino k'nın yerine ve durumuna gelmiş olur. İlk kare = son kare;
sıfırlama, belirip kaybolma yok. Işık yalnızca güneş + dünya ışığı (ölçekten bağımsız gölgelendirme),
zemin düz renk (ölçekten bağımsız).

Kullanım:
    python3 blender3d/domino_sarmal.py --cikti cikti/sarmal --onizleme --kareler 1,90,180,270,361
    python3 blender3d/domino_sarmal.py --cikti cikti/sarmal --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/sarmal --video videolar/3d-20-domino-sarmal.mp4
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from dalga_topu import _fcurveler  # noqa: E402

FPS = 30
M = 60                    # bir turdaki domino sayısı
TAU = 0.2                 # ardışık iki dominonun devrilme başlangıcı arası (sn)
SURE = M * TAU            # 12 sn
KARE = int(round(FPS * SURE))  # 360
DTH = 2 * math.pi / M     # domino başına açı
OLCEK_TUR = 0.72          # bir tur içe gidince boyut çarpanı
B = -math.log(OLCEK_TUR) / (2 * math.pi)
R0 = 1.0

# Domino ölçüleri (R0'daki domino için; diğerleri r/R0 ile ölçeklenir)
H = 0.20
KAL = 0.03
GEN = 0.10

K_MIN, K_MAX = -260, 760

KAMERA = (2.05, 0.10, 1.15)   # dalga cephesi (R0, 0) önde-altta, merkez üstte
HEDEF = (0.40, 0.0, 0.0)
DIYAFRAM = 2.0  # dışta kadraj dışı ... içte piksel altı

# Doygun 5 renklik palet (boyalı, cilalı ahşap)
PALET = [
    (0.95, 0.22, 0.25),   # kırmızı
    (1.00, 0.62, 0.10),   # turuncu
    (0.98, 0.86, 0.20),   # sarı
    (0.15, 0.72, 0.62),   # turkuaz
    (0.30, 0.42, 0.95),   # mavi
]
BANT = 6                  # aynı renkte ardışık domino sayısı (M, BANT*5'in katı olmalı)
assert M % (BANT * len(PALET)) == 0


def konum(k):
    th = -k * DTH
    r = R0 * math.exp(-B * k * DTH)
    return r * math.cos(th), r * math.sin(th), r, th


def yon(k):
    """k'dan k+1'e (devrilme yönü) yatay açı."""
    x0, y0, _, _ = konum(k)
    x1, y1, _, _ = konum(k + 1)
    return math.atan2(y1 - y0, x1 - x0), math.hypot(x1 - x0, y1 - y0)


def yumusak(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# Açılar ölçekten bağımsız: R0'daki domino ile hesapla
_, _ADIM = yon(0)
TEMAS = math.asin(min(0.98, (_ADIM - KAL) / H))
SON = math.acos(min(0.99, KAL / _ADIM))


def devrilme(k, T):
    """Domino k'nın T anındaki eğimi (radyan). Kendine benzer: yalnızca T - k*TAU'ya bağlı."""
    tt = T - k * TAU
    if tt < 0:
        return 0.0
    if tt < TAU:
        s = tt / TAU
        return TEMAS * s * s
    if tt < 2 * TAU:
        s = (tt - TAU) / TAU
        return TEMAS + (SON - TEMAS) * (1 - (1 - s) ** 2)
    return SON


def parlama(k, T):
    tt = T - k * TAU
    if tt < 0:
        return 0.0
    return math.exp(-tt / 0.25)


def dunya(T):
    """Dünya dönüşümü: ölçek ve z dönüşü. T = SURE'de ölçek 1/OLCEK_TUR, dönüş 2*pi."""
    u = T / TAU * DTH
    return math.exp(B * u), u


def malzeme_domino():
    m = bpy.data.materials.new("Domino")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    info = n.new("ShaderNodeObjectInfo")
    # ahşap damarı: hafif dalgalı bant dokusu, rengi koyulaştırır (boyalı ahşap hissi)
    tc = n.new("ShaderNodeTexCoord")
    dalga = n.new("ShaderNodeTexWave")
    dalga.wave_type = "BANDS"
    dalga.inputs["Scale"].default_value = 6.0
    dalga.inputs["Distortion"].default_value = 6.0
    dalga.inputs["Detail"].default_value = 3.0
    l.new(tc.outputs["Object"], dalga.inputs["Vector"])
    karis = n.new("ShaderNodeMix")
    karis.data_type = "RGBA"
    karis.blend_type = "MULTIPLY"
    karis.inputs["Factor"].default_value = 0.18
    l.new(info.outputs["Color"], karis.inputs["A"])
    l.new(dalga.outputs["Color"], karis.inputs["B"])
    l.new(karis.outputs["Result"], b.inputs["Base Color"])
    l.new(info.outputs["Color"], b.inputs["Emission Color"])
    carp = n.new("ShaderNodeMath")
    carp.operation = "MULTIPLY"
    carp.inputs[1].default_value = 3.0
    l.new(info.outputs["Alpha"], carp.inputs[0])
    l.new(carp.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Coat Roughness"].default_value = 0.05
    return m


def malzeme(ad, renk, rough=0.5, coat=0.0):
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


def sahne_kur(carpan, ornek, blur=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE + 1  # KARE+1 yalnızca döngü kontrolü için
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = blur
    sc.render.motion_blur_shutter = 0.4
    sc.render.motion_blur_position = "CENTER"
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.16, 0.13, 0.30, 1)
    bg.inputs[1].default_value = 0.8
    sc.world = w

    kok = bpy.data.objects.new("Kok", None)
    sc.collection.objects.link(kok)

    # Zemin: düz koyu mor (ölçekten bağımsız görünür)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    zemin = bpy.context.active_object
    zemin.data.materials.append(malzeme("Zemin", (0.20, 0.15, 0.36), rough=0.55))

    # Domino şablonu: pivot ön-alt kenarda (yerel x=0), gövde -x tarafında
    bpy.ops.mesh.primitive_cube_add(size=1)
    s = bpy.context.active_object
    s.scale = (KAL, GEN, H)
    bpy.ops.object.transform_apply(scale=True)
    for v in s.data.vertices:
        v.co.x -= KAL / 2
        v.co.z += H / 2
    bev = s.modifiers.new("Pah", "BEVEL")
    bev.width = 0.004
    bev.segments = 3
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    s.data.materials.append(malzeme_domino())
    mesh = s.data
    bpy.data.objects.remove(s)

    zamanlar = [t / FPS for t in range(KARE + 1)]
    for k in range(K_MIN, K_MAX):
        x, y, r, _ = konum(k)
        a, _ = yon(k)
        o = bpy.data.objects.new(f"D_{k}", mesh)
        o.parent = kok
        o.location = (x, y, 0)
        o.scale = (r / R0,) * 3
        o.rotation_euler = (0, 0, a)
        sc.collection.objects.link(o)
        rr, gg, bb = PALET[(k // BANT) % len(PALET)]
        egim = [devrilme(k, T) for T in zamanlar]
        isik = [parlama(k, T) for T in zamanlar]
        sabit_egim = max(egim) - min(egim) < 1e-6
        sabit_isik = max(isik) - min(isik) < 1e-6
        o.color = (rr, gg, bb, isik[0])
        o.rotation_euler[1] = egim[0]
        if not sabit_isik:
            o.keyframe_insert("color", frame=1)
            fc_doldur(o, "color", 3, isik)
        if not sabit_egim:
            o.keyframe_insert("rotation_euler", index=1, frame=1)
            fc_doldur(o, "rotation_euler", 1, egim)

    # Dünyayı büyüt ve döndür (kamera sabit)
    for t, T in enumerate(zamanlar):
        olc, don = dunya(T)
        kok.scale = (olc,) * 3
        kok.rotation_euler = (0, 0, don)
        kok.keyframe_insert("scale", frame=t + 1)
        kok.keyframe_insert("rotation_euler", index=2, frame=t + 1)
    for f in _fcurveler(kok):
        for kp in f.keyframe_points:
            kp.interpolation = "LINEAR"

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 30
    cam.clip_start = 0.01
    cam.clip_end = 500
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    # Dalga cephesi T=0'da (R0, 0). Kamera dışarıda ve yukarıda, cepheye ve merkeze bakar.
    co.location = KAMERA
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = HEDEF
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    # Alan derinliği: odak dalga cephesinde; merkezdeki sıklaşan halkalar yumuşar (moiré yok)
    cam.dof.use_dof = True
    cam.dof.focus_distance = math.dist(KAMERA, (R0, 0.0, 0.05))
    cam.dof.aperture_fstop = DIYAFRAM

    gunes = bpy.data.lights.new("Gunes", "SUN")
    gunes.energy = 3.2
    gunes.angle = math.radians(8)
    go = bpy.data.objects.new("Gunes", gunes)
    go.rotation_euler = (math.radians(38), math.radians(-18), math.radians(35))
    sc.collection.objects.link(go)
    dolgu = bpy.data.lights.new("Dolgu", "SUN")
    dolgu.energy = 0.9
    dolgu.angle = math.radians(40)
    do = bpy.data.objects.new("Dolgu", dolgu)
    do.rotation_euler = (math.radians(55), math.radians(30), math.radians(-150))
    sc.collection.objects.link(do)
    return sc


# Ahşap tıkı perdeleri: pentatonik, döngü boyunca yumuşak bir dalga çizer (melodi değil, doku)
PENTA = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]


def olaylar():
    out = []
    for k in range(M):
        f = PENTA[int(round((len(PENTA) - 1) * (0.5 + 0.5 * math.sin(2 * math.pi * k / M * 3))))]
        out.append({"kare": round((k * TAU + TAU) * FPS) % KARE, "tur": "ahsap", "nota": f,
                    "guc": 0.8 + 0.2 * ((k % 3) == 0)})
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/sarmal")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--blend")
    p.add_argument("--blur-yok", action="store_true")
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    # Kendine benzerlik kontrolü: domino k+M'nin T+SURE'deki dünya konumu, k'nın T'deki konumuna eşit
    for k in (0, 17, 123):
        for T in (0.0, 3.3):
            x0, y0, r0, _ = konum(k)
            x1, y1, r1, _ = konum(k + M)
            s0, d0 = dunya(T)
            s1, d1 = dunya(T + SURE)
            p0 = (s0 * (x0 * math.cos(d0) - y0 * math.sin(d0)), s0 * (x0 * math.sin(d0) + y0 * math.cos(d0)))
            p1 = (s1 * (x1 * math.cos(d1) - y1 * math.sin(d1)), s1 * (x1 * math.sin(d1) + y1 * math.cos(d1)))
            assert abs(p0[0] - p1[0]) < 1e-9 and abs(p0[1] - p1[1]) < 1e-9, (k, T, p0, p1)
            assert abs(s0 * r0 - s1 * r1) < 1e-9
            assert abs(devrilme(k, T) - devrilme(k + M, T + SURE)) < 1e-12
    print(f"[sarmal] döngü assert tamam; TEMAS={math.degrees(TEMAS):.1f} SON={math.degrees(SON):.1f} "
          f"adım={_ADIM:.3f} B={B:.4f}")

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek, blur=not (a.onizleme or a.blur_yok))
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
