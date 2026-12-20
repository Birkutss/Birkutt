"""
3D Shorts #18: "Halka Geçiş" (Will it fit? #4) - ortak bir mil üzerinde farklı hızlarda dönen beş renkli
disk; her diskte tek bir yay biçimli yarık var. Top tepeden düşer, diske çarpıp seker, yarık altına
gelince bir alt kata iner (ikinci disk tam zamanında hizalanır: top hiç durmadan geçer). En altta bir
kepenk cırcır sesiyle adım adım kapanıyor: son disk çok yavaş döner, top en son anda düşer ve kepenk
arkasından çarparak kapanır. Top ışıklı kaba düşer.

Zamanlama (8 sn döngü): son diskten düşüş 6,35 sn, kepenk geçişi 6,89-6,99 sn, kepenk kapanışı
7,00 sn (%88), kaba düşüş 7,10 sn (%89). Sonra kepenk geri açılır, top kapta küçülüp kaybolur,
yenisi tepede belirip düşmeye başlar (ilk karede top hareket halinde).

Kullanım (Blender içinden, CUDA ile):
    blender --background --python blender3d/halka_gecis.py -- --cikti cikti/halka_gecis --onizleme --kareler 1,60,140,200,211
    blender --background --python blender3d/halka_gecis.py -- --cikti cikti/halka_gecis
    python3 blender3d/montaj.py cikti/halka_gecis --video videolar/3d-18-halka-gecis.mp4 --yazi-y 0.06 --yazi "WILL IT MAKE IT?"
(GPU profili v3: --carpan 1.0 --ornek 128; GPU yoksa gpu_ayar CPU'ya düşer, o zaman --carpan 0.75 --ornek 20.)
"""
import argparse
import json
import math
import os
import sys

import bpy
import bmesh  # noqa: E402  (bpy'den sonra yüklenmeli)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from zigzag_yaris import fc_doldur, kutu, malzeme, malzeme_top, yumusak  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

G = 7.0              # biraz yavaş yerçekimi: sekmeler okunur
R = 0.15             # top yarıçapı
RY = 0.6             # topun mile uzaklığı (yarık bu yarıçapta)
FI_TOP = -math.pi / 2  # top diskin kameraya bakan önünde
DISK_R = 1.0
KAL = 0.14           # disk kalınlığı
E = 0.38             # sekme katsayısı
HW = 0.55            # yarığın yarım açısı (rad)
BA = R / RY          # topun açısal yarı genişliği
Z_DOGUS = 4.6 + R + 0.75
T_DOGUS = -0.3       # = 7.7 sn: yeni top tepede belirir

# (ad, üst yüzey z, k (8 sn'de tur sayısı, işaret yön), renk, nota, yarığın açılmaya başladığı an;
#  None: top çarpmadan geçer, yarık tam geldiği anda hizalanır)
DISKLER = [
    ("D1", 4.6, 2, (1.0, 0.15, 0.2), 523.25, 0.75),
    ("D2", 3.7, -3, (1.0, 0.6, 0.05), 587.33, None),
    ("D3", 2.8, 2, (0.15, 0.85, 0.3), 659.25, 2.30),
    ("D4", 1.9, -2, (0.1, 0.45, 1.0), 783.99, 3.75),
    ("D5", 1.0, 1, (0.75, 0.2, 1.0), 880.0, 6.35),
]
Z_KEPENK = 0.0       # kepengin üst yüzeyi
KEP_KAL = 0.12
Z_KAP = -1.0         # kabın tabanı
# Kepenk açıklığı: (an, açıklık) cırcır adımları; 7,00 sn'de çarparak kapanır, 7,25-7,90 geri açılır
KEPENK_ADIM = [(0.8, 1.5), (1.4, 1.4), (2.0, 1.3), (2.6, 1.2), (3.2, 1.1), (3.8, 1.0), (4.4, 0.9),
               (5.0, 0.8), (5.5, 0.7), (5.9, 0.6), (6.25, 0.5), (6.55, 0.4), (7.0, 0.0)]
ACIK = 1.6
T_KAPANIS = 7.0
T_ACILIS = (7.25, 7.9)


def omega(k):
    return 2 * math.pi * k / SURE


def yarim_pencere(k):
    return (HW - BA) / abs(omega(k))


