"""
Pebbleton ortak sahne kütüphanesi: kil görünümlü oyuncak kasaba, karakterler, ışık, kamera.

Bölüm scriptleri (bolum_01.py ...) bu modülden parçaları çağırıp kendi animasyonunu yazar.
Her şey koddan üretilir: hazır model, doku veya stok görsel yok.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

FPS = 30


# ----------------------------------------------------------------------------- temel

def temizle():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(ad, renk, purluz=0.55, emisyon=None, emisyon_guc=0.0, metal=0.0):
    """Kil malzeme: mat, hafif yumuşak. renk = (r, g, b) 0-1 doğrusal."""
    if ad in bpy.data.materials:
        return bpy.data.materials[ad]
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = purluz
    b.inputs["Metallic"].default_value = metal
    if emisyon is not None:
        b.inputs["Emission Color"].default_value = (*emisyon, 1)
        b.inputs["Emission Strength"].default_value = emisyon_guc
    return m


def hex2lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def _nesne(ad, bm, malz, konum, ebeveyn=None, puruzsuz=False, bevel=0.0, seg=3):
    me = bpy.data.meshes.new(ad)
    bm.to_mesh(me)
    bm.free()
    if puruzsuz:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = konum
    if malz is not None:
        me.materials.append(malz)
    if bevel > 0:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width = bevel
        md.segments = seg
        md.limit_method = "ANGLE"
        o.modifiers.new("ws", "WEIGHTED_NORMAL")
        for p in me.polygons:
            p.use_smooth = True
    if ebeveyn is not None:
        o.parent = ebeveyn
    return o


def kutu(ad, boyut, konum, malz, bevel=0.06, ebeveyn=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= boyut[0]
        v.co.y *= boyut[1]
        v.co.z *= boyut[2]
    return _nesne(ad, bm, malz, konum, ebeveyn, bevel=min(bevel, min(boyut) * 0.45))


def kure(ad, yaricap, konum, malz, olcek=(1, 1, 1), ebeveyn=None, seg=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=yaricap)
    for v in bm.verts:
        v.co.x *= olcek[0]
        v.co.y *= olcek[1]
        v.co.z *= olcek[2]
    return _nesne(ad, bm, malz, konum, ebeveyn, puruzsuz=True)


def silindir(ad, yaricap, boy, konum, malz, eksen="Z", ebeveyn=None, r2=None, seg=28, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=yaricap,
                          radius2=yaricap if r2 is None else r2, depth=boy)
    if eksen != "Z":
        for v in bm.verts:
            x, y, z = v.co
            v.co = (z, y, x) if eksen == "X" else (x, z, y)
    o = _nesne(ad, bm, malz, konum, ebeveyn, bevel=bevel, seg=2)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def cati(ad, gen, der, yuk, konum, malz):
    """Beşik çatı: sırt X ekseni boyunca."""
    bm = bmesh.new()
    w, d = gen / 2, der / 2
    v = [bm.verts.new(p) for p in [(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0), (-w, 0, yuk), (w, 0, yuk)]]
    for f in [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]:
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _nesne(ad, bm, malz, konum, bevel=0.05, seg=2)


def bos(ad, konum=(0, 0, 0), ebeveyn=None):
    o = bpy.data.objects.new(ad, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = konum
    if ebeveyn is not None:
        o.parent = ebeveyn
    return o


def yazi(ad, metin, konum, boy, malz, rot=(math.radians(90), 0, 0), kalinlik=0.04):
    cu = bpy.data.curves.new(ad, "FONT")
    cu.body = metin
    cu.size = boy
    cu.extrude = kalinlik
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    try:
        cu.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf")
    except Exception:
        pass
    o = bpy.data.objects.new(ad, cu)
    bpy.context.scene.collection.objects.link(o)
    o.location = konum
    o.rotation_euler = rot
    o.data.materials.append(malz)
    return o


# ----------------------------------------------------------------------------- kasaba

PASTEL = ["#E8A0A0", "#F2C57C", "#9FC7E0", "#B5D99C", "#E9D5B7", "#C9A7D9", "#F0B08A", "#A8D8CF", "#D96C5F"]
YOL_YARI = 2.6        # yol yarı genişliği
KALDIRIM = 1.4


def kasaba(tohum=7):
    rnd = random.Random(tohum)
    asfalt = mat("asfalt", hex2lin("#4A4E57"), 0.8)
    kaldirim = mat("kaldirim", hex2lin("#CFC8BC"), 0.7)
    cimen = mat("cimen", hex2lin("#7FB069"), 0.75)
    beyaz = mat("cizgi", hex2lin("#F4F1EA"), 0.6)

    kutu("zemin", (140, 140, 0.2), (0, 0, -0.15), cimen, bevel=0)
    kutu("yol_x", (140, YOL_YARI * 2, 0.1), (0, 0, -0.03), asfalt, bevel=0)
    kutu("yol_y", (YOL_YARI * 2, 140, 0.1), (0, 0, -0.025), asfalt, bevel=0)

    # kaldırım şeritleri (köşeler hariç yolları çevreler)
    k = YOL_YARI + KALDIRIM / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            on = YOL_YARI + KALDIRIM
            kutu(f"kald_x_{sx}_{sy}", (60, KALDIRIM, 0.16), (sx * (30 + on + 0.02), sy * k, 0.05), kaldirim, 0.04)
            kutu(f"kald_y_{sx}_{sy}", (KALDIRIM, 60, 0.16), (sx * k, sy * (30 + on + 0.02), 0.05), kaldirim, 0.04)
            kutu(f"kose_{sx}_{sy}", (KALDIRIM, KALDIRIM, 0.16), (sx * k, sy * k, 0.05), kaldirim, 0.04)

    # yaya geçitleri + dur çizgileri
    for i in range(7):
        o = -YOL_YARI + 0.45 + i * 0.72
        for s in (-1, 1):
            kutu(f"zebra_y_{s}_{i}", (0.42, 1.6, 0.02), (o, s * (YOL_YARI + 1.3), 0.03), beyaz, 0.01)
            kutu(f"zebra_x_{s}_{i}", (1.6, 0.42, 0.02), (s * (YOL_YARI + 1.3), o, 0.03), beyaz, 0.01)
    for i in range(18):
        for s in (-1, 1):
            kutu(f"serit_x_{s}_{i}", (1.2, 0.12, 0.02), (s * (6 + i * 2.6), 0, 0.03), beyaz, 0.01)
            kutu(f"serit_y_{s}_{i}", (0.12, 1.2, 0.02), (0, s * (6 + i * 2.6), 0.03), beyaz, 0.01)

    # evler: X yolunun kuzeyi (kameraya bakan cepheler) ve Y yolunun iki yanı
    def ev_sirasi(bas, yon, eksen, taraf, adet, on):
        """eksen='x': X yolunun kuzeyi, cephe -Y. eksen='y': Y yolunun taraf (-1 batı, +1 doğu) yakası."""
        x = bas
        for n in range(adet):
            gen = rnd.uniform(2.6, 3.6)
            yuk = rnd.choice([4.2, 4.8, 5.6, 6.4])
            der = 4.0
            renk = hex2lin(rnd.choice(PASTEL))
            merkez = x + yon * gen / 2
            if eksen == "x":
                ev(f"ev_x_{bas:.0f}_{n}", (merkez, on + der / 2, 0), gen, der, yuk, renk, 0.0, rnd)
            else:
                rz = math.radians(90 if taraf == -1 else -90)
                ev(f"ev_y_{taraf}_{n}", (taraf * (on + der / 2), merkez, 0), gen, der, yuk, renk, rz, rnd)
            x += yon * (gen + 0.05)

    on = YOL_YARI + KALDIRIM
    ev_sirasi(-on, -1, "x", 0, 9, on)       # sol arka
    ev_sirasi(on, 1, "x", 0, 9, on)         # sağ arka
    ev_sirasi(on + 4.3, 1, "y", -1, 7, on)  # Y yolu batı yakası
    ev_sirasi(on + 4.3, 1, "y", 1, 7, on)   # Y yolu doğu yakası

    # ön köşeler: küçük park, ağaçlar, bank
    for i, (x, y) in enumerate([(-6.5, -6), (-10, -5.2), (-5.2, -10), (7.5, -7.5), (11, -5.4), (-14, -6.5)]):
        agac(f"agac_{i}", (x, y, 0), rnd.uniform(0.85, 1.25), rnd)
    bank("bank", (-6.2, -4.6, 0.12))

    # gökyüzü bulutları (uzakta, büyük, yumuşak)
    bulut_m = mat("bulut", (0.95, 0.96, 1.0), 0.9)
    for i, (x, z, s) in enumerate([(-16, 17, 3.0), (9, 21, 3.6), (24, 15, 2.6), (-3, 27, 2.4)]):
        for j in range(6):
            kure(f"bulut_{i}_{j}", s * rnd.uniform(0.6, 1.0),
                 (x + rnd.uniform(-1.6, 1.6) * s, 75 + rnd.uniform(-2, 2), z + rnd.uniform(-0.5, 0.6) * s),
                 bulut_m, olcek=(1.3, 0.9, 1.0))


def ev(ad, konum, gen, der, yuk, renk, rot_z, rnd):
    """Kil ev: gövde + beşik çatı + pencereler + kapı. Yerel cephe -Y'ye bakar, rot_z ile döner."""
    kok = bos(ad, konum)
    kok.rotation_euler.z = rot_z
    govde_m = mat(f"duvar_{renk}", renk, 0.65)
    kutu(f"{ad}_govde", (gen, der, yuk), (0, 0, yuk / 2), govde_m, 0.08, kok)
    catim = mat(rnd.choice(["cati_kiremit", "cati_gri", "cati_koyu"]), hex2lin(rnd.choice(["#B5533C", "#6E6A75", "#8C4A3A"])), 0.7)
    c = cati(f"{ad}_cati", gen + 0.3, der + 0.5, rnd.uniform(1.2, 1.9), (0, 0, yuk), catim)
    c.parent = kok
    cam = mat("cam", hex2lin("#3B4A63"), 0.15)
    cerceve = mat("cerceve", hex2lin("#F7F3EA"), 0.6)
    katlar = int((yuk - 1.2) // 1.5)
    sutun = 2 if gen < 3.1 else 3
    for k in range(katlar):
        z = 1.9 + k * 1.5
        for s in range(sutun):
            x = (s - (sutun - 1) / 2) * (gen / sutun)
            if k == 0 and s == sutun // 2:
                continue
            kutu(f"{ad}_cerc_{k}_{s}", (0.62, 0.1, 0.84), (x, -der / 2 - 0.03, z), cerceve, 0.03, kok)
            kutu(f"{ad}_cam_{k}_{s}", (0.48, 0.1, 0.7), (x, -der / 2 - 0.07, z), cam, 0.02, kok)
    kapi_m = mat(f"kapi_{rnd.randint(0, 3)}", hex2lin(rnd.choice(["#2F5D50", "#7A3B3B", "#2E4A7D", "#5B4636"])), 0.6)
    kutu(f"{ad}_kapi", (0.75, 0.12, 1.5), (0, -der / 2 - 0.04, 0.85), kapi_m, 0.04, kok)
    kutu(f"{ad}_basamak", (1.1, 0.4, 0.15), (0, -der / 2 - 0.2, 0.08), mat("tas", hex2lin("#BDB5A8"), 0.8), 0.03, kok)
    return kok


def agac(ad, konum, olcek, rnd):
    kok = bos(ad, konum)
    kok.scale = (olcek,) * 3
    silindir(f"{ad}_govde", 0.16, 1.6, (0, 0, 0.8), mat("kabuk", hex2lin("#7A5638"), 0.8), ebeveyn=kok)
    yaprak = mat(f"yaprak_{rnd.randint(0, 2)}", hex2lin(rnd.choice(["#5E9E4F", "#6FAF5A", "#4F8B45"])), 0.7)
    for i in range(4):
        kure(f"{ad}_yap_{i}", rnd.uniform(0.65, 0.95),
             (rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45), 2.2 + rnd.uniform(0, 0.9)), yaprak, ebeveyn=kok, seg=24)
    return kok


