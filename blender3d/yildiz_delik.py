"""
3D Shorts #15: "Yıldız Delik" (Will it fit? #3) - ortasında yıldız biçimli delik olan parlak bir
levha. Yukarıdan sırayla üç şekil iner: kırmızı küp (çarpar, sekip düşer), mavi silindir (çarpar,
öbür yana sekip düşer), sonra dönerek inen altın yıldız. Yıldızın dönüşü yavaşlar ve tam deliğe
değdiği anda hizalanır: milimetrik boşlukla geçer, alttaki ışıklı kaba düşer.

Zamanlama: küp 1,35 sn, silindir 3,65 sn çarpar; yıldız 6,85 sn'de (döngünün %86'sı) geçer,
7,32 sn'de kaba düşer. Sonraki küp 7,05 sn'de tepeden girmeye başlar (sıfırlama hareketin içinde).

Kullanım:
    python3 blender3d/yildiz_delik.py --cikti cikti/yildiz --onizleme --kareler 1,40,110,200,206,220
    python3 blender3d/yildiz_delik.py --cikti cikti/yildiz
    python3 blender3d/montaj.py cikti/yildiz --video videolar/3d-15-yildiz-delik.mp4 --yazi "WILL ANY OF\\nTHEM FIT?"
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
import bmesh  # noqa: E402  (bpy'den sonra yüklenmeli)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zigzag_yaris import fc_doldur, kutu, malzeme, yumusak  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

LEVHA_UST = 0.1          # levha üst yüzeyi (kalınlık 0.2, merkez z=0)
Z_BAS = 3.6              # şekillerin indiği yükseklik (kadraj dışı)
HIZ = 1.5                # iniş hızı (birim/sn)
G = 9.8
Y_DIS, Y_IC = 0.5, 0.22  # yıldız yarıçapları
Y_KAL = 0.25
BOSLUK = 1.06            # delik / yıldız ölçeği
KAP_Z = -1.75            # alttaki kabın tabanı

KUP_A = 0.55
SIL_R, SIL_H = 0.3, 0.5

# (ad, başlangıç zamanı, çarpma yüksekliği (merkez), sekme yönü)
KUP_T0 = -0.95
SIL_T0 = 1.35
HIZ_Y = 1.0              # yıldız daha yavaş iner (gerilim)
YIL_T0 = 3.25


def carpma_zamani(t0, z_merkez):
    return t0 + (Z_BAS - z_merkez) / HIZ


T_KUP = carpma_zamani(KUP_T0, LEVHA_UST + KUP_A / 2)
T_SIL = carpma_zamani(SIL_T0, LEVHA_UST + SIL_H / 2)
T_GECIS = YIL_T0 + Z_BAS / HIZ_Y                    # yıldız merkezi levha ortasında
_v0 = HIZ_Y
_dz = 0.0 - (KAP_Z + 0.06 + Y_KAL / 2)
T_KAP = T_GECIS + (-_v0 + math.sqrt(_v0 ** 2 + 2 * G * _dz)) / G


def yildiz_mesh(ad, r_dis, r_ic, kal):
    me = bpy.data.meshes.new(ad)
    bm = bmesh.new()
    alt, ust = [], []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        r = r_dis if i % 2 == 0 else r_ic
        alt.append(bm.verts.new((r * math.cos(a), r * math.sin(a), -kal / 2)))
        ust.append(bm.verts.new((r * math.cos(a), r * math.sin(a), kal / 2)))
    bm.faces.new(list(reversed(alt)))
    bm.faces.new(ust)
    for i in range(10):
        j = (i + 1) % 10
        bm.faces.new([alt[i], alt[j], ust[j], ust[i]])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def sekme(T, t_c, p_c, yon):
    """Çarpmadan sonra balistik: (x, z, dönme)."""
    d = T - t_c
    vx, vz = 1.9 * yon, 2.4
    x = p_c[0] + vx * d
    z = p_c[1] + vz * d - 0.5 * G * d * d
    return x, z, 7.0 * yon * d


def sekil_yolu(T, t0, t_c, z_c, yon):
    """(gorunur, x, z, rot_y) ; döngü sarmalı."""
    d = (T - t0) % SURE
    tc = t_c - t0
    if d < tc:
        return True, 0.0, Z_BAS - HIZ * d, 0.0
    x, z, r = sekme(d, tc, (0.0, z_c), yon)
    if z > -4.0:
        return True, x, z, r
    return False, 0.0, 8.0, 0.0


def yildiz_yolu(T):
    """(gorunur, z, açı z, ölçek)"""
    d = (T - YIL_T0) % SURE
    dg = T_GECIS - YIL_T0
    dk = T_KAP - YIL_T0
    if d < dg:
        z = Z_BAS - HIZ_Y * d
        aci = 0.776 * (dg - d) ** 2           # dönüş yavaşlar, geçişte tam hizalı (açı 0)
        return True, z, aci, 1.0
    if d < dk:
        e = d - dg
        return True, -HIZ_Y * e - 0.5 * G * e * e, 0.0, 1.0
    zk = KAP_Z + 0.06 + Y_KAL / 2
    e = d - dk
    if e < 0.7:
        # kabın içinde hafif zıplama, sonra küçülüp kaybolur
        z = zk + 0.18 * abs(math.sin(math.pi * min(1, e / 0.25))) * math.exp(-e / 0.15)
        return True, z, 0.0, 1.0 - yumusak(max(0, (e - 0.35) / 0.35))
    return False, 8.0, 0.0, 0.0


def sahne_kur(carpan, ornek_sayi):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek_sayi
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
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
    bg.inputs[0].default_value = (0.025, 0.02, 0.05, 1)
    bg.inputs[1].default_value = 0.8
    sc.world = w
    zamanlar = [k / FPS for k in range(KARE + 1)]

    duvar_m = malzeme("Duvar", (0.035, 0.03, 0.07), rough=0.85, coat=0)
    kutu("Duvar", (0, 3.0, 0), (14, 0.1, 14), duvar_m, pah=0)

    # Levha + yıldız delik (boolean)
    levha_m = malzeme("Levha", (0.07, 0.08, 0.12), rough=0.18, coat=1.0)
    levha = kutu("Levha", (0, 0, 0), (2.5, 1.6, 0.2), levha_m, pah=0.03)
    kesici = yildiz_mesh("Kesici", Y_DIS * BOSLUK, Y_IC * BOSLUK, 0.6)
    bo = levha.modifiers.new("Delik", "BOOLEAN")
    bo.operation = "DIFFERENCE"
    bo.object = kesici
    bpy.context.view_layer.objects.active = levha
    levha.modifiers.move(levha.modifiers.find("Delik"), 0)
    bpy.ops.object.modifier_apply(modifier="Delik")
    kesici.hide_render = True
    kesici.hide_viewport = True

    # Delik çevresinde ışıklı yıldız çerçeve
    cerceve_m = malzeme("Cerceve", (0.3, 0.9, 1.0), rough=0.3, coat=0, alfa_emis=True, carpan=5.0)
    cerceve = yildiz_mesh("Cerceve", Y_DIS * 1.2, Y_IC * 1.2, 0.02)
    cerceve.location = (0, 0, LEVHA_UST + 0.005)
    ic = yildiz_mesh("CerceveIc", Y_DIS * BOSLUK, Y_IC * BOSLUK, 0.2)
    ic.location = cerceve.location
    b2 = cerceve.modifiers.new("Oy", "BOOLEAN")
    b2.operation = "DIFFERENCE"
    b2.object = ic
    bpy.context.view_layer.objects.active = cerceve
    bpy.ops.object.modifier_apply(modifier="Oy")
    ic.hide_render = True
    ic.hide_viewport = True
    cerceve.data.materials.append(cerceve_m)
    cerceve.color = (0.3, 0.9, 1.0, 0.5)
    cerceve.keyframe_insert("color", frame=1)
    par = []
    for T in zamanlar:
        p_ = 0.5
        for tc, k in ((T_KUP, 0.8), (T_SIL, 0.8), (T_GECIS, 3.5)):
            for kay in (0.0, SURE, -SURE):
                dd = T - (tc + kay)
                if dd >= 0:
                    p_ += k * math.exp(-dd / 0.3)
        par.append(p_)
    fc_doldur(cerceve, "color", 3, par)

    # Alttaki kap: açık üstlü silindir + ışıklı ağız halkası
    kap_m = malzeme("Kap", (0.1, 0.09, 0.14), rough=0.3, coat=0.8)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.8, depth=0.5, vertices=64, location=(0, 0, KAP_Z + 0.25))
    kap = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in kap.data.polygons:
        p.select = p.normal.z > 0.9
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    kap.modifiers.new("Kal", "SOLIDIFY").thickness = 0.05
    bpy.ops.object.shade_smooth()
    kap.data.materials.append(kap_m)
    halka_m = malzeme("KapHalka", (1.0, 0.75, 0.3), rough=0.3, coat=0, alfa_emis=True, carpan=6.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.8, minor_radius=0.035, location=(0, 0, KAP_Z + 0.5))
    kh = bpy.context.active_object
    kh.data.materials.append(halka_m)
    kh.color = (1.0, 0.75, 0.3, 0.4)
    kh.keyframe_insert("color", frame=1)
    hp = []
    for T in zamanlar:
        p_ = 0.4
        for kay in (0.0, SURE, -SURE):
            dd = T - (T_KAP + kay)
            if dd >= 0:
                p_ += 3.0 * math.exp(-dd / 0.4)
        hp.append(p_)
    fc_doldur(kh, "color", 3, hp)

    # Küp ve silindir
    sekiller = []
    km = malzeme("Kup", (0.95, 0.15, 0.2), rough=0.15, coat=1.0, emis=0.3)
    k = kutu("Kup", (0, 0, 8), (KUP_A, KUP_A, KUP_A), km, pah=0.04)
    sekiller.append((k, KUP_T0, T_KUP, LEVHA_UST + KUP_A / 2, 1))
    sm = malzeme("Silindir", (0.15, 0.45, 1.0), rough=0.15, coat=1.0, emis=0.3)
    bpy.ops.mesh.primitive_cylinder_add(radius=SIL_R, depth=SIL_H, vertices=64, location=(0, 0, 8))
    s = bpy.context.active_object
    s.modifiers.new("Pah", "BEVEL").width = 0.03
    bpy.ops.object.shade_smooth()
    s.data.materials.append(sm)
    sekiller.append((s, SIL_T0, T_SIL, LEVHA_UST + SIL_H / 2, -1))
    for o, t0, tc, zc, yon in sekiller:
        o.keyframe_insert("location", frame=1)
        o.keyframe_insert("rotation_euler", frame=1)
        xs, zs, rs = [], [], []
        for T in zamanlar:
            _, x, z, r = sekil_yolu(T, t0, tc, zc, yon)
            xs.append(x)
            zs.append(z)
            rs.append(-r)
        fc_doldur(o, "location", 0, xs)
        fc_doldur(o, "location", 2, zs)
        fc_doldur(o, "rotation_euler", 1, rs)

    # Yıldız
    ym = malzeme("Yildiz", (1.0, 0.78, 0.25), rough=0.12, coat=1.0, emis=0.6)
    ym.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.6
    yl = yildiz_mesh("Yildiz", Y_DIS, Y_IC, Y_KAL)
    bv = yl.modifiers.new("Pah", "BEVEL")
    bv.width = 0.02
    bv.segments = 2
    yl.data.materials.append(ym)
    yl.keyframe_insert("location", frame=1)
    yl.keyframe_insert("rotation_euler", frame=1)
    yl.keyframe_insert("scale", frame=1)
    zs, rs, ss = [], [], []
    for T in zamanlar:
        _, z, a, sk = yildiz_yolu(T)
        zs.append(z)
        rs.append(a)
        ss.append(max(0.001, sk))
    fc_doldur(yl, "location", 2, zs)
    fc_doldur(yl, "rotation_euler", 2, rs)
    for j in range(3):
        fc_doldur(yl, "scale", j, ss)

    # Geçiş kıvılcımları: delik çevresinden dışa saçılan küçük ışıklar
    kvm = malzeme("Kivilcim", (0.5, 0.95, 1.0), rough=0.3, coat=0, emis=10.0)
    for i in range(14):
        a = 2 * math.pi * i / 14 + 0.2
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.035, subdivisions=2, location=(0, 0, 8))
        kv = bpy.context.active_object
        kv.data.materials.append(kvm)
        kv.keyframe_insert("location", frame=1)
        kv.keyframe_insert("scale", frame=1)
        xs, ys, zs, ol = [], [], [], []
        for T in zamanlar:
            dd = (T - T_GECIS) % SURE
            if dd < 0.8:
                u = dd / 0.8
                r = 0.55 + 0.9 * (1 - (1 - u) ** 2)
                xs.append(r * math.cos(a))
                ys.append(r * math.sin(a) * 0.6)
                zs.append(LEVHA_UST + 0.05 + 0.5 * u - 0.6 * u * u)
                ol.append((1 - u) ** 1.2)
            else:
                xs.append(0)
                ys.append(0)
                zs.append(8)
                ol.append(0.001)
        fc_doldur(kv, "location", 0, xs)
        fc_doldur(kv, "location", 1, ys)
        fc_doldur(kv, "location", 2, zs)
        for j in range(3):
            fc_doldur(kv, "scale", j, ol)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 40
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.0, -0.2)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    co.keyframe_insert("location", frame=1)
    fc_doldur(co, "location", 0, [0.2 * math.sin(2 * math.pi * T / SURE) for T in zamanlar])
    fc_doldur(co, "location", 1, [-5.4] * len(zamanlar))
    fc_doldur(co, "location", 2, [2.25 + 0.05 * math.sin(4 * math.pi * T / SURE) for T in zamanlar])

    for ad_, en, boy, konum, rot in [
        ("Anahtar", 800, 4.0, (-3.0, -3.0, 4.5), (45, 0, -40)),
        ("Dolgu", 300, 4.0, (3.5, -2.5, 1.5), (75, 0, 50)),
        ("Arka", 500, 3.0, (0.0, 2.5, 3.0), (-50, 0, 180)),
    ]:
        isik = bpy.data.lights.new(ad_, "AREA")
        isik.energy = en
        isik.size = boy
        isik.color = (1.0, 0.92, 0.85) if ad_ != "Arka" else (0.7, 0.8, 1.0)
        io = bpy.data.objects.new(ad_, isik)
        io.location = konum
        io.rotation_euler = tuple(math.radians(v) for v in rot)
        sc.collection.objects.link(io)
    return sc


def olaylar():
    k = lambda t: round(t * FPS) % KARE  # noqa: E731
    return [
        {"kare": k(T_KUP), "tur": "bonk"},
        {"kare": k(T_SIL), "tur": "bonk"},
        {"kare": k(T_GECIS - 0.25), "tur": "firlat"},
        {"kare": k(T_GECIS), "tur": "zip", "nota": 1318.5},
        {"kare": k(T_KAP), "tur": "final"},
    ]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/yildiz")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    print(f"  küp {T_KUP:.2f}  silindir {T_SIL:.2f}  geçiş {T_GECIS:.2f} (%{100 * T_GECIS / SURE:.0f})"
          f"  kap {T_KAP:.2f} (%{100 * T_KAP / SURE:.0f})")
    assert 0.8 <= T_GECIS / SURE <= 0.95 and T_KAP < SURE
    assert abs(yildiz_yolu(T_GECIS)[2]) < 1e-9      # geçişte tam hizalı
    for f in (lambda T: yildiz_yolu(T), lambda T: sekil_yolu(T, KUP_T0, T_KUP, LEVHA_UST + KUP_A / 2, 1)):
        assert all(abs(a_ - b_) < 1e-6 for a_, b_ in zip(f(0.0), f(SURE)))   # döngü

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
