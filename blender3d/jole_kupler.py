"""
3D Shorts #4: "Jöle Küpler" - üç jöle küp tepsiye oturur, dördüncüsü gözden büyüktür ama sıkışıp sığar.

8 sn kusursuz döngü: bant dolu tepsiyi kadrajdan çıkarır, boş tepsi aynı yere gelir.
  0.7 sn  nane küp düşer, esner
  2.0 sn  şeftali küp
  3.3 sn  lavanta küp
  4.7 sn  büyük pembe küp duvarların üstüne düşer -> sıkışarak gözün içine kayar -> sallanıp oturur
  6.2 sn  bant kayar, yeni boş tepsi gelir

Kullanım:
    python3 blender3d/jole_kupler.py --cikti cikti/jole --onizleme --kareler 1,25,145,152,160,175,215,241
    python3 blender3d/jole_kupler.py --cikti cikti/jole
    python3 blender3d/montaj.py cikti/jole --video videolar/3d-04-jole-kupler.mp4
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

GOZ = 1.0          # göz iç genişliği
DUVAR = 0.14
DUVAR_Y = 0.55     # duvar yüksekliği (tepsi tabanından)
TABAN = 0.12       # tepsi taban kalınlığı
KUP = 0.9
P = 3.4            # tepsiler arası mesafe (bant periyodu)
BANT_BAS, BANT_SON = 186, 232

ADIM = GOZ + DUVAR
GOZLER = [(-ADIM / 2, -ADIM / 2), (ADIM / 2, -ADIM / 2), (-ADIM / 2, ADIM / 2), (ADIM / 2, ADIM / 2)]
# (iniş karesi, göz, renk, büyük mü)
KUPLER = [
    (22, 2, (0.45, 0.88, 0.72), False),   # nane
    (60, 3, (1.0, 0.68, 0.48), False),    # şeftali
    (99, 1, (0.68, 0.58, 0.98), False),   # lavanta
    (141, 0, (1.0, 0.25, 0.55), True),    # büyük pembe
]
DUSUS = 14            # düşüş süresi (kare)
BUYUK = 1.24          # büyük küpün başlangıç ölçeği
SIKISMA = 22          # büyük küpün göze kayma süresi (kare)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bant(t):
    """Bandın kayma miktarı (y ekseninde, kameraya doğru negatif)."""
    return -P * smooth(BANT_BAS, BANT_SON, t)


def sallanma(dt, genlik, sonum=9.0, w=0.55):
    if dt < 0:
        return 0.0
    return genlik * math.exp(-dt / sonum) * math.cos(w * dt)


def kup_durum(k, t):
    """(x, y, z_taban, sx, sy, sz) - tepsi koordinatında (bant hariç). t = 0..KARE"""
    inis, goz, _, buyuk = KUPLER[k]
    gx, gy = GOZLER[goz]
    taban_z = TABAN
    if t < inis - DUSUS:
        return gx, gy, 9.0, 1, 1, 1  # kadraj dışında
    if t < inis:
        s = (t - (inis - DUSUS)) / DUSUS
        hedef = TABAN + DUVAR_Y if buyuk else taban_z
        z = 7.0 + (hedef - 7.0) * s * s
        o = BUYUK if buyuk else 1.0
        return gx, gy, z, o, o, o * (1 + 0.15 * s)  # düşerken hafif uzar
    dt = t - inis
    if not buyuk:
        sz = 1 - sallanma(dt, 0.38)
        sxy = 1 / math.sqrt(sz)
        return gx, gy, taban_z, sxy, sxy, sz
    # büyük küp: önce duvarların üstünde ezilir, sonra sıkışarak içeri kayar
    if dt < 6:
        ez = math.sin(math.pi * dt / 6) * 0.25
        return gx, gy, TABAN + DUVAR_Y, BUYUK * (1 + ez * 0.6), BUYUK * (1 + ez * 0.6), BUYUK * (1 - ez)
    if dt < 6 + SIKISMA:
        s = smooth(6, 6 + SIKISMA, dt)
        sxy = BUYUK + (1.0 - BUYUK) * s
        sz = BUYUK + 0.55 * math.sin(math.pi * s) + (1.0 - BUYUK) * s
        z = TABAN + DUVAR_Y * (1 - s)
        return gx, gy, z, sxy, sxy, sz
    d2 = dt - 6 - SIKISMA
    sz = 1 + sallanma(d2, 0.3, sonum=10, w=0.6)
    sxy = 1 / math.sqrt(sz)
    return gx, gy, taban_z, sxy, sxy, sz


def malzeme(ad, renk, jole=False, rough=0.5):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    if jole:
        b.inputs["Roughness"].default_value = 0.12
        b.inputs["Transmission Weight"].default_value = 0.55
        b.inputs["IOR"].default_value = 1.33
        b.inputs["Coat Weight"].default_value = 1.0
        b.inputs["Emission Color"].default_value = (*renk, 1)
        b.inputs["Emission Strength"].default_value = 0.15
    return m


def kutu(ad, boyut, konum, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=konum)
    o = bpy.context.active_object
    o.name = ad
    o.scale = boyut
    bpy.ops.object.transform_apply(scale=True)
    bev = o.modifiers.new("Pah", "BEVEL")
    bev.width = min(boyut) * 0.3
    bev.segments = 3
    o.data.materials.append(mat)
    return o


def tepsi(ad, mat):
    """Tepsiyi tek nesne olarak kurar (taban + duvarlar), merkezi orijinde."""
    dis = 2 * GOZ + 3 * DUVAR
    parcalar = [kutu(ad + "_taban", (dis, dis, TABAN), (0, 0, TABAN / 2), mat)]
    h = DUVAR_Y
    zc = TABAN + h / 2
    for x in (-ADIM, 0, ADIM):
        parcalar.append(kutu(ad + "_dx", (DUVAR, dis, h), (x, 0, zc), mat))
    for y in (-ADIM, 0, ADIM):
        parcalar.append(kutu(ad + "_dy", (dis, DUVAR, h), (0, y, zc), mat))
    for o in parcalar:
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.select_all(action="DESELECT")
    for o in parcalar:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parcalar[0]
    bpy.ops.object.join()
    t = bpy.context.active_object
    t.name = ad
    # tek parça, dikişsiz yüzey: üst üste binen duvarlar siyah çizgi bırakmasın
    rm = t.modifiers.new("Birlestir", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 0.025
    bpy.ops.object.modifier_apply(modifier="Birlestir")
    bpy.ops.object.shade_smooth()
    return t


def kup_mesh():
    """Orijini tabanda olan yuvarlak küp (ölçek tabana göre)."""
    bpy.ops.mesh.primitive_cube_add(size=KUP, location=(0, 0, KUP / 2))
    o = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True)
    bev = o.modifiers.new("Pah", "BEVEL")
    bev.width = 0.16
    bev.segments = 6
    bpy.ops.object.modifier_apply(modifier="Pah")
    sub = o.modifiers.new("Yumusat", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    bpy.ops.object.shade_smooth()
    me = o.data
    return o, me


def anim(obj, fn):
    """fn(t) -> (x, y, z, sx, sy, sz) her kare için."""
    for t in range(KARE + 1):
        x, y, z, sx, sy, sz = fn(t)
        obj.location = (x, y, z)
        obj.scale = (sx, sy, sz)
        obj.keyframe_insert("location", frame=t + 1)
        obj.keyframe_insert("scale", frame=t + 1)
    for f in _fcurveler(obj):
        for kp in f.keyframe_points:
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
    sc.cycles.max_bounces = 6
    sc.cycles.transmission_bounces = 4
    sc.render.use_persistent_data = True
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.95, 0.78, 0.85, 1)
    bg.inputs[1].default_value = 0.35
    sc.world = w

    # Bant: uzun pastel zemin
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    zemin = bpy.context.active_object
    zemin.scale = (4.2, 40, 1)
    zemin.data.materials.append(malzeme("Bant", (0.55, 0.5, 0.85), rough=0.7))
    for x in (-2.15, 2.15):  # bant kenarları
        kutu("Kenar", (0.18, 40, 0.3), (x, 0, 0.15), malzeme("Kenar", (0.95, 0.95, 0.98), rough=0.4))

    tepsi_mat = malzeme("Tepsi", (0.97, 0.96, 0.98), rough=0.35)
    jole = [malzeme(f"Jole{k}", KUPLER[k][2], jole=True) for k in range(len(KUPLER))]
    sablon, me = kup_mesh()
    me.materials.append(jole[0])  # nesne başına malzeme için yuva

    # Tepsiler: -P (dolu, önceki), 0 (şimdiki), +P, +2P (boş, gelecek)
    for n in (-1, 0, 1, 2):
        tp = tepsi(f"Tepsi{n}", tepsi_mat)
        anim(tp, lambda t, n=n: (0, n * P + bant(t), 0, 1, 1, 1))
        if n == -1:  # önceki tepsinin küpleri: dinlenmiş hâlde
            for k in range(len(KUPLER)):
                o = sablon.copy()
                o.data = me
                o.material_slots[0].link = "OBJECT"
                o.material_slots[0].material = jole[k]
                sc.collection.objects.link(o)
                gx, gy = GOZLER[KUPLER[k][1]]
                anim(o, lambda t, gx=gx, gy=gy: (gx, -P + gy + bant(t), TABAN, 1, 1, 1))
        if n == 0:
            for k in range(len(KUPLER)):
                o = sablon.copy()
                o.data = me
                o.material_slots[0].link = "OBJECT"
                o.material_slots[0].material = jole[k]
                sc.collection.objects.link(o)

                def f(t, k=k):
                    x, y, z, sx, sy, sz = kup_durum(k, t)
                    return x, y + bant(t), z, sx, sy, sz
                anim(o, f)
    bpy.data.objects.remove(sablon)

    alan = bpy.data.lights.new("Anahtar", "AREA")
    alan.energy = 950
    alan.size = 5
    ao = bpy.data.objects.new("Anahtar", alan)
    ao.location = (-3.5, -2.0, 6.5)
    ao.rotation_euler = (math.radians(25), math.radians(-30), 0)
    sc.collection.objects.link(ao)
    arka = bpy.data.lights.new("Arka", "AREA")
    arka.energy = 500
    arka.size = 4
    arka.color = (1.0, 0.85, 0.9)
    bo = bpy.data.objects.new("Arka", arka)
    bo.location = (2.5, 4.5, 4.0)
    bo.rotation_euler = (math.radians(-45), math.radians(25), 0)
    sc.collection.objects.link(bo)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 36
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -3.3, 4.7)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0, 0.35, 0.35)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return sc


def olaylar():
    o = []
    for inis, _, _, buyuk in KUPLER:
        if buyuk:
            o.append({"kare": inis, "tur": "jole", "nota": 196.0})
            o.append({"kare": inis + 6, "tur": "sikis"})
            o.append({"kare": inis + 6 + SIKISMA, "tur": "final"})
        else:
            o.append({"kare": inis, "tur": "jole", "nota": 392.0})
    o.append({"kare": BANT_BAS, "tur": "firlat"})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/jole")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=24)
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