def bank(ad, konum):
    kok = bos(ad, konum)
    ahsap = mat("bank_ahsap", hex2lin("#B07A4A"), 0.7)
    demir = mat("demir", hex2lin("#2E3138"), 0.5)
    kutu(f"{ad}_otur", (1.8, 0.5, 0.08), (0, 0, 0.5), ahsap, 0.03, kok)
    kutu(f"{ad}_sirt", (1.8, 0.08, 0.4), (0, 0.24, 0.8), ahsap, 0.03, kok)
    for sx in (-0.75, 0.75):
        kutu(f"{ad}_ayak_{sx}", (0.08, 0.45, 0.5), (sx, 0, 0.25), demir, 0.02, kok)
    return kok


# ----------------------------------------------------------------------------- nesneler

def trafik_lambasi(ad, konum, yon_z=0.0):
    """Dönen: (kök, {'kirmizi','sari','yesil'}: Principled düğümü)."""
    kok = bos(ad, konum)
    kok.rotation_euler.z = yon_z
    koyu = mat("lamba_govde", hex2lin("#2B2F36"), 0.45)
    silindir(f"{ad}_direk", 0.09, 3.0, (0, 0, 1.5), koyu, ebeveyn=kok)
    kutu(f"{ad}_kutu", (0.55, 0.42, 1.45), (0, 0, 3.35), mat("lamba_sari_govde", hex2lin("#F2C230"), 0.5), 0.1, kok)
    lambalar = {}
    for i, (isim, renk) in enumerate([("kirmizi", "#FF3B30"), ("sari", "#FFB300"), ("yesil", "#34C759")]):
        m = bpy.data.materials.new(f"{ad}_{isim}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        c = hex2lin(renk)
        b.inputs["Base Color"].default_value = (c[0] * 0.25, c[1] * 0.25, c[2] * 0.25, 1)
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = 0.0
        b.inputs["Roughness"].default_value = 0.3
        kure(f"{ad}_{isim}", 0.15, (0, -0.2, 3.8 - i * 0.44), m, olcek=(1, 0.5, 1), ebeveyn=kok)
        kutu(f"{ad}_siper_{i}", (0.38, 0.18, 0.06), (0, -0.28, 3.97 - i * 0.44), koyu, 0.02, kok)
        lambalar[isim] = b
    return kok, lambalar


def lamba_anahtar(lambalar, kare, acik, guc=9.0):
    """Verilen karede tek lambayı yakar, diğerlerini söndürür (anında geçiş)."""
    for isim, b in lambalar.items():
        inp = b.inputs["Emission Strength"]
        inp.default_value = guc if isim == acik else 0.0
        inp.keyframe_insert("default_value", frame=kare)
    # çağıran tüm anahtarlar bitince sabit_enterpolasyon(malzeme.node_tree) çağırmalı


def araba(ad, renk_hex, konum, yon_z=0.0):
    """Tombul oyuncak araba. Kök: yerde, +Y'ye bakar (yon_z ile döner). Dönen: (kök, gövde)."""
    kok = bos(ad, konum)
    kok.rotation_euler.z = yon_z
    govde = bos(f"{ad}_govde_kok", (0, 0, 0), kok)  # gövde eğilmesi (fren) için ayrı pivot
    boya = mat(f"boya_{renk_hex}", hex2lin(renk_hex), 0.35)
    cam = mat("araba_cam", hex2lin("#2C3A4F"), 0.1)
    lastik = mat("lastik", hex2lin("#1E1F22"), 0.8)
    jant = mat("jant", hex2lin("#D9D9D9"), 0.4)
    kutu(f"{ad}_alt", (1.7, 3.2, 0.75), (0, 0, 0.62), boya, 0.28, govde)
    kutu(f"{ad}_kabin", (1.45, 1.8, 0.75), (0, -0.2, 1.25), boya, 0.3, govde)
    kutu(f"{ad}_cam_on", (1.25, 0.1, 0.5), (0, 0.72, 1.28), cam, 0.06, govde).rotation_euler.x = math.radians(-28)
    kutu(f"{ad}_cam_yan", (1.5, 1.4, 0.45), (0, -0.25, 1.3), cam, 0.12, govde)
    fener = mat("fener", (1, 0.95, 0.8), 0.2, emisyon=(1, 0.95, 0.8), emisyon_guc=2.0)
    stop = mat("stop", hex2lin("#D02A2A"), 0.3, emisyon=hex2lin("#FF2020"), emisyon_guc=0.5)
    for sx in (-0.55, 0.55):
        kure(f"{ad}_far_{sx}", 0.16, (sx, 1.58, 0.75), fener, olcek=(1, 0.5, 1), ebeveyn=govde)
        kutu(f"{ad}_stop_{sx}", (0.35, 0.08, 0.18), (sx, -1.6, 0.8), stop, 0.04, govde)
    for sx in (-0.82, 0.82):
        for sy in (-1.05, 1.05):
            silindir(f"{ad}_tek_{sx}_{sy}", 0.36, 0.3, (sx, sy, 0.36), lastik, eksen="X", ebeveyn=kok, bevel=0.06)
            silindir(f"{ad}_jant_{sx}_{sy}", 0.18, 0.32, (sx, sy, 0.36), jant, eksen="X", ebeveyn=kok)
    return kok, govde


# ----------------------------------------------------------------------------- karakterler

def _gozler(ad, ebeveyn, z, y, ara, boy, beyaz_m, siyah_m):
    for s in (-1, 1):
        kure(f"{ad}_goz_{s}", boy, (s * ara, y, z), beyaz_m, olcek=(1, 0.6, 1.1), ebeveyn=ebeveyn, seg=20)
        kure(f"{ad}_bebek_{s}", boy * 0.5, (s * ara, y - boy * 0.5, z - boy * 0.05), siyah_m, olcek=(1, 0.6, 1), ebeveyn=ebeveyn, seg=16)


def nana_pearl(ad="nana", konum=(0, 0, 0)):
    """Nana Pearl, 87: mor hırka, beyaz topuz, kocaman gözlük, kırmızı akülü scooter.
    Kök +Y'ye bakar. Dönen: (kök, baş)."""
    kok = bos(ad, konum)
    ten = mat("ten_acik", hex2lin("#F2C6A5"), 0.55)
    hirka = mat("hirka_mor", hex2lin("#8E5BB5"), 0.75)
    sac = mat("sac_beyaz", hex2lin("#F4F2EE"), 0.8)
    siyah = mat("siyah", hex2lin("#151515"), 0.4)
    beyaz = mat("goz_beyaz", (0.95, 0.95, 0.95), 0.3)
    kirmizi = mat("scooter_kirmizi", hex2lin("#D63A3A"), 0.3)
    krom = mat("krom", hex2lin("#C9CED6"), 0.25, metal=0.8)
    lastik = mat("lastik", hex2lin("#1E1F22"), 0.8)
    yanak = mat("yanak", hex2lin("#E58E8E"), 0.6)

    # scooter (+Y ileri)
    kutu(f"{ad}_taban", (0.75, 1.5, 0.22), (0, 0.05, 0.34), kirmizi, 0.1, kok)
    kutu(f"{ad}_koltuk", (0.62, 0.55, 0.2), (0, -0.25, 0.78), mat("koltuk", hex2lin("#2D2D33"), 0.6), 0.08, kok)
    silindir(f"{ad}_koltuk_ayak", 0.06, 0.35, (0, -0.25, 0.55), krom, ebeveyn=kok)
    k = silindir(f"{ad}_kolon", 0.06, 0.95, (0, 0.72, 0.78), krom, ebeveyn=kok)
    k.rotation_euler.x = math.radians(-18)
    silindir(f"{ad}_gidon", 0.04, 0.6, (0, 0.85, 1.22), krom, eksen="X", ebeveyn=kok)
    kutu(f"{ad}_sepet", (0.5, 0.35, 0.3), (0, 0.98, 1.0), mat("sepet", hex2lin("#C99A5B"), 0.8), 0.05, kok)
    kure(f"{ad}_baget", 0.07, (0.1, 1.0, 1.25), mat("ekmek", hex2lin("#D9A35B"), 0.7), olcek=(1, 1, 4), ebeveyn=kok).rotation_euler.x = math.radians(-20)
    for sx, sy in [(-0.34, -0.5), (0.34, -0.5), (0, 0.65)]:
        silindir(f"{ad}_tek_{sx}_{sy}", 0.17, 0.12, (sx, sy, 0.17), lastik, eksen="X", ebeveyn=kok, bevel=0.03)

    # gövde
    kure(f"{ad}_govde", 0.36, (0, -0.2, 1.18), hirka, olcek=(1, 0.85, 1.15), ebeveyn=kok)
    for s in (-1, 1):
        kol = silindir(f"{ad}_kol_{s}", 0.09, 0.62, (s * 0.25, 0.25, 1.22), hirka, eksen="Y", ebeveyn=kok)
        kol.rotation_euler.x = math.radians(10)
        kure(f"{ad}_el_{s}", 0.08, (s * 0.25, 0.83, 1.22), ten, ebeveyn=kok)
        kure(f"{ad}_bacak_{s}", 0.13, (s * 0.15, 0.25, 0.68), mat("etek", hex2lin("#5C6E8C"), 0.8), olcek=(1, 2.2, 0.9), ebeveyn=kok)

    # baş (ayrı pivot: başını çevirebilsin)
    bas = bos(f"{ad}_bas", (0, -0.15, 1.72), kok)
    kure(f"{ad}_kafa", 0.34, (0, 0, 0), ten, ebeveyn=bas)
    kure(f"{ad}_sac", 0.355, (0, -0.04, 0.06), sac, olcek=(1, 1, 0.9), ebeveyn=bas)
    kure(f"{ad}_topuz", 0.17, (0, -0.12, 0.38), sac, ebeveyn=bas)
    kure(f"{ad}_burun", 0.07, (0, 0.33, -0.04), ten, ebeveyn=bas)
    for s in (-1, 1):
        kure(f"{ad}_yanak_{s}", 0.07, (s * 0.2, 0.26, -0.1), yanak, olcek=(1, 0.5, 0.7), ebeveyn=bas)
    _gozler(ad, bas, 0.05, 0.31, 0.12, 0.075, beyaz, siyah)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.022, location=(0, 0, 0))
        g = bpy.context.active_object
        g.name = f"{ad}_gozluk_{s}"
        g.data.materials.append(siyah)
        g.parent = bas
        g.location = (s * 0.13, 0.33, 0.05)
        g.rotation_euler.x = math.radians(90)
    kutu(f"{ad}_kopru", (0.06, 0.03, 0.03), (0, 0.35, 0.07), siyah, 0.01, bas)
    # kaşlar: hafif çatık (kararlı)
    for s in (-1, 1):
        k = kutu(f"{ad}_kas_{s}", (0.14, 0.04, 0.035), (s * 0.13, 0.33, 0.21), sac, 0.015, bas)
        k.rotation_euler.y = math.radians(s * 14)
    return kok, bas


