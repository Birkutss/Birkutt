"""
Pebbleton sahne kütüphanesi v2: tuğla Hollanda cepheli kasaba, kaldırım taşı, bisiklet yolu,
sokak eşyaları, metaball bulutlar, karakterler; gündüz ve "anomali" (bilimkurgu) ışık düzenleri.

Bölüm scriptleri (bolum_XX.py, afis_s1.py) bu modülden parçaları çağırıp kendi animasyonunu yazar.
Her şey koddan üretilir: hazır model, doku veya stok görsel yok (tuğla, taş, tente desenleri prosedürel).
"""
import math
import random

import bmesh
import bpy

FPS = 30

YOL_YARI = 3.6        # yol yarı genişliği (2.6 araç şeridi + 1.0 bisiklet yolu)
ARAC_YARI = 2.6
KALDIRIM = 2.3
ON = YOL_YARI + KALDIRIM   # evlerin cephe hattı


# ============================================================================= temel

def temizle():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex2lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def _yeni_mat(ad):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def mat(ad, renk, purluz=0.55, emisyon=None, emisyon_guc=0.0, metal=0.0, coat=0.0):
    """Düz renk kil/plastik malzeme. renk: doğrusal (r,g,b) ya da '#hex'."""
    if ad in bpy.data.materials:
        return bpy.data.materials[ad]
    if isinstance(renk, str):
        renk = hex2lin(renk)
    m, _, _, b = _yeni_mat(ad)
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = purluz
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emisyon is not None:
        if isinstance(emisyon, str):
            emisyon = hex2lin(emisyon)
        b.inputs["Emission Color"].default_value = (*emisyon, 1)
        b.inputs["Emission Strength"].default_value = emisyon_guc
    return m


def _vektor(nodes, links, duzlem, olcek=1.0):
    """Nesne koordinatından 2B desen vektörü. 'dikey': (x+y, z) duvarlar için; 'yatay': (x, y) zemin için."""
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs[0])
    comb = nodes.new("ShaderNodeCombineXYZ")
    if duzlem == "dikey":
        add = nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        links.new(sep.outputs["X"], add.inputs[0])
        links.new(sep.outputs["Y"], add.inputs[1])
        links.new(add.outputs[0], comb.inputs["X"])
        links.new(sep.outputs["Z"], comb.inputs["Y"])
    else:
        links.new(sep.outputs["X"], comb.inputs["X"])
        links.new(sep.outputs["Y"], comb.inputs["Y"])
    return comb.outputs[0]


