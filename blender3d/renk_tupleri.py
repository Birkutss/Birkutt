"""
3D Shorts #23: "Renk Tüpleri" (Hangisi kazanır? #6) - dört cam tüp, her birinin üstünde bir boru.
Borulardan rastgele aralıklarla bilyeler düşer; hangi renk tüpünü önce doldurur? (kapasite 12)
Yeşil erken önde gider, mavi ve sarı yakalar; 7,4 sn'de kırmızı, yeşil ve mavi 11'de berabere,
kırmızının 12. bilyesi 7,65 sn'de düşer ve tüp parlar (doruk sonda, KALITE §11). Döngü başında
tüplerin alt kapakları açılır, bilyeler aşağı boşalır, yarış yeniden başlar. İlk kare = son kare
(tüpler dolu: soğuk açılış en yoğun karede).

Kullanım:
    python3 blender3d/renk_tupleri.py --cikti cikti/renk_tupleri --onizleme --kareler 1,10,60,150,222,232
    python3 blender3d/renk_tupleri.py --cikti cikti/renk_tupleri --carpan 0.75 --ornek 20     (CPU)
    python3 blender3d/montaj.py cikti/renk_tupleri --video videolar/3d-23-renk-tupleri.mp4 --yazi "PICK A COLOR!"
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from seker_kure import doldur, seker, yumusak, zamanlar  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

R = 0.14                  # bilye yarıçapı
TR = 0.165                # tüp iç yarıçapı
KAP = 12                  # kapasite
ARA = 0.58                # tüpler arası
Z_TABAN = -1.9            # tüp tabanı (kapak üst yüzü)
Z_BORU = Z_TABAN + 2 * R * KAP + 0.55   # boru ağzı
G = 14.0                  # biraz hızlı yerçekimi (Shorts temposu)
T_KAPAK0, T_KAPAK1 = 0.10, 1.00
T_TAMAM = 7.65

# (ad, renk, iniş zamanları) - iniş = bilyenin yığına oturduğu an
TUPLER = [
    ("Kirmizi", (1.0, 0.06, 0.1), [1.6, 2.4, 3.1, 3.6, 4.2, 4.9, 5.5, 6.0, 6.4, 6.85, 7.2, 7.65]),
    ("Yesil", (0.12, 0.85, 0.2), [0.9, 1.4, 1.9, 2.4, 2.9, 3.4, 3.9, 4.5, 5.2, 6.0, 6.9]),
    ("Mavi", (0.05, 0.42, 1.0), [1.1, 1.8, 2.6, 3.2, 3.7, 4.3, 4.8, 5.4, 5.9, 6.6, 7.4]),
    ("Sari", (1.0, 0.72, 0.02), [1.0, 1.6, 2.1, 2.7, 3.3, 4.0, 4.7, 5.6, 6.3, 7.0]),
]
NOTALAR = [  # her tüp kendi gamında, doldukça tizleşir
    [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7],
    [329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5, 1568.0],
    [293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5],
    [392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5, 1568.0, 1760.0],
]
GIZLI = (0.0, 0.0, -60.0)

# yarış penceresi: ilk iniş 1,4 sn (kapak kapandıktan sonra), son iniş T_TAMAM
_a, _b = 0.9, T_TAMAM
TUPLER = [(ad, renk, [round(1.4 + (s - _a) * (T_TAMAM - 1.4) / (_b - _a), 3) for s in ins])
          for ad, renk, ins in TUPLER]


def tup_x(c):
    return (c - 1.5) * ARA


def yigin_z(k):
    return Z_TABAN + R + 2 * R * k


def dusus_suresi(k):
    return math.sqrt(2 * (Z_BORU + 0.3 - yigin_z(k)) / G)


def bilye(c, k, t):
    """Tüp c'nin k. bilyesi, t ∈ [0, SURE]. Dönüş: konum."""
    x = tup_x(c)
    inis = TUPLER[c][2][k]
    cikis = inis - dusus_suresi(k)
    z0 = Z_BORU + 0.3                     # borunun içinde doğar (görünmez)
    # boşalma: önceki turdan dolu duruyor, kapak açılınca düşer
    if t < cikis:
        if t < T_KAPAK0:
            return (x, 0.0, yigin_z(k))
        d = t - T_KAPAK0
        z = yigin_z(k) - 0.5 * G * d * d
        return (x, 0.0, z) if z > -6.0 else GIZLI
    if t < inis:
        d = t - cikis
        return (x, 0.0, z0 - 0.5 * G * d * d)
    # oturunca küçük sekme
    d = t - inis
    zip_ = 0.05 * math.exp(-d / 0.05) * abs(math.sin(d * 40)) if d < 0.25 else 0.0
    return (x, 0.0, yigin_z(k) + zip_)