def guvercin(ad="reginald", konum=(0, 0, 0), olcek=1.0):
    """Sir Reginald: kasabanın gerçek yöneticisi. Kök +Y'ye bakar. Dönen: (kök, baş)."""
    kok = bos(ad, konum)
    kok.scale = (olcek,) * 3
    gri = mat("guv_gri", hex2lin("#8F97A6"), 0.7)
    koyu = mat("guv_koyu", hex2lin("#5B6270"), 0.7)
    yesil = mat("guv_boyun", hex2lin("#4F9A84"), 0.35, metal=0.3)
    turuncu = mat("gaga", hex2lin("#E8A23C"), 0.5)
    siyah = mat("siyah", hex2lin("#151515"), 0.4)
    beyaz = mat("goz_beyaz", (0.95, 0.95, 0.95), 0.3)
    kure(f"{ad}_govde", 0.22, (0, -0.05, 0.22), gri, olcek=(0.9, 1.35, 0.9), ebeveyn=kok)
    for s in (-1, 1):
        k = kure(f"{ad}_kanat_{s}", 0.13, (s * 0.17, -0.1, 0.25), koyu, olcek=(0.4, 1.4, 0.8), ebeveyn=kok)
    kure(f"{ad}_kuyruk", 0.1, (0, -0.38, 0.22), koyu, olcek=(1, 1.4, 0.4), ebeveyn=kok)
    kure(f"{ad}_boyun", 0.15, (0, 0.14, 0.36), yesil, ebeveyn=kok)
    bas = bos(f"{ad}_bas", (0, 0.2, 0.5), kok)
    kure(f"{ad}_kafa", 0.13, (0, 0, 0), gri, ebeveyn=bas)
    g = silindir(f"{ad}_gaga", 0.04, 0.12, (0, 0.15, -0.02), turuncu, eksen="Y", r2=0.005, ebeveyn=bas)
    _gozler(ad, bas, 0.03, 0.08, 0.085, 0.05, beyaz, siyah)
    for s in (-1, 1):
        silindir(f"{ad}_ayak_{s}", 0.02, 0.1, (s * 0.07, 0, 0.03), turuncu, ebeveyn=kok)
    return kok, bas