def tugla(ad, renk, harc="#D8D2C6", duzlem="dikey", olcek=1.6, tugla_gen=0.5, sira=0.2,
          harc_kalin=0.018, ton=0.14, purluz=0.8, kabartma=0.45):
    """Prosedürel tuğla / parke taşı (Brick Texture + kabartma + renk gürültüsü)."""
    if ad in bpy.data.materials:
        return bpy.data.materials[ad]
    if isinstance(renk, str):
        renk = hex2lin(renk)
    if isinstance(harc, str):
        harc = hex2lin(harc)
    m, nodes, links, b = _yeni_mat(ad)
    vec = _vektor(nodes, links, duzlem)
    br = nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5
    links.new(vec, br.inputs["Vector"])
    br.inputs["Color1"].default_value = (*[c * (1 + ton) for c in renk], 1)
    br.inputs["Color2"].default_value = (*[c * (1 - ton) for c in renk], 1)
    br.inputs["Mortar"].default_value = (*harc, 1)
    br.inputs["Scale"].default_value = olcek
    br.inputs["Mortar Size"].default_value = harc_kalin
    br.inputs["Mortar Smooth"].default_value = 0.2
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Brick Width"].default_value = tugla_gen
    br.inputs["Row Height"].default_value = sira
    # ince gürültü: tuğla yüzeyine yaşanmışlık
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    links.new(vec, nz.inputs["Vector"])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.18
    links.new(br.outputs["Color"], mix.inputs["A"])
    links.new(nz.outputs["Color"], mix.inputs["B"])
    links.new(mix.outputs["Result"], b.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Strength"].default_value = kabartma
    bump.inputs["Distance"].default_value = 0.02
    links.new(br.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = purluz
    return m


def asfalt(ad, renk="#3E4249", ton=0.25):
    if ad in bpy.data.materials:
        return bpy.data.materials[ad]
    m, nodes, links, b = _yeni_mat(ad)
    vec = _vektor(nodes, links, "yatay")
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.2
    nz.inputs["Detail"].default_value = 8
    links.new(vec, nz.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    c = hex2lin(renk)
    ramp.color_ramp.elements[0].color = (*[x * (1 - ton) for x in c], 1)
    ramp.color_ramp.elements[1].color = (*[x * (1 + ton) for x in c], 1)
    links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    return m


def cizgili(ad, r1, r2, olcek=6.0):
    """Tente kumaşı: dikey şeritler."""
    if ad in bpy.data.materials:
        return bpy.data.materials[ad]
    m, nodes, links, b = _yeni_mat(ad)
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs[0])
    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = olcek
    links.new(sep.outputs["X"], mul.inputs[0])
    fr = nodes.new("ShaderNodeMath")
    fr.operation = "PINGPONG"
    fr.inputs[1].default_value = 1.0
    links.new(mul.outputs[0], fr.inputs[0])
    gt = nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.5
    links.new(fr.outputs[0], gt.inputs[0])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*hex2lin(r1), 1)
    mix.inputs["B"].default_value = (*hex2lin(r2), 1)
    links.new(gt.outputs[0], mix.inputs["Factor"])
    links.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    return m


def isik_mat(ad, renk, guc, baz="#222222"):
    """Lamba / pencere ışığı: anahtarlanabilir emisyon."""
    m, _, _, b = _yeni_mat(ad)
    b.inputs["Base Color"].default_value = (*hex2lin(baz), 1)
    b.inputs["Emission Color"].default_value = (*hex2lin(renk), 1)
    b.inputs["Emission Strength"].default_value = guc
    b.inputs["Roughness"].default_value = 0.3
    return m


# ============================================================================= geometri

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


def kutu(ad, boyut, konum, malz, bevel=0.04, ebeveyn=None, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= boyut[0]
        v.co.y *= boyut[1]
        v.co.z *= boyut[2]
    return _nesne(ad, bm, malz, konum, ebeveyn, bevel=min(bevel, min(boyut) * 0.45), seg=seg)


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


def halka(ad, R, r, konum, malz, ebeveyn=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=40, minor_segments=12)
    o = bpy.context.active_object
    o.name = ad
    o.data.materials.append(malz)
    for p in o.data.polygons:
        p.use_smooth = True
    if ebeveyn is not None:
        o.parent = ebeveyn
    o.location = konum
    return o


def prizma(ad, gen, der, yuk, konum, malz, ebeveyn=None):
    """Beşik çatı prizması: sırt Y ekseni boyunca (Hollanda evi: üçgen cephe sokağa bakar)."""
    bm = bmesh.new()
    w, d = gen / 2, der / 2
    v = [bm.verts.new(p) for p in [(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0), (0, -d, yuk), (0, d, yuk)]]
    for f in [(0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)]:
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _nesne(ad, bm, malz, konum, ebeveyn, bevel=0.03, seg=1)


def bos(ad, konum=(0, 0, 0), ebeveyn=None):
    o = bpy.data.objects.new(ad, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = konum
    if ebeveyn is not None:
        o.parent = ebeveyn
    return o


_bulut_doku = None


def yumru(ad, yaricap, konum, malz, ebeveyn=None, guc=0.22, olcek=(1, 1, 1)):
    """Pürüzlü ikosfer (ağaç yaprağı, çalı): Displace + Clouds dokusu."""
    global _bulut_doku
    if _bulut_doku is None:
        _bulut_doku = bpy.data.textures.new("yumru_doku", "CLOUDS")
        _bulut_doku.noise_scale = 0.35
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=yaricap)
    for v in bm.verts:
        v.co.x *= olcek[0]
        v.co.y *= olcek[1]
        v.co.z *= olcek[2]
    o = _nesne(ad, bm, malz, konum, ebeveyn, puruzsuz=True)
    d = o.modifiers.new("yumru", "DISPLACE")
    d.texture = _bulut_doku
    d.strength = guc * yaricap
    d.texture_coords = "GLOBAL"
    return o


def yazi(ad, metin, konum, boy, malz, rot=(math.radians(90), 0, 0), kalinlik=0.03, ebeveyn=None):
    cu = bpy.data.curves.new(ad, "FONT")
    cu.body = metin
    cu.size = boy
    cu.extrude = kalinlik
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    try:
        cu.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", check_existing=True)
    except Exception:
        pass
    o = bpy.data.objects.new(ad, cu)
    bpy.context.scene.collection.objects.link(o)
    o.location = konum
    o.rotation_euler = rot
    o.data.materials.append(malz)
    if ebeveyn is not None:
        o.parent = ebeveyn
    return o


# ============================================================================= kasaba

TUGLA_RENK = ["#9E4A36", "#8A3E2E", "#B0583F", "#7A3A2C", "#A65B43", "#6E3328"]
SIVA_RENK = ["#E9DCC4", "#F2E6D0", "#D9C7A8", "#EBD3C4", "#C9D6D9"]
TENTE = [("#2F6FB5", "#F4F1EA"), ("#C8423A", "#F4F1EA"), ("#2F8A5B", "#F4F1EA"), ("#E0A22E", "#F4F1EA")]
DUKKAN = ["BAKERY", "BOOKS", "CAFÉ", "FLOWERS", "TOYS", "HARDWARE", "TEA", "POST"]


def kasaba(tohum=7, sokak_lambasi_acik=False, pencere_isigi=0.0):
    """Kavşak ve dört yöne uzanan sokaklar. pencere_isigi>0: gece için bazı pencereler yanar."""
    rnd = random.Random(tohum)
    yol = asfalt("asfalt")
    bisiklet = asfalt("bisiklet_yolu", "#9C3B34", 0.15)
    kaldirim = tugla("kaldirim_tasi", "#A9A39A", harc="#6F6B66", duzlem="yatay", olcek=3.2,
                     tugla_gen=0.5, sira=0.5, harc_kalin=0.03, ton=0.12, kabartma=0.6)
    bordur = mat("bordur", "#C9C4BB", 0.7)
    beyaz = mat("cizgi", "#F4F1EA", 0.6)
    cimen = mat("cimen", "#6FA35A", 0.8)

    kutu("zemin", (220, 220, 0.2), (0, 0, -0.16), cimen, bevel=0)
    kutu("yol_x", (220, YOL_YARI * 2, 0.1), (0, 0, -0.05), yol, bevel=0)
    kutu("yol_y", (YOL_YARI * 2, 220, 0.1), (0, 0, -0.049), yol, bevel=0)

    # bisiklet yolları (kırmızı şerit) + kesikli beyaz ayraç
    for s in (-1, 1):
        for eks in ("x", "y"):
            for k in (-1, 1):
                uz = 100
                merkez = k * (YOL_YARI + 2.6 + uz / 2)
                konum_ = (merkez, s * (ARAC_YARI + 0.5), -0.0) if eks == "x" else (s * (ARAC_YARI + 0.5), merkez, -0.0)
                boyut = (uz, 1.0, 0.012) if eks == "x" else (1.0, uz, 0.012)
                kutu(f"bis_{eks}_{s}_{k}", boyut, konum_, bisiklet, 0)

    # kaldırımlar: dört köşe bloğu (yolların arasında kalan çeyrek düzlemlerin yol kenarı)
    for sx in (-1, 1):
        for sy in (-1, 1):
            kutu(f"kald_{sx}_{sy}", (100, 100, 0.18), (sx * (YOL_YARI + 50), sy * (YOL_YARI + 50), 0.04), kaldirim, 0.0)
            kutu(f"bordur_x_{sx}_{sy}", (100, 0.22, 0.2), (sx * (YOL_YARI + 50), sy * (YOL_YARI + 0.11), 0.05), bordur, 0.03)
            kutu(f"bordur_y_{sx}_{sy}", (0.22, 100, 0.2), (sx * (YOL_YARI + 0.11), sy * (YOL_YARI + 50), 0.05), bordur, 0.03)

    # yaya geçitleri, dur çizgileri, şerit çizgisi
    n = 9
    for i in range(n):
        o = -YOL_YARI + 0.45 + i * (2 * YOL_YARI - 0.9) / (n - 1)
        for s in (-1, 1):
            kutu(f"zebra_y_{s}_{i}", (0.5, 2.0, 0.02), (o, s * (YOL_YARI + 1.4), 0.02), beyaz, 0.01)
            kutu(f"zebra_x_{s}_{i}", (2.0, 0.5, 0.02), (s * (YOL_YARI + 1.4), o, 0.02), beyaz, 0.01)
    for s in (-1, 1):
        kutu(f"dur_y_{s}", (ARAC_YARI, 0.3, 0.02), (s * -ARAC_YARI / 2, s * (YOL_YARI + 2.8), 0.02), beyaz, 0.01)
    for i in range(30):
        for s in (-1, 1):
            kutu(f"serit_x_{s}_{i}", (1.4, 0.13, 0.02), (s * (8 + i * 3.2), 0, 0.02), beyaz, 0.01)
            kutu(f"serit_y_{s}_{i}", (0.13, 1.4, 0.02), (0, s * (8 + i * 3.2), 0.02), beyaz, 0.01)
            if i % 2 == 0:
                kutu(f"bisc_x_{s}_{i}", (0.7, 0.08, 0.02), (s * (8 + i * 1.6), ARAC_YARI, 0.02), beyaz, 0.01)
                kutu(f"bisc_x2_{s}_{i}", (0.7, 0.08, 0.02), (s * (8 + i * 1.6), -ARAC_YARI, 0.02), beyaz, 0.01)

    # ev sıraları
    def sira(bas, yon, adet, eksen, taraf):
        x = bas
        for n_ in range(adet):
            gen = rnd.choice([3.4, 3.8, 4.2, 4.6, 5.2])
            kat = rnd.choice([3, 3, 4, 4, 5])
            merkez = x + yon * gen / 2
            if eksen == "x":   # X yolunun kuzeyi/güneyi, cephe yola bakar
                rz = 0.0 if taraf == 1 else math.pi
                konum_ = (merkez, taraf * (ON + 5), 0)
            else:              # Y yolunun batı/doğu yakası
                rz = math.radians(90) if taraf == -1 else math.radians(-90)
                konum_ = (taraf * (ON + 5), merkez, 0)
            hollanda_evi(f"ev_{eksen}_{taraf}_{bas:.0f}_{n_}", konum_, rz, gen, 10, kat, rnd,
                         dukkan=(rnd.random() < 0.45), pencere_isigi=pencere_isigi)
            x += yon * (gen + 0.02)

    sira(-ON, -1, 12, "x", 1)
    sira(ON, 1, 12, "x", 1)
    sira(ON + 10.2, 1, 12, "y", -1)
    sira(ON + 10.2, 1, 12, "y", 1)

    # sokak eşyaları
    for i, y in enumerate([9, 17, 25, 33, 41]):
        for s in (-1, 1):
            agac(f"agac_y_{s}_{i}", (s * (YOL_YARI + 1.1), y, 0.13), rnd.uniform(0.95, 1.2), rnd)
    for i, x in enumerate([-10, -18, -26, 10, 18, 26]):
        agac(f"agac_x_{i}", (x, YOL_YARI + 1.1, 0.13), rnd.uniform(0.95, 1.2), rnd)
        agac(f"agac_xg_{i}", (x - 3, -(YOL_YARI + 1.1), 0.13), rnd.uniform(0.95, 1.2), rnd)
    for i, (x, y) in enumerate([(YOL_YARI + 0.5, 6.0), (-(YOL_YARI + 0.5), 13), (YOL_YARI + 0.5, 21), (-(YOL_YARI + 0.5), 29),
                                (-7.5, YOL_YARI + 0.5), (7.5, -(YOL_YARI + 0.5)), (14, YOL_YARI + 0.5)]):
        sokak_lambasi(f"slamba_{i}", (x, y, 0.13), acik=sokak_lambasi_acik, sag=(x > 0) if abs(x) < 5 else None)
    for i in range(6):
        for s in (-1, 1):
            babalik(f"baba_{s}_{i}", (s * (YOL_YARI + 0.35), -(YOL_YARI + 3.4) - i * 0.9, 0.13))
    for i, y in enumerate([11.5, 12.3, 13.1, 27.5, 28.3]):
        bisiklet_park(f"bis_park_{i}", (YOL_YARI + 2.0, y, 0.13), rnd)
    kafe(f"kafe", (-(YOL_YARI + 3.3), 9.0, 0.13), rnd)
    kafe(f"kafe2", ((YOL_YARI + 3.3), 19.0, 0.13), rnd)

    bulutlar(rnd)


def hollanda_evi(ad, konum, rot_z, gen, der, kat, rnd, dukkan=False, pencere_isigi=0.0):
    """Tuğla (ya da sıva) cepheli Hollanda kasaba evi. Yerel cephe -Y'ye bakar."""
    kok = bos(ad, konum)
    kok.rotation_euler.z = rot_z
    kat_h = 1.5
    zemin_h = 1.9
    h = zemin_h + (kat - 1) * kat_h + 0.35
    on_y = -der / 2

    sivali = rnd.random() < 0.3
    if sivali:
        duvar = mat(f"siva_{rnd.randrange(len(SIVA_RENK))}", SIVA_RENK[rnd.randrange(len(SIVA_RENK))], 0.8)
    else:
        i = rnd.randrange(len(TUGLA_RENK))
        duvar = tugla(f"tugla_{i}", TUGLA_RENK[i])
    beyaz = mat("trim_beyaz", "#F3EFE6", 0.55)
    cam = mat("cam", "#2A3A52", 0.04, coat=0.0)
    cam_isik = isik_mat("cam_isik", "#FFC874", 3.5, baz="#3A3020") if pencere_isigi > 0 else None
    kiremit = mat(rnd.choice(["cati_koyu", "cati_kiremit"]), rnd.choice(["#3E3F45", "#8E3B2C"]), 0.7)

    kutu(f"{ad}_govde", (gen, der, h), (0, 0, h / 2), duvar, 0.02, kok)
    kutu(f"{ad}_korniş", (gen + 0.12, 0.3, 0.18), (0, on_y - 0.05, h - 0.1), beyaz, 0.03, kok)

    # alın (gable) tipi
    tip = rnd.choice(["basamak", "basamak", "boyun", "duz", "can"])
    alin_h = gen * 0.75
    if tip == "basamak":
        adim = 4
        for k in range(adim):
            w = gen * (1 - k / adim) - 0.15 * k
            kutu(f"{ad}_alin_{k}", (w, 0.35, alin_h / adim), (0, on_y + 0.17, h + (k + 0.5) * alin_h / adim), duvar, 0.01, kok)
            kutu(f"{ad}_alin_kapak_{k}", (w + 0.1, 0.42, 0.08), (0, on_y + 0.17, h + (k + 1) * alin_h / adim), beyaz, 0.02, kok)
        prizma(f"{ad}_cati", gen - 0.1, der - 0.4, alin_h * 0.9, (0, 0.2, h), kiremit, kok)
    elif tip == "boyun":
        boyun_w = gen * 0.45
        kutu(f"{ad}_alin_omuz", (gen, 0.35, alin_h * 0.35), (0, on_y + 0.17, h + alin_h * 0.175), duvar, 0.01, kok)
        kutu(f"{ad}_alin_boyun", (boyun_w, 0.35, alin_h * 0.65), (0, on_y + 0.17, h + alin_h * 0.675), duvar, 0.01, kok)
        silindir(f"{ad}_alin_tepe", boyun_w / 2, 0.35, (0, on_y + 0.17, h + alin_h), duvar, eksen="Y", ebeveyn=kok, seg=24)
        for s in (-1, 1):
            kure(f"{ad}_alin_kivrim_{s}", alin_h * 0.22, (s * boyun_w / 2, on_y + 0.17, h + alin_h * 0.35), beyaz,
                 olcek=(1, 0.35, 1), ebeveyn=kok, seg=20)
        kutu(f"{ad}_alin_kapak", (gen + 0.1, 0.42, 0.08), (0, on_y + 0.17, h + alin_h * 0.35), beyaz, 0.02, kok)
        prizma(f"{ad}_cati", gen - 0.1, der - 0.4, alin_h * 0.85, (0, 0.2, h), kiremit, kok)
    elif tip == "can":
        prizma(f"{ad}_alin", gen, 0.35, alin_h, (0, on_y + 0.17, h), duvar, kok)
        prizma(f"{ad}_cati", gen + 0.25, der + 0.1, alin_h + 0.05, (0, 0.05, h), kiremit, kok)
        kutu(f"{ad}_alin_pencere", (0.6, 0.1, 0.7), (0, on_y - 0.02, h + alin_h * 0.35), beyaz, 0.02, kok)
        kutu(f"{ad}_alin_cam", (0.45, 0.1, 0.55), (0, on_y - 0.06, h + alin_h * 0.35), cam, 0.01, kok)
    else:  # düz çatı + balüstrat
        kutu(f"{ad}_parapet", (gen, 0.35, 0.6), (0, on_y + 0.17, h + 0.3), duvar, 0.01, kok)
        kutu(f"{ad}_parapet_kapak", (gen + 0.12, 0.45, 0.1), (0, on_y + 0.17, h + 0.62), beyaz, 0.02, kok)

    # pencereler
    sutun = 2 if gen < 4.0 else 3
    for k in range(1, kat):
        z = zemin_h + (k - 1) * kat_h + kat_h * 0.55
        balkon = (k == 1 and rnd.random() < 0.3)
        for s in range(sutun):
            x = (s - (sutun - 1) / 2) * (gen / sutun)
            isikli = cam_isik is not None and rnd.random() < pencere_isigi
            pencere(f"{ad}_p_{k}_{s}", (x, on_y, z), 0.78, 1.05, beyaz, cam_isik if isikli else cam, kok)
        if balkon:
            balkon_(f"{ad}_balkon_{k}", (0, on_y, z - 0.62), gen * 0.8, kok)
        elif rnd.random() < 0.35:
            cicek_saksisi(f"{ad}_saksi_{k}", (-(gen / sutun) * (sutun - 1) / 2, on_y, z - 0.62), rnd, kok)

    # zemin kat
    kapi_x = -gen / 2 + 0.75 if dukkan else (rnd.choice([-1, 1]) * (gen / 2 - 0.75))
    kapi_m = mat(f"kapi_{rnd.randrange(4)}", rnd.choice(["#2F5D50", "#6E2E2E", "#25406E", "#2B2B30"]), 0.5, coat=0.4)
    kutu(f"{ad}_kapi_cerceve", (0.95, 0.12, 1.75), (kapi_x, on_y - 0.02, 0.88), beyaz, 0.02, kok)
    kutu(f"{ad}_kapi", (0.75, 0.14, 1.6), (kapi_x, on_y - 0.04, 0.82), kapi_m, 0.03, kok)
    if dukkan:
        vit_w = gen - 1.8
        vx = 0.45
        kutu(f"{ad}_vitrin_cerceve", (vit_w + 0.16, 0.12, 1.4), (vx, on_y - 0.02, 0.95), beyaz, 0.02, kok)
        kutu(f"{ad}_vitrin", (vit_w, 0.14, 1.22), (vx, on_y - 0.04, 0.95), cam_isik if (cam_isik and pencere_isigi > 0) else cam, 0.01, kok)
        r1, r2 = TENTE[rnd.randrange(len(TENTE))]
        t = kutu(f"{ad}_tente", (gen - 0.3, 1.1, 0.06), (0, on_y - 0.55, 1.95), cizgili(f"tente_{r1}", r1, r2), 0.02, kok)
        t.rotation_euler.x = math.radians(-22)
        kutu(f"{ad}_tente_etek", (gen - 0.3, 0.04, 0.22), (0, on_y - 1.06, 1.68), cizgili(f"tente_{r1}", r1, r2), 0.01, kok)
        tabela_m = mat("tabela", "#1F2A36", 0.4)
        kutu(f"{ad}_tabela", (gen * 0.7, 0.08, 0.32), (0, on_y - 0.05, 1.72 + 0.62), tabela_m, 0.02, kok)
        yazi(f"{ad}_tabela_yazi", rnd.choice(DUKKAN), (0, on_y - 0.1, 2.34), 0.22, mat("tabela_yazi", "#F2D27A", 0.4),
             ebeveyn=kok)
    else:
        for x in ([gen / 2 - 0.9] if kapi_x < 0 else [-gen / 2 + 0.9]):
            pencere(f"{ad}_pz", (x, on_y, 1.15), 0.8, 1.1, beyaz, cam, kok)
    kutu(f"{ad}_basamak", (1.1, 0.5, 0.14), (kapi_x, on_y - 0.25, 0.07), mat("tas", "#B9B2A6", 0.8), 0.02, kok)
    return kok


def pencere(ad, konum, w, h, cerceve, cam, ebeveyn):
    x, y, z = konum
    kutu(f"{ad}_cerc", (w, 0.12, h), (x, y - 0.02, z), cerceve, 0.02, ebeveyn)
    kutu(f"{ad}_cam", (w - 0.14, 0.12, h - 0.14), (x, y - 0.05, z), cam, 0.005, ebeveyn)
    kutu(f"{ad}_dikey", (0.05, 0.12, h - 0.1), (x, y - 0.08, z), cerceve, 0.005, ebeveyn)
    kutu(f"{ad}_yatay", (w - 0.1, 0.12, 0.05), (x, y - 0.08, z + h * 0.12), cerceve, 0.005, ebeveyn)
    kutu(f"{ad}_es", (w + 0.12, 0.22, 0.07), (x, y - 0.08, z - h / 2 - 0.02), cerceve, 0.02, ebeveyn)
    kutu(f"{ad}_lento", (w + 0.08, 0.16, 0.12), (x, y - 0.05, z + h / 2 + 0.06), cerceve, 0.02, ebeveyn)


def balkon_(ad, konum, w, ebeveyn):
    demir = mat("demir", "#24272D", 0.45, metal=0.6)
    x, y, z = konum
    kutu(f"{ad}_taban", (w, 0.7, 0.1), (x, y - 0.35, z), mat("trim_beyaz", "#F3EFE6", 0.55), 0.02, ebeveyn)
    kutu(f"{ad}_kupeste", (w, 0.05, 0.05), (x, y - 0.68, z + 0.7), demir, 0.01, ebeveyn)
    for i in range(int(w / 0.18)):
        kutu(f"{ad}_cubuk_{i}", (0.03, 0.03, 0.65), (x - w / 2 + 0.1 + i * 0.18, y - 0.68, z + 0.37), demir, 0, ebeveyn)


def cicek_saksisi(ad, konum, rnd, ebeveyn):
    x, y, z = konum
    kutu(f"{ad}_kutu", (0.8, 0.3, 0.25), (x, y - 0.18, z + 0.12), mat("saksi", "#5B3A2A", 0.8), 0.03, ebeveyn)
    yaprak = mat("saksi_yaprak", "#4F8B45", 0.7)
    for i in range(5):
        kure(f"{ad}_y_{i}", 0.1, (x - 0.32 + i * 0.16, y - 0.2, z + 0.3), yaprak, ebeveyn=ebeveyn, seg=12)
        c = rnd.choice(["#E85D75", "#F2C230", "#F4F1EA", "#B76FD6"])
        kure(f"{ad}_c_{i}", 0.06, (x - 0.32 + i * 0.16, y - 0.3, z + 0.38), mat(f"cicek_{c}", c, 0.6), ebeveyn=ebeveyn, seg=10)


def agac(ad, konum, olcek, rnd):
    kok = bos(ad, konum)
    kok.scale = (olcek,) * 3
    silindir(f"{ad}_govde", 0.14, 2.6, (0, 0, 1.3), mat("kabuk", "#6B4A32", 0.85), ebeveyn=kok, r2=0.1)
    yap = [mat(f"yaprak_{i}", c, 0.75) for i, c in enumerate(["#4E8F3E", "#5FA346", "#3F7A35", "#6DB24F"])]
    for i in range(11):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0, 0.8)
        z = 3.0 + rnd.uniform(-0.4, 1.3)
        yumru(f"{ad}_yap_{i}", rnd.uniform(0.55, 0.9), (math.cos(a) * r, math.sin(a) * r, z), rnd.choice(yap), kok)
    silindir(f"{ad}_cember", 0.55, 0.05, (0, 0, 0.03), mat("agac_cember", "#2E2F33", 0.5), ebeveyn=kok)
    return kok


def sokak_lambasi(ad, konum, acik=False, sag=None):
    kok = bos(ad, konum)
    siyah = mat("lamba_siyah", "#1F2227", 0.4, metal=0.4)
    silindir(f"{ad}_direk", 0.07, 4.2, (0, 0, 2.1), siyah, ebeveyn=kok)
    silindir(f"{ad}_taban", 0.14, 0.5, (0, 0, 0.25), siyah, ebeveyn=kok)
    kutu(f"{ad}_fener", (0.34, 0.34, 0.5), (0, 0, 4.45), mat("fener_cam", "#FFE2A8", 0.2, emisyon="#FFC46B",
                                                            emisyon_guc=6.0 if acik else 0.15), 0.03, kok)
    silindir(f"{ad}_sapka", 0.26, 0.12, (0, 0, 4.76), siyah, ebeveyn=kok, r2=0.05)
    if acik:
        L = bpy.data.lights.new(f"{ad}_isik", "POINT")
        L.energy = 120
        L.color = (1.0, 0.72, 0.4)
        L.shadow_soft_size = 0.2
        lo = bpy.data.objects.new(f"{ad}_isik", L)
        bpy.context.scene.collection.objects.link(lo)
        lo.parent = kok
        lo.location = (0, 0, 4.3)
    return kok


def babalik(ad, konum):
    kok = bos(ad, konum)
    silindir(f"{ad}_g", 0.09, 0.8, (0, 0, 0.4), mat("baba", "#2A2D33", 0.5), ebeveyn=kok)
    silindir(f"{ad}_b", 0.095, 0.08, (0, 0, 0.65), mat("trim_beyaz", "#F3EFE6", 0.55), ebeveyn=kok)
    return kok


def bisiklet_park(ad, konum, rnd):
    kok = bos(ad, konum)
    kok.rotation_euler.z = math.radians(90)
    renk = rnd.choice(["#2B2B30", "#B33A3A", "#2F6FB5", "#3F7A55", "#E0A22E"])
    govde = mat(f"bis_{renk}", renk, 0.4, coat=0.5)
    lastik = mat("lastik", "#1B1C1F", 0.8)
    for s in (-1, 1):
        t = halka(f"{ad}_teker_{s}", 0.33, 0.035, (s * 0.52, 0, 0.36), lastik, kok)
        t.rotation_euler.x = math.radians(90)
    for (a, b) in [((-0.52, 0.36), (0, 0.4)), ((0, 0.4), (0.4, 0.85)), ((-0.15, 0.85), (0, 0.4)),
                   ((-0.15, 0.85), (0.4, 0.85)), ((0.4, 0.85), (0.52, 0.36)), ((-0.52, 0.36), (-0.15, 0.85))]:
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        c = silindir(f"{ad}_cub_{a}_{b}", 0.022, L, ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2), govde, ebeveyn=kok, seg=8)
        c.rotation_euler.y = math.atan2(dx, dz)
    kutu(f"{ad}_sele", (0.24, 0.1, 0.05), (-0.17, 0, 0.92), mat("sele", "#1B1C1F", 0.6), 0.02, kok)
    silindir(f"{ad}_gidon", 0.02, 0.45, (0.42, 0, 0.98), mat("krom", "#C9CED6", 0.25, metal=0.8), eksen="Y", ebeveyn=kok, seg=8)
    return kok