def simule(hizalar=None, dt=1e-4):
    """Topun z(t), dönüş ve olayları. hizalar: geçişli diskin hizalanma anı (ilk koşuda bilinmez)."""
    t, z, v, don = T_DOGUS, Z_DOGUS, 0.0, 0.0
    n, dinlen = 0, False
    ornek, olay, hiza = [], [], dict(hizalar or {})
    kep = {}
    while t < SURE + T_DOGUS:
        ornek.append((t, z, don))
        if n < len(DISKLER):
            _, zt, k, _, nota, ts = DISKLER[n]
            if dinlen:
                # dönen disk topun altından kayar: top yerinde yuvarlanır
                don += omega(k) * RY / R * dt
                if t >= ts:
                    dinlen = False
                    olay.append(("dus", n, t))
                    n += 1
                t += dt
                continue
            v -= G * dt
            z += v * dt
            if z <= zt + R:
                if ts is None:
                    hiza.setdefault(n, t + 0.05)
                    olay.append(("gec", n, t))
                    n += 1
                elif ts <= t <= ts + 2 * yarim_pencere(k):
                    n += 1
                else:
                    olay.append(("carp", n, t, abs(v)))
                    z = zt + R
                    if abs(v) < 0.6:
                        dinlen, v = True, 0.0
                    else:
                        v = -E * v
        else:
            v -= G * dt
            z += v * dt
            if z - R <= Z_KEPENK and "ust" not in kep:
                kep["ust"] = t
            if z + R <= Z_KEPENK - KEP_KAL and "alt" not in kep:
                kep["alt"] = t
            if z - R <= Z_KAP + 0.06:
                olay.append(("kap", None, t))
                z = Z_KAP + 0.06 + R
                break
        t += dt
    return ornek, olay, hiza, kep


ORNEK, OLAY, HIZA, KEP = simule()
T_KAPA_DUS = [o for o in OLAY if o[0] == "kap"][0][2]


def disk_hiza(i):
    _, _, k, _, _, ts = DISKLER[i]
    return HIZA[i] if ts is None else ts + yarim_pencere(k)


def disk_aci(i, T):
    """Diskin dönüş açısı: yarığın merkezi (yerel açı 0) hizalanma anında topun altında."""
    k = DISKLER[i][2]
    return FI_TOP + omega(k) * (T - disk_hiza(i))


def top_durum(T):
    """(z, dönüş, ölçek) ; T ∈ [0, SURE]."""
    tt = T if T < SURE + T_DOGUS else T - SURE
    if tt <= T_KAPA_DUS:
        lo, hi = 0, len(ORNEK) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if ORNEK[m][0] <= tt:
                lo = m
            else:
                hi = m
        _, z, don = ORNEK[lo]
        olcek = yumusak((tt - T_DOGUS) / 0.12)
        return z, don, olcek
    # kapta: küçük sekme, sonra küçülüp kaybolur (7,43 sn'de tamamen yok: ışınlanma görünmez)
    e = tt - T_KAPA_DUS
    zk = Z_KAP + 0.06 + R
    z = zk + 0.12 * abs(math.sin(math.pi * min(1.0, e / 0.18))) * math.exp(-e / 0.12)
    olcek = 1.0 - yumusak((tt - 7.2) / 0.23)
    return z, ORNEK[-1][2], olcek


def kepenk_acikligi(T):
    if T >= T_ACILIS[0]:
        return 0.0 + ACIK * yumusak((T - T_ACILIS[0]) / (T_ACILIS[1] - T_ACILIS[0]))
    g = ACIK
    for t_, a_ in KEPENK_ADIM:
        sure_ = 0.05 if a_ == 0.0 else 0.07
        if T >= t_:
            g = g + (a_ - g) * yumusak((T - t_) / sure_)
    return g