def kasabali(ad, konum, renk_hex, ten_hex="#E9B48F", boy=1.0, sapka=None):
    """Arka plan kasabalısı: fasulye gövde, büyük baş. Kök +Y'ye bakar."""
    kok = bos(ad, konum)
    kok.scale = (boy,) * 3
    govde_m = mat(f"giysi_{renk_hex}", hex2lin(renk_hex), 0.7)
    ten = mat(f"ten_{ten_hex}", hex2lin(ten_hex), 0.55)
    siyah = mat("siyah", hex2lin("#151515"), 0.4)
    beyaz = mat("goz_beyaz", (0.95, 0.95, 0.95), 0.3)
    kure(f"{ad}_govde", 0.32, (0, 0, 0.55), govde_m, olcek=(1, 0.85, 1.5), ebeveyn=kok)
    bas = bos(f"{ad}_bas", (0, 0, 1.3), kok)
    kure(f"{ad}_kafa", 0.3, (0, 0, 0), ten, ebeveyn=bas)
    _gozler(ad, bas, 0.04, 0.27, 0.1, 0.065, beyaz, siyah)
    if sapka == "silindir":
        silindir(f"{ad}_sapka", 0.2, 0.42, (0, 0, 0.42), siyah, ebeveyn=bas)
        silindir(f"{ad}_sapka_kenar", 0.32, 0.04, (0, 0, 0.22), siyah, ebeveyn=bas)
    elif sapka == "kasket":
        kure(f"{ad}_kasket", 0.31, (0, 0, 0.08), mat("kasket", hex2lin("#4B5D3A"), 0.8), olcek=(1, 1, 0.55), ebeveyn=bas)
    else:
        kure(f"{ad}_sac", 0.31, (0, -0.04, 0.06), mat(f"sac_{renk_hex}", hex2lin("#5A3A28"), 0.8), olcek=(1, 1, 0.8), ebeveyn=bas)
    return kok, bas