def kafe(ad, konum, rnd):
    kok = bos(ad, konum)
    for i, (dx, dy) in enumerate([(0, 0), (0, 2.6)]):
        silindir(f"{ad}_masa_{i}", 0.38, 0.05, (dx, dy, 0.75), mat("masa", "#F3EFE6", 0.4), ebeveyn=kok)
        silindir(f"{ad}_ayak_{i}", 0.04, 0.75, (dx, dy, 0.37), mat("demir", "#24272D", 0.45, metal=0.6), ebeveyn=kok)
        silindir(f"{ad}_semsiye_sap_{i}", 0.03, 2.3, (dx, dy, 1.15), mat("demir", "#24272D", 0.45, metal=0.6), ebeveyn=kok)
        r1, r2 = TENTE[rnd.randrange(len(TENTE))]
        silindir(f"{ad}_semsiye_{i}", 1.1, 0.45, (dx, dy, 2.15), cizgili(f"tente_{r1}", r1, r2), ebeveyn=kok, r2=0.05, seg=8)
        for s in (-1, 1):
            kutu(f"{ad}_sandalye_{i}_{s}", (0.4, 0.4, 0.06), (dx + s * 0.6, dy, 0.45), mat("sandalye", "#3F6E5A", 0.5), 0.02, kok)
            kutu(f"{ad}_sirt_{i}_{s}", (0.06, 0.4, 0.45), (dx + s * 0.8, dy, 0.7), mat("sandalye", "#3F6E5A", 0.5), 0.02, kok)
    return kok