def sayi(c, t):
    return sum(1 for s in TUPLER[c][2] if s <= t)


def parilti(c, k, t):
    p = 1.0
    inis = TUPLER[c][2][k]
    for d in (t - inis, t + SURE - inis):
        if 0 <= d < 1.0:
            p += 1.5 * math.exp(-d / 0.12)
    if c == 0:   # kazanan tüp: hepsi birlikte parlar
        for d in (t - T_TAMAM, t + SURE - T_TAMAM):
            if 0 <= d < 2.0:
                p += 2.0 * math.exp(-d / 0.3)
    return p


def kapak_aci(t):
    if T_KAPAK0 <= t < T_KAPAK1:
        u = (t - T_KAPAK0) / (T_KAPAK1 - T_KAPAK0)
        return math.radians(100) * math.sin(math.pi * u) ** 0.6
    return 0.0


# ----------------------------------------------------------------- Blender
def cam_mat():
    """İnce cam: kırılma yok, gölgeyi geçirir (içindeki bilyeler aydınlık kalır), kenarda parlak yansıma."""
    m = bpy.data.materials.new("Cam")
    m.use_nodes = True
    nd, ln = m.node_tree.nodes, m.node_tree.links
    nd.remove(nd["Principled BSDF"])
    out = nd["Material Output"]
    sef = nd.new("ShaderNodeBsdfTransparent")
    par = nd.new("ShaderNodeBsdfGlossy")
    par.inputs["Roughness"].default_value = 0.03
    lw = nd.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    kat = nd.new("ShaderNodeMath")
    kat.operation = "MULTIPLY_ADD"
    kat.inputs[1].default_value = 0.5
    kat.inputs[2].default_value = 0.03
    ln.new(lw.outputs["Facing"], kat.inputs[0])
    mix = nd.new("ShaderNodeMixShader")
    ln.new(kat.outputs[0], mix.inputs[0])
    ln.new(sef.outputs[0], mix.inputs[1])
    ln.new(par.outputs[0], mix.inputs[2])
    ln.new(mix.outputs[0], out.inputs["Surface"])
    return m