# ----------------------------------------------------------------------------- ışık, kamera, render

def isik_ve_dunya(gunes_rot=(50, 0, 38), gunes_guc=4.8, gunes_renk=(1.0, 0.93, 0.82), gok=(0.22, 0.48, 1.0), gok_guc=1.0):
    w = bpy.data.worlds.new("dunya")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*gok, 1)
    bg.inputs["Strength"].default_value = gok_guc
    gd = bpy.data.lights.new("gunes", "SUN")
    gd.energy = gunes_guc
    gd.color = gunes_renk
    gd.angle = math.radians(4)
    g = bpy.data.objects.new("gunes", gd)
    bpy.context.scene.collection.objects.link(g)
    g.rotation_euler = tuple(math.radians(a) for a in gunes_rot)
    return g


def kamera(konum, hedef, lens=32):
    cd = bpy.data.cameras.new("kamera")
    cd.lens = lens
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    k = bpy.data.objects.new("kamera", cd)
    bpy.context.scene.collection.objects.link(k)
    k.location = konum
    h = bos("kamera_hedef", hedef)
    c = k.constraints.new("TRACK_TO")
    c.target = h
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    bpy.context.scene.camera = k
    return k, h


def render_ayar(kare, carpan=0.5, ornek=24):
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = kare
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.render.use_persistent_data = True
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"


def anahtar(obj, kare, **ozellik):
    """anahtar(o, 30, location=(..), rotation_euler=(..))"""
    for k, v in ozellik.items():
        setattr(obj, k, v)
        obj.keyframe_insert(k, frame=kare)


def fcurveler(idblock):
    ad = idblock.animation_data
    if ad is None or ad.action is None:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def sabit_enterpolasyon(idblock):
    for fc in fcurveler(idblock):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"