def bulutlar(rnd, adet=7, mesafe=95, renk="#FFFFFF", emisyon=0.25):
    """Metaball kümülüs bulutlar: kameranın baktığı yönde (+Y), ufkun üstünde."""
    m = mat("bulut", renk, 0.95, emisyon=renk, emisyon_guc=emisyon)
    for i in range(adet):
        mb = bpy.data.metaballs.new(f"bulut_{i}")
        mb.resolution = 0.6
        mb.render_resolution = 0.35
        boy = rnd.uniform(5, 9)
        for j in range(9):
            e = mb.elements.new()
            e.co = (rnd.uniform(-1.6, 1.6) * boy, rnd.uniform(-0.4, 0.4) * boy, rnd.uniform(0, 0.55) * boy * (1 - abs(j - 4) / 6))
            e.radius = boy * rnd.uniform(0.45, 0.8)
        o = bpy.data.objects.new(f"bulut_{i}", mb)
        bpy.context.scene.collection.objects.link(o)
        aci = math.radians(-55 + i * (110 / max(1, adet - 1)) + rnd.uniform(-6, 6))
        d = mesafe + rnd.uniform(-10, 20)
        o.location = (math.sin(aci) * d, math.cos(aci) * d, rnd.uniform(16, 30))
        o.scale = (1, 1, 0.8)
        mb.materials.append(m)