def duz(ad, renk, puruz=0.3, metal=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = puruz
    b.inputs["Metallic"].default_value = metal
    return m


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
    sc.cycles.glossy_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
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
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.025, 0.02, 0.05, 1)
    sc.world = w

    # arka panel (cam tüplerin arkasında yumuşak degrade ışık)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.6, 0.0), rotation=(math.radians(90), 0, 0))
    pan = bpy.context.active_object
    pan.scale = (8, 9, 1)
    pm = bpy.data.materials.new("Panel")
    pm.use_nodes = True
    nd, ln = pm.node_tree.nodes, pm.node_tree.links
    pb = nd["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (0.02, 0.016, 0.04, 1)
    pb.inputs["Roughness"].default_value = 0.6
    pan.data.materials.append(pm)

    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, Z_TABAN - 0.45))
    zem = bpy.context.active_object
    zem.data.materials.append(duz("Zemin", (0.03, 0.025, 0.055), 0.15))

    cam = cam_mat()
    metal = duz("Metal", (0.9, 0.86, 0.8), 0.2, 1.0)
    H = Z_BORU - Z_TABAN
    for c, (ad, renk, _) in enumerate(TUPLER):
        x = tup_x(c)
        # cam tüp: dış ve iç silindir (kalınlıklı cam)
        bpy.ops.mesh.primitive_cylinder_add(radius=TR + 0.02, depth=H, vertices=48,
                                            location=(x, 0, Z_TABAN + H / 2))
        tup = bpy.context.active_object
        sol = tup.modifiers.new("Kalinlik", "SOLIDIFY")
        sol.thickness = 0.02
        tup.data.polygons.foreach_set("use_smooth", [True] * len(tup.data.polygons))
        # kapak/taban halkaları silinsin: yalnızca yan yüz kalsın
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(tup.data)
        for f in [f for f in bm.faces if abs(f.normal.z) > 0.9]:
            bm.faces.remove(f)
        bm.to_mesh(tup.data)
        bm.free()
        tup.data.materials.append(cam)
        # renkli boru (üstte) ve metal taban bileziği
        bpy.ops.mesh.primitive_cylinder_add(radius=TR + 0.04, depth=0.7, vertices=32,
                                            location=(x, 0, Z_BORU + 0.35))
        boru = bpy.context.active_object
        boru.data.materials.append(duz(f"Boru{ad}", renk, 0.25))
        bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_torus_add(major_radius=TR + 0.04, minor_radius=0.03,
                                         location=(x, 0, Z_TABAN - 0.02))
        bil = bpy.context.active_object
        bil.data.materials.append(metal)
        bpy.ops.object.shade_smooth()
        # kapak: tüp tabanında, arka kenarından menteşeli disk
        piv = bpy.data.objects.new(f"Mentese{c}", None)
        sc.collection.objects.link(piv)
        piv.location = (x, TR, Z_TABAN - 0.03)
        bpy.ops.mesh.primitive_cylinder_add(radius=TR + 0.01, depth=0.04, vertices=32,
                                            location=(x, 0, Z_TABAN - 0.03))
        kap = bpy.context.active_object
        kap.data.materials.append(metal)
        kap.parent = piv
        kap.matrix_parent_inverse = piv.matrix_world.inverted()
        piv.keyframe_insert("rotation_euler", frame=1)
        TT = zamanlar()
        doldur(piv, "rotation_euler", 0, [-kapak_aci(t % SURE) for t in TT])

    me = None
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=32, ring_count=16, location=GIZLI)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    me = o.data
    bpy.data.objects.remove(o)
    TT = zamanlar()
    for c, (ad, renk, inisler) in enumerate(TUPLER):
        mat = seker(f"Seker{ad}", renk)
        for k in range(len(inisler)):
            o = bpy.data.objects.new(f"Bilye{ad}{k}", me)
            sc.collection.objects.link(o)
            if not o.data.materials:
                o.data.materials.append(None)
            o.material_slots[0].link = "OBJECT"
            o.material_slots[0].material = mat
            o.color = (1, 1, 1, 1)
            o.keyframe_insert("location", frame=1)
            o.keyframe_insert("color", frame=1)
            ps = [bilye(c, k, t % SURE if t < 0 else t) for t in TT]
            for j in range(3):
                doldur(o, "location", j, [p[j] for p in ps])
            doldur(o, "color", 3, [parilti(c, k, t % SURE) for t in TT])

    for ad, en, boy, konum, rot, renk in [
        ("Anahtar", 700, 4.0, (-4.0, -5.5, 3.0), (70, 0, -35), (1.0, 0.94, 0.88)),
        ("Dolgu", 300, 5.0, (5.0, -4.5, 0.5), (85, 0, 50), (0.85, 0.9, 1.0)),
        ("Arka", 260, 6.0, (0.0, 1.2, 4.5), (-20, 0, 0), (0.75, 0.7, 1.0)),
        ("Ust", 250, 3.0, (0.0, -1.0, 4.5), (15, 0, 0), (1.0, 1.0, 1.0)),
    ]:
        li = bpy.data.lights.new(ad, "AREA")
        li.energy, li.size, li.color = en, boy, renk
        lo = bpy.data.objects.new(ad, li)
        lo.location = konum
        lo.rotation_euler = tuple(math.radians(v) for v in rot)
        lo.visible_camera = False
        sc.collection.objects.link(lo)

    camd = bpy.data.cameras.new("Kamera")
    camd.lens = 56
    camd.sensor_fit = "VERTICAL"
    camd.sensor_height = 36
    co = bpy.data.objects.new("Kamera", camd)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = (0.0, 0.0, (Z_TABAN + Z_BORU) / 2 + 0.05)
    co.location = (0.0, -10.2, hedef[2] + 1.2)
    d = [hedef[k] - co.location[k] for k in range(3)]
    co.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, 0)
    return sc