def dilim_mesh(ad, r_ic, r_dis, yarim, kal, seg=24):
    """Yay biçimli yarık (halka dilimi) prizması, merkez açı 0 (+x)."""
    me = bpy.data.meshes.new(ad)
    bm = bmesh.new()
    alt, ust = [], []
    noktalar = []
    for j in range(seg + 1):
        a = -yarim + 2 * yarim * j / seg
        noktalar.append((r_dis * math.cos(a), r_dis * math.sin(a)))
    for j in range(seg, -1, -1):
        a = -yarim + 2 * yarim * j / seg
        noktalar.append((r_ic * math.cos(a), r_ic * math.sin(a)))
    for x, y in noktalar:
        alt.append(bm.verts.new((x, y, -kal / 2)))
        ust.append(bm.verts.new((x, y, kal / 2)))
    bm.faces.new(list(reversed(alt)))
    bm.faces.new(ust)
    m = len(noktalar)
    for j in range(m):
        q = (j + 1) % m
        bm.faces.new([alt[j], alt[q], ust[q], ust[j]])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def fark(hedef, kesici):
    """Boolean fark; hedefin malzemesi korunur (kesicinin boş yuvası yüzleri griye çevirmesin)."""
    mat = hedef.data.materials[0] if len(hedef.data.materials) else None
    bo = hedef.modifiers.new("Fark", "BOOLEAN")
    bo.operation = "DIFFERENCE"
    bo.object = kesici
    bpy.context.view_layer.objects.active = hedef
    hedef.modifiers.move(hedef.modifiers.find("Fark"), 0)
    bpy.ops.object.modifier_apply(modifier="Fark")
    kesici.hide_render = True
    kesici.hide_viewport = True
    if mat is not None:
        hedef.data.materials.clear()
        hedef.data.materials.append(mat)
        for p_ in hedef.data.polygons:
            p_.material_index = 0