# ============================================================================= nesneler

def trafik_lambasi(ad, konum, yon_z=0.0):
    """Dönen: (kök, {'kirmizi','sari','yesil'}: Principled düğümü)."""
    kok = bos(ad, konum)
    kok.rotation_euler.z = yon_z
    koyu = mat("lamba_govde", "#24272D", 0.4, metal=0.3)
    silindir(f"{ad}_direk", 0.09, 3.0, (0, 0, 1.5), koyu, ebeveyn=kok)
    kutu(f"{ad}_kutu", (0.55, 0.42, 1.45), (0, 0, 3.35), mat("lamba_kutu", "#2B2F36", 0.4, coat=0.5), 0.1, kok)
    kutu(f"{ad}_arka", (0.75, 0.06, 1.7), (0, 0.24, 3.35), mat("lamba_sari_govde", "#F2C230", 0.5), 0.05, kok)
    lambalar = {}
    for i, (isim, renk) in enumerate([("kirmizi", "#FF2A1F"), ("sari", "#FFB300"), ("yesil", "#2BD45F")]):
        m, _, _, b = _yeni_mat(f"{ad}_{isim}")
        c = hex2lin(renk)
        b.inputs["Base Color"].default_value = (c[0] * 0.2, c[1] * 0.2, c[2] * 0.2, 1)
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = 0.0
        b.inputs["Roughness"].default_value = 0.2
        kure(f"{ad}_{isim}", 0.15, (0, -0.2, 3.8 - i * 0.44), m, olcek=(1, 0.5, 1), ebeveyn=kok)
        kutu(f"{ad}_siper_{i}", (0.38, 0.2, 0.05), (0, -0.3, 3.97 - i * 0.44), koyu, 0.02, kok)
        lambalar[isim] = b
    return kok, lambalar