# ----------------------------------------------------------------- ses
def olaylar():
    k = lambda t: round((t % SURE) * FPS) % KARE  # noqa: E731
    out = [{"kare": k(T_KAPAK0), "tur": "firlat"}, {"kare": k(T_KAPAK0 + 0.02), "tur": "bonk"}]
    for c, (_, _, inisler) in enumerate(TUPLER):
        for j, s in enumerate(inisler):
            if c == 0 and j == len(inisler) - 1:
                continue
            out.append({"kare": k(s), "tur": "cam", "nota": NOTALAR[c][j], "uzunluk": 0.2})
    for t, f in [(0.45, 1046.5), (0.75, 880.0), (T_KAPAK1, 659.25)]:   # boşalma şıkırtısı, kapak kapanır
        out.append({"kare": k(t), "tur": "tik", "nota": f, "guc": 0.9})
    out.append({"kare": k(T_TAMAM), "tur": "final"})
    return sorted(out, key=lambda o: o["kare"])


# ----------------------------------------------------------------- denetim
def denetle():
    for c, (_, _, inisler) in enumerate(TUPLER):
        assert inisler == sorted(inisler) and len(inisler) <= KAP
        for k in range(len(inisler)):
            a, b = bilye(c, k, 0.0), bilye(c, k, SURE)
            assert math.dist(a, b) < 1e-6, (c, k, a, b)
            # boru ağzından çıkış, boşalma bittikten sonra olmalı
            cikis = inisler[k] - dusus_suresi(k)
            d = cikis - T_KAPAK0
            assert d > 0.5 and inisler[k] > T_KAPAK1 + 0.2, (c, k, cikis)
            assert abs(parilti(c, k, 0.0) - parilti(c, k, SURE)) < 0.05
    son = [x[2][-1] for x in TUPLER]
    assert max(son) == T_TAMAM and son.index(T_TAMAM) == 0 and len(TUPLER[0][2]) == KAP
    assert 0.3 <= SURE - T_TAMAM <= 0.6
    # 7,4 sn: kırmızı, yeşil, mavi 11'de berabere
    assert [sayi(c, 7.5) for c in range(3)] == [11, 11, 11], [sayi(c, 7.5) for c in range(4)]
    # en uzun lider: yeşil ortada önde
    assert sayi(1, 4.0) > max(sayi(c, 4.0) for c in (0, 2, 3))
    ola = olaylar()
    kl = sorted({o["kare"] for o in ola})
    araliklar = [b - a for a, b in zip(kl, kl[1:])] + [kl[0] + KARE - kl[-1]]
    assert max(araliklar) <= FPS, araliklar
    print(f"  bilye {sum(len(x[2]) for x in TUPLER)}, olay {len(ola)}, en uzun sessizlik {max(araliklar)} kare")
    return ola


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/renk_tupleri")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=128)
    p.add_argument("--carpan", type=float, default=1.0)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    ola = denetle()
    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": ola}, f)
    kareler = range(1, KARE + 1)
    if a.kareler:
        kareler = [int(x) for x in a.kareler.split(",")]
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