def parlama(zamanlar, anlar, taban, guc, sonum):
    out = []
    for T in zamanlar:
        p_ = taban
        for tc in anlar:
            for kay in (0.0, SURE, -SURE):
                dd = T - (tc + kay)
                if dd >= 0:
                    p_ += guc * math.exp(-dd / sonum)
        out.append(p_)
    return out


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
    bg.inputs[0].default_value = (0.02, 0.02, 0.045, 1)
    bg.inputs[1].default_value = 0.8
    sc.world = w
    zamanlar = [k / FPS for k in range(KARE + 1)]

    duvar_m = malzeme("Duvar", (0.03, 0.03, 0.065), rough=0.85, coat=0)
    kutu("Duvar", (0, 3.5, 2), (16, 0.1, 16), duvar_m, pah=0)

    # Mil
    mil_m = malzeme("Mil", (0.75, 0.75, 0.8), rough=0.2, coat=0.5)
    mil_m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.9
    bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=5.0, vertices=48, location=(0, 0, 2.2))
    bpy.ops.object.shade_smooth()
    bpy.context.active_object.data.materials.append(mil_m)

    # Diskler: yarıklı, yarığın çevresinde ışıklı çerçeve (diskle birlikte döner)
    for i, (ad, zt, k, renk, _, _) in enumerate(DISKLER):
        dm = malzeme(ad, renk, rough=0.28, coat=0.6, emis=0.05)
        bpy.ops.mesh.primitive_cylinder_add(radius=DISK_R, depth=KAL, vertices=128, location=(0, 0, zt - KAL / 2))
        d = bpy.context.active_object
        d.name = ad
        kes = dilim_mesh(ad + "Kes", RY - R - 0.08, RY + R + 0.08, HW, 1.0)
        kes.location = d.location
        bpy.context.view_layer.update()
        d.data.materials.append(dm)
        fark(d, kes)
        b = d.modifiers.new("Pah", "BEVEL")
        b.width = 0.02
        b.segments = 2
        cm = malzeme(ad + "Cerceve", renk, rough=0.3, coat=0, alfa_emis=True, carpan=6.0)
        c = dilim_mesh(ad + "Cerceve", RY - R - 0.14, RY + R + 0.14, HW + 0.1, 0.02)
        c.data.materials.append(cm)
        fark(c, dilim_mesh(ad + "CerceveIc", RY - R - 0.08, RY + R + 0.08, HW, 0.3))
        c.parent = d
        c.location = (0, 0, KAL / 2 + 0.006)
        # kenarda ışıklı şerit: dönüş okunur
        km = malzeme(ad + "Kenar", renk, rough=0.3, coat=0, emis=3.0)
        bpy.ops.mesh.primitive_torus_add(major_radius=DISK_R, minor_radius=0.025, location=(0, 0, 0))
        kn = bpy.context.active_object
        kn.data.materials.append(km)
        kn.parent = d
        kn.location = (0, 0, KAL / 2 - 0.02)
        d.keyframe_insert("rotation_euler", frame=1)
        fc_doldur(d, "rotation_euler", 2, [disk_aci(i, T) for T in zamanlar])
        anlar = [o[2] for o in OLAY if o[0] in ("dus", "gec") and o[1] == i]
        c.color = (*renk, 0.4)
        c.keyframe_insert("color", frame=1)
        fc_doldur(c, "color", 3, parlama(zamanlar, anlar, 0.4, 2.2, 0.35))

    # Kepenk: iki plaka, ortada açıklık; kapanırken kenarlar kırmızı parlar
    kp_m = malzeme("Kepenk", (0.12, 0.12, 0.15), rough=0.25, coat=0.8)
    ke_m = malzeme("KepenkKenar", (1.0, 0.2, 0.1), rough=0.3, coat=0, alfa_emis=True, carpan=6.0)
    PL = 1.3
    plakalar = []
    for yon in (-1, 1):
        p = kutu(f"Kepenk{yon}", (0, -RY, Z_KEPENK - KEP_KAL / 2), (PL, 0.9, KEP_KAL), kp_m, pah=0.02)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
        ke = bpy.context.active_object
        ke.scale = (0.05, 0.92, KEP_KAL + 0.02)
        ke.data.materials.append(ke_m)
        ke.parent = p
        ke.location = (-yon * 0.5, 0, 0)       # yerel: plakanın iç kenarı (ölçek 1.3 ile bölünmüş)
        ke.scale = (0.05 / PL, 0.92 / 0.9, 1.05)
        ke.color = (1.0, 0.2, 0.1, 0.3)
        ke.keyframe_insert("color", frame=1)
        isik = []
        for T in zamanlar:
            g = kepenk_acikligi(T)
            isik.append(0.25 + 2.5 * (1 - g / ACIK) ** 2)
        fc_doldur(ke, "color", 3, isik)
        p.keyframe_insert("location", frame=1)
        fc_doldur(p, "location", 0, [yon * (kepenk_acikligi(T) / 2 + PL / 2) for T in zamanlar])
        plakalar.append(p)
    ray_m = malzeme("Ray", (0.2, 0.2, 0.24), rough=0.3, coat=0.5)
    for y in (-RY - 0.5, -RY + 0.5):
        kutu("Ray", (0, y, Z_KEPENK - KEP_KAL - 0.03), (3.2, 0.08, 0.06), ray_m, pah=0.01)

    # Kap
    kap_m = malzeme("Kap", (0.1, 0.09, 0.14), rough=0.3, coat=0.8)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.4, vertices=64, location=(0, -RY, Z_KAP + 0.2))
    kap = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for p_ in kap.data.polygons:
        p_.select = p_.normal.z > 0.9
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    kap.modifiers.new("Kal", "SOLIDIFY").thickness = 0.05
    bpy.ops.object.shade_smooth()
    kap.data.materials.append(kap_m)
    halka_m = malzeme("KapHalka", (1.0, 0.78, 0.3), rough=0.3, coat=0, alfa_emis=True, carpan=6.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.03, location=(0, -RY, Z_KAP + 0.4))
    kh = bpy.context.active_object
    kh.data.materials.append(halka_m)
    kh.color = (1.0, 0.78, 0.3, 0.4)
    kh.keyframe_insert("color", frame=1)
    fc_doldur(kh, "color", 3, parlama(zamanlar, [T_KAPA_DUS], 0.4, 3.5, 0.4))

    # Top
    tm = malzeme_top("Top", (1.0, 0.95, 0.85))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=48, ring_count=24, location=(0, -RY, 6))
    top = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    top.data.materials.append(tm)
    for yol in ("location", "rotation_euler", "scale"):
        top.keyframe_insert(yol, frame=1)
    zs, rs, ss = [], [], []
    for T in zamanlar:
        z, don, o = top_durum(T)
        zs.append(z)
        rs.append(don)
        ss.append(max(0.001, o))
    fc_doldur(top, "location", 2, zs)
    fc_doldur(top, "rotation_euler", 1, rs)
    for j in range(3):
        fc_doldur(top, "scale", j, ss)

    # Kapanış kıvılcımları: kaba düşüşte halka çevresinden yükselen ışıklar
    kvm = malzeme("Kivilcim", (1.0, 0.85, 0.4), rough=0.3, coat=0, emis=10.0)
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.15
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.03, subdivisions=2, location=(0, 0, 8))
        kv = bpy.context.active_object
        kv.data.materials.append(kvm)
        kv.keyframe_insert("location", frame=1)
        kv.keyframe_insert("scale", frame=1)
        xs, ys, zs, ol = [], [], [], []
        for T in zamanlar:
            dd = (T - T_KAPA_DUS) % SURE
            if dd < 0.7:
                u = dd / 0.7
                r = 0.42 + 0.6 * (1 - (1 - u) ** 2)
                xs.append(r * math.cos(a))
                ys.append(-RY + r * math.sin(a) * 0.6)
                zs.append(Z_KAP + 0.45 + 0.7 * u - 0.5 * u * u)
                ol.append((1 - u) ** 1.2)
            else:
                xs.append(0)
                ys.append(0)
                zs.append(9)
                ol.append(0.001)
        fc_doldur(kv, "location", 0, xs)
        fc_doldur(kv, "location", 1, ys)
        fc_doldur(kv, "location", 2, zs)
        for j in range(3):
            fc_doldur(kv, "scale", j, ol)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 36
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, -0.4, 1.85)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    co.keyframe_insert("location", frame=1)
    fc_doldur(co, "location", 0, [0.25 * math.sin(2 * math.pi * T / SURE) for T in zamanlar])
    fc_doldur(co, "location", 1, [-10.2] * len(zamanlar))
    fc_doldur(co, "location", 2, [5.6 + 0.06 * math.sin(4 * math.pi * T / SURE) for T in zamanlar])

    for ad_, en, boy, konum, rot in [
        ("Anahtar", 650, 4.0, (-3.5, -4.0, 6.5), (40, 0, -40)),
        ("Dolgu", 350, 4.0, (4.0, -3.5, 2.0), (75, 0, 50)),
        ("Arka", 350, 3.0, (0.0, 2.2, 1.0), (-70, 0, 180)),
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
    k = lambda t: round((t % SURE) * FPS) % KARE  # noqa: E731
    out = []
    gorulen = set()
    for o in OLAY:
        if o[0] == "carp":
            _, n, t, v = o
            nota = DISKLER[n][4]
            if n not in gorulen:
                gorulen.add(n)
                out.append({"kare": k(t), "tur": "nota", "nota": nota, "uzunluk": 0.3})
            else:
                out.append({"kare": k(t), "tur": "tik", "nota": nota, "guc": min(1.5, 0.4 + v / 2)})
        elif o[0] == "gec":
            out.append({"kare": k(o[2]), "tur": "zip", "nota": DISKLER[o[1]][4] * 2})
        elif o[0] == "dus":
            out.append({"kare": k(o[2]), "tur": "tik", "nota": DISKLER[o[1]][4] * 2, "guc": 1.2})
    for i, (t_, a_) in enumerate(KEPENK_ADIM[:-1]):
        out.append({"kare": k(t_), "tur": "tik", "nota": 2093.0, "guc": 0.6 + 0.08 * i})
    out.append({"kare": k(T_KAPANIS), "tur": "bonk"})
    out.append({"kare": k(T_KAPA_DUS), "tur": "final"})
    out.append({"kare": k(T_ACILIS[0]), "tur": "firlat"})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/halka_gecis")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=128)
    p.add_argument("--carpan", type=float, default=1.0)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--blend")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    for o in OLAY:
        print("  ", o[0], DISKLER[o[1]][0] if o[1] is not None else "", f"{o[2]:.3f}")
    print(f"  kepenk {KEP['ust']:.3f}-{KEP['alt']:.3f}  kapanış {T_KAPANIS:.2f} (%{100 * T_KAPANIS / SURE:.0f})"
          f"  kap {T_KAPA_DUS:.3f} (%{100 * T_KAPA_DUS / SURE:.0f})")
    # tüm diskler sırayla geçildi, top kepenkten kapanmadan önce ve açıklıktan geçti
    assert [o[1] for o in OLAY if o[0] in ("dus", "gec")] == list(range(len(DISKLER)))
    assert KEP["alt"] < T_KAPANIS and kepenk_acikligi(KEP["ust"]) > 2 * R + 0.05
    assert 0.8 <= T_KAPANIS / SURE <= 0.95 and 0.8 <= T_KAPA_DUS / SURE <= 0.95
    # döngü: ilk kare = son kare
    assert all(abs(x - y) < 1e-6 for x, y in zip(top_durum(0.0), top_durum(SURE)))
    assert abs(kepenk_acikligi(0.0) - kepenk_acikligi(SURE)) < 1e-6
    for i in range(len(DISKLER)):
        fark_ = (disk_aci(i, SURE) - disk_aci(i, 0.0)) / (2 * math.pi)
        assert abs(fark_ - round(fark_)) < 1e-9
    # ölü an yok: ardışık ses olayları arası ≤ 1 sn (döngü sarmalı dahil)
    kl = sorted({o["kare"] for o in olaylar()})
    araliklar = [b - a_ for a_, b in zip(kl, kl[1:])] + [kl[0] + KARE - kl[-1]]
    assert max(araliklar) <= FPS, araliklar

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