def lamba_anahtar(lambalar, kare, acik, guc=14.0):
    """Verilen karede tek lambayı yakar. Sonunda her malzemeye sabit_enterpolasyon(b.id_data) çağrılmalı."""
    for isim, b in lambalar.items():
        inp = b.inputs["Emission Strength"]
        inp.default_value = guc if isim == acik else 0.0
        inp.keyframe_insert("default_value", frame=kare)


def araba(ad, renk_hex, konum, yon_z=0.0):
    """Tombul oyuncak araba (+Y'ye bakar). Dönen: (kök, gövde pivotu)."""
    kok = bos(ad, konum)
    kok.rotation_euler.z = yon_z
    govde = bos(f"{ad}_govde_kok", (0, 0, 0), kok)
    boya = mat(f"boya_{renk_hex}", renk_hex, 0.25, coat=0.8)
    cam = mat("araba_cam", "#1E2A3A", 0.05)
    lastik = mat("lastik", "#1B1C1F", 0.8)
    jant = mat("jant", "#D9D9D9", 0.3, metal=0.7)
    kutu(f"{ad}_alt", (1.75, 3.6, 0.7), (0, 0, 0.6), boya, 0.3, govde, seg=4)
    kutu(f"{ad}_kabin", (1.55, 2.0, 0.7), (0, -0.25, 1.2), boya, 0.3, govde, seg=4)
    kutu(f"{ad}_cam_yan", (1.6, 1.6, 0.45), (0, -0.25, 1.24), cam, 0.15, govde, seg=3)
    o = kutu(f"{ad}_cam_on", (1.3, 0.1, 0.55), (0, 0.78, 1.2), cam, 0.06, govde)
    o.rotation_euler.x = math.radians(-30)
    o = kutu(f"{ad}_cam_arka", (1.3, 0.1, 0.5), (0, -1.28, 1.2), cam, 0.06, govde)
    o.rotation_euler.x = math.radians(30)
    fener = mat("far", "#FFF6E0", 0.2, emisyon="#FFF1CC", emisyon_guc=3.0)
    stop = mat("stop", "#B81F1F", 0.3, emisyon="#FF2020", emisyon_guc=0.6)
    krom = mat("krom", "#C9CED6", 0.25, metal=0.8)
    for sx in (-0.58, 0.58):
        kure(f"{ad}_far_{sx}", 0.17, (sx, 1.75, 0.72), fener, olcek=(1, 0.45, 0.85), ebeveyn=govde)
        kutu(f"{ad}_stop_{sx}", (0.36, 0.08, 0.2), (sx, -1.8, 0.8), stop, 0.04, govde)
    kutu(f"{ad}_tampon_on", (1.7, 0.18, 0.2), (0, 1.8, 0.38), krom, 0.08, govde)
    kutu(f"{ad}_tampon_arka", (1.7, 0.18, 0.2), (0, -1.8, 0.38), krom, 0.08, govde)
    kutu(f"{ad}_plaka", (0.6, 0.04, 0.16), (0, -1.86, 0.55), mat("plaka", "#F2D23A", 0.4), 0.02, govde)
    for sx in (-0.86, 0.86):
        for sy in (-1.15, 1.15):
            silindir(f"{ad}_tek_{sx}_{sy}", 0.38, 0.32, (sx, sy, 0.38), lastik, eksen="X", ebeveyn=kok, bevel=0.07)
            silindir(f"{ad}_jant_{sx}_{sy}", 0.2, 0.34, (sx, sy, 0.38), jant, eksen="X", ebeveyn=kok)
    return kok, govde


# ============================================================================= karakterler

def _goz(ad, ebeveyn, konum, boy, beyaz_m, siyah_m, parlak_m, iris_m=None):
    x, y, z = konum
    kure(f"{ad}_ak", boy, (x, y, z), beyaz_m, olcek=(1, 0.55, 1.15), ebeveyn=ebeveyn, seg=24)
    if iris_m is not None:
        kure(f"{ad}_iris", boy * 0.62, (x, y - boy * 0.42, z - boy * 0.05), iris_m, olcek=(1, 0.4, 1.05), ebeveyn=ebeveyn, seg=20)
    kure(f"{ad}_bebek", boy * 0.38, (x, y - boy * 0.52, z - boy * 0.05), siyah_m, olcek=(1, 0.4, 1.05), ebeveyn=ebeveyn, seg=16)
    kure(f"{ad}_parilti", boy * 0.14, (x + boy * 0.18, y - boy * 0.62, z + boy * 0.25), parlak_m, ebeveyn=ebeveyn, seg=10)


def _ortak_mat():
    return (mat("siyah", "#141414", 0.35), mat("goz_beyaz", "#F7F7F5", 0.25),
            mat("goz_parilti", "#FFFFFF", 0.1, emisyon="#FFFFFF", emisyon_guc=4.0))


def _agiz(ad, ebeveyn, konum, gen, malz, gulumse=True):
    """Yay şeklinde ağız: torus parçası yerine eğik ince kapsüller."""
    x, y, z = konum
    for i, s in enumerate((-1, 0, 1)):
        k = kure(f"{ad}_agiz_{i}", 0.022, (x + s * gen * 0.42, y, z + (abs(s) * 0.03 if gulumse else -abs(s) * 0.03)),
                 malz, olcek=(gen * 9, 1, 1), ebeveyn=ebeveyn, seg=10)
        k.rotation_euler.y = (-s if gulumse else s) * math.radians(22)


def nana_pearl(ad="nana", konum=(0, 0, 0)):
    """Nana Pearl, 87: mor hırka, beyaz topuz, kocaman gözlük, kırmızı akülü scooter. Kök +Y'ye bakar."""
    kok = bos(ad, konum)
    siyah, beyaz, parlak = _ortak_mat()
    ten = mat("ten_nana", "#F2C2A0", 0.5)
    hirka = mat("hirka_mor", "#7E4FB0", 0.85)
    sac = mat("sac_beyaz", "#F5F3EF", 0.75)
    kirmizi = mat("scooter_kirmizi", "#D2332F", 0.25, coat=0.9)
    krom = mat("krom", "#C9CED6", 0.25, metal=0.8)
    lastik = mat("lastik", "#1B1C1F", 0.8)
    yanak = mat("yanak", "#E8898A", 0.6)
    iris = mat("iris_mavi", "#3C78B8", 0.2)
    dudak = mat("dudak", "#9C4A4A", 0.5)

    kutu(f"{ad}_taban", (0.78, 1.55, 0.24), (0, 0.05, 0.34), kirmizi, 0.11, kok, seg=3)
    kutu(f"{ad}_kaplama", (0.6, 0.55, 0.3), (0, -0.55, 0.5), kirmizi, 0.12, kok, seg=3)
    kutu(f"{ad}_koltuk", (0.64, 0.58, 0.2), (0, -0.25, 0.8), mat("koltuk", "#2B2B31", 0.55), 0.09, kok, seg=3)
    kutu(f"{ad}_koltuk_sirt", (0.6, 0.15, 0.45), (0, -0.53, 1.05), mat("koltuk", "#2B2B31", 0.55), 0.07, kok, seg=3)
    silindir(f"{ad}_koltuk_ayak", 0.06, 0.35, (0, -0.25, 0.56), krom, ebeveyn=kok)
    k = silindir(f"{ad}_kolon", 0.065, 0.95, (0, 0.72, 0.78), krom, ebeveyn=kok)
    k.rotation_euler.x = math.radians(-18)
    silindir(f"{ad}_gidon", 0.045, 0.62, (0, 0.86, 1.22), krom, eksen="X", ebeveyn=kok)
    kutu(f"{ad}_sepet", (0.52, 0.36, 0.3), (0, 1.0, 1.0), mat("sepet", "#C3925A", 0.85), 0.05, kok)
    b = kure(f"{ad}_baget", 0.07, (0.1, 1.02, 1.24), mat("ekmek", "#D49B55", 0.7), olcek=(1, 1, 4), ebeveyn=kok)
    b.rotation_euler.x = math.radians(-20)
    kure(f"{ad}_far", 0.08, (0, 1.17, 1.02), mat("far", "#FFF6E0", 0.2, emisyon="#FFF1CC", emisyon_guc=3.0),
         olcek=(1, 0.5, 1), ebeveyn=kok)
    for sx, sy in [(-0.36, -0.5), (0.36, -0.5), (0, 0.66)]:
        silindir(f"{ad}_tek_{sx}_{sy}", 0.18, 0.13, (sx, sy, 0.18), lastik, eksen="X", ebeveyn=kok, bevel=0.03)

    kure(f"{ad}_govde", 0.37, (0, -0.2, 1.2), hirka, olcek=(1, 0.85, 1.15), ebeveyn=kok)
    for i in range(3):
        kure(f"{ad}_dugme_{i}", 0.03, (0, 0.11, 1.32 - i * 0.12), mat("dugme", "#F2D27A", 0.3), ebeveyn=kok, seg=10)
    for s in (-1, 1):
        kol = silindir(f"{ad}_kol_{s}", 0.095, 0.62, (s * 0.26, 0.25, 1.22), hirka, eksen="Y", ebeveyn=kok)
        kol.rotation_euler.x = math.radians(10)
        kure(f"{ad}_el_{s}", 0.085, (s * 0.26, 0.84, 1.22), ten, ebeveyn=kok)
        kure(f"{ad}_bacak_{s}", 0.13, (s * 0.15, 0.25, 0.7), mat("etek", "#4F607E", 0.85), olcek=(1, 2.2, 0.9), ebeveyn=kok)
        kure(f"{ad}_ayakkabi_{s}", 0.1, (s * 0.15, 0.52, 0.5), mat("ayakkabi", "#3A2B25", 0.5), olcek=(1, 1.4, 0.7), ebeveyn=kok)

    bas = bos(f"{ad}_bas", (0, -0.15, 1.76), kok)
    kure(f"{ad}_kafa", 0.36, (0, 0, 0), ten, ebeveyn=bas)
    kure(f"{ad}_sac", 0.375, (0, -0.05, 0.07), sac, olcek=(1, 1, 0.88), ebeveyn=bas)
    kure(f"{ad}_topuz", 0.18, (0, -0.14, 0.4), sac, ebeveyn=bas)
    for s in (-1, 1):
        kure(f"{ad}_kulak_{s}", 0.07, (s * 0.35, -0.02, -0.02), ten, olcek=(0.5, 1, 1.2), ebeveyn=bas, seg=12)
        kure(f"{ad}_kupe_{s}", 0.035, (s * 0.37, -0.02, -0.12), mat("inci", "#F7F2E8", 0.15, coat=1.0), ebeveyn=bas, seg=10)
    kure(f"{ad}_burun", 0.075, (0, 0.35, -0.05), ten, ebeveyn=bas)
    for s in (-1, 1):
        kure(f"{ad}_yanak_{s}", 0.075, (s * 0.21, 0.28, -0.12), yanak, olcek=(1, 0.45, 0.7), ebeveyn=bas)
        _goz(f"{ad}_goz_{s}", bas, (s * 0.13, 0.31, 0.06), 0.085, beyaz, siyah, parlak, iris)
        halka(f"{ad}_gozluk_{s}", 0.13, 0.022, (s * 0.135, 0.36, 0.06), siyah, bas).rotation_euler.x = math.radians(90)
        k = kutu(f"{ad}_kas_{s}", (0.15, 0.04, 0.035), (s * 0.14, 0.34, 0.24), sac, 0.015, bas)
        k.rotation_euler.y = math.radians(s * 16)
    kutu(f"{ad}_kopru", (0.06, 0.03, 0.03), (0, 0.37, 0.08), siyah, 0.01, bas)
    _agiz(ad, bas, (0, 0.33, -0.19), 0.12, dudak, gulumse=False)
    return kok, bas


def guvercin(ad="reginald", konum=(0, 0, 0), olcek=1.0, goz_isigi=None):
    """Sir Reginald. Kök +Y'ye bakar. goz_isigi='#6FE3FF' gibi verilirse gözler parlar (bilimkurgu)."""
    kok = bos(ad, konum)
    kok.scale = (olcek,) * 3
    siyah, beyaz, parlak = _ortak_mat()
    gri = mat("guv_gri", "#9AA2B1", 0.7)
    koyu = mat("guv_koyu", "#5B6270", 0.7)
    yesil = mat("guv_boyun", "#3F8F7A", 0.3, metal=0.4, coat=0.5)
    turuncu = mat("gaga", "#E2A13A", 0.45)
    kure(f"{ad}_govde", 0.22, (0, -0.05, 0.22), gri, olcek=(0.9, 1.35, 0.9), ebeveyn=kok)
    for s in (-1, 1):
        kure(f"{ad}_kanat_{s}", 0.13, (s * 0.17, -0.1, 0.25), koyu, olcek=(0.4, 1.45, 0.8), ebeveyn=kok)
        for j in range(2):
            kutu(f"{ad}_serit_{s}_{j}", (0.03, 0.18, 0.03), (s * 0.215, -0.08 - j * 0.09, 0.3), mat("guv_serit", "#2F333B", 0.6), 0.01, kok)
    kure(f"{ad}_kuyruk", 0.1, (0, -0.38, 0.22), koyu, olcek=(1, 1.4, 0.4), ebeveyn=kok)
    kure(f"{ad}_boyun", 0.15, (0, 0.14, 0.36), yesil, ebeveyn=kok)
    bas = bos(f"{ad}_bas", (0, 0.2, 0.5), kok)
    kure(f"{ad}_kafa", 0.13, (0, 0, 0), gri, ebeveyn=bas)
    silindir(f"{ad}_gaga", 0.04, 0.12, (0, 0.15, -0.02), turuncu, eksen="Y", r2=0.005, ebeveyn=bas)
    kure(f"{ad}_cere", 0.03, (0, 0.11, 0.02), mat("cere", "#EDEAE3", 0.6), ebeveyn=bas, seg=10)
    for s in (-1, 1):
        if goz_isigi:
            kure(f"{ad}_goz_{s}", 0.05, (s * 0.085, 0.08, 0.03),
                 mat(f"guv_goz_isik", "#BFF4FF", 0.1, emisyon=goz_isigi, emisyon_guc=40.0), olcek=(1, 0.6, 1.1), ebeveyn=bas, seg=16)
        else:
            _goz(f"{ad}_goz_{s}", bas, (s * 0.085, 0.08, 0.03), 0.05, beyaz, siyah, parlak, mat("guv_iris", "#E86A2A", 0.3))
        silindir(f"{ad}_ayak_{s}", 0.02, 0.1, (s * 0.07, 0, 0.03), turuncu, ebeveyn=kok)
    return kok, bas


def kasabali(ad, konum, renk_hex, ten_hex="#E9B48F", boy=1.0, sapka=None, sac_hex="#5A3A28"):
    """Kasabalı: fasulye gövde, büyük baş, yüz ifadeli. Kök +Y'ye bakar."""
    kok = bos(ad, konum)
    kok.scale = (boy,) * 3
    siyah, beyaz, parlak = _ortak_mat()
    govde_m = mat(f"giysi_{renk_hex}", renk_hex, 0.75)
    ten = mat(f"ten_{ten_hex}", ten_hex, 0.5)
    kure(f"{ad}_govde", 0.32, (0, 0, 0.62), govde_m, olcek=(1, 0.85, 1.45), ebeveyn=kok)
    for s in (-1, 1):
        kure(f"{ad}_kol_{s}", 0.09, (s * 0.33, 0, 0.62), govde_m, olcek=(1, 1, 2.6), ebeveyn=kok, seg=16)
        kure(f"{ad}_el_{s}", 0.075, (s * 0.35, 0.02, 0.36), ten, ebeveyn=kok, seg=16)
        kure(f"{ad}_ayak_{s}", 0.1, (s * 0.13, 0.06, 0.06), mat("ayakkabi", "#3A2B25", 0.5), olcek=(1, 1.4, 0.6), ebeveyn=kok, seg=16)
    bas = bos(f"{ad}_bas", (0, 0, 1.36), kok)
    kure(f"{ad}_kafa", 0.31, (0, 0, 0), ten, ebeveyn=bas)
    kure(f"{ad}_burun", 0.06, (0, 0.3, -0.04), ten, ebeveyn=bas, seg=12)
    for s in (-1, 1):
        _goz(f"{ad}_goz_{s}", bas, (s * 0.11, 0.26, 0.05), 0.07, beyaz, siyah, parlak)
        k = kutu(f"{ad}_kas_{s}", (0.11, 0.03, 0.03), (s * 0.11, 0.29, 0.17), mat(f"sac_{sac_hex}", sac_hex, 0.8), 0.01, bas)
        k.rotation_euler.y = math.radians(-s * 8)
    _agiz(ad, bas, (0, 0.28, -0.15), 0.09, siyah, gulumse=True)
    if sapka == "silindir":
        silindir(f"{ad}_sapka", 0.21, 0.46, (0, 0, 0.44), mat("sapka_siyah", "#1C1C22", 0.4, coat=0.4), ebeveyn=bas)
        silindir(f"{ad}_sapka_kenar", 0.34, 0.04, (0, 0, 0.23), mat("sapka_siyah", "#1C1C22", 0.4, coat=0.4), ebeveyn=bas)
        silindir(f"{ad}_sapka_bant", 0.215, 0.08, (0, 0, 0.3), mat("sapka_bant", "#B8312F", 0.5), ebeveyn=bas)
    elif sapka == "kasket":
        kure(f"{ad}_kasket", 0.32, (0, 0, 0.08), mat("kasket", "#4B5D3A", 0.8), olcek=(1, 1, 0.55), ebeveyn=bas)
        kutu(f"{ad}_siper", (0.3, 0.2, 0.03), (0, 0.32, 0.1), mat("kasket", "#4B5D3A", 0.8), 0.01, bas)
    else:
        kure(f"{ad}_sac", 0.32, (0, -0.05, 0.07), mat(f"sac_{sac_hex}", sac_hex, 0.8), olcek=(1, 1, 0.8), ebeveyn=bas)
    return kok, bas


# ============================================================================= ışık, kamera, render

def gok_gradyan(ufuk, zenit, guc=1.0, gunes_parlama=None):
    """Stilize gökyüzü: bakış yönünün yüksekliğine göre ufuk -> zenit gradyanı."""
    w = bpy.data.worlds.new("dunya")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*hex2lin(ufuk), 1)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (*hex2lin(zenit), 1)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = guc
    return w


def gunes(rot=(38, 0, 28), guc=5.5, renk="#FFF0D8", aci=2.0):
    gd = bpy.data.lights.new("gunes", "SUN")
    gd.energy = guc
    gd.color = hex2lin(renk)
    gd.angle = math.radians(aci)
    g = bpy.data.objects.new("gunes", gd)
    bpy.context.scene.collection.objects.link(g)
    g.rotation_euler = tuple(math.radians(a) for a in rot)
    return g


def gunduz():
    gok_gradyan("#CFE6FA", "#3A86D8", 1.0)
    return gunes()


def isik_ve_dunya(**_):
    """Eski API uyumluluğu."""
    return gunduz()


def kamera(konum, hedef, lens=24, odak=None, fstop=None):
    cd = bpy.data.cameras.new("kamera")
    cd.lens = lens
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    cd.clip_end = 600
    k = bpy.data.objects.new("kamera", cd)
    bpy.context.scene.collection.objects.link(k)
    k.location = konum
    h = bos("kamera_hedef", hedef)
    c = k.constraints.new("TRACK_TO")
    c.target = h
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        if odak is not None:
            cd.dof.focus_object = odak
        else:
            cd.dof.focus_object = h
    bpy.context.scene.camera = k
    return k, h


def render_ayar(kare, carpan=0.667, ornek=48, hareket_bulani=True):
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = kare
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = hareket_bulani
    sc.render.motion_blur_shutter = 0.25
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"


def anahtar(obj, kare, **ozellik):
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


def tek_kare_render(yol):
    sc = bpy.context.scene
    sc.render.filepath = yol
    bpy.ops.render.render(write_still=True)
