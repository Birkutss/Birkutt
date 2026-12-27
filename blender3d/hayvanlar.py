"""Kendi tasarımımız oyuncak hayvanlar (kil görünümlü): parçalar birleştirilip voxel remesh ile yumuşatılır."""
import math

import bpy
from mathutils import Vector

from halka_atma import malzeme


def elips(yer, yaricap, don=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=40, ring_count=24, location=yer, rotation=don)
    o = bpy.context.active_object
    o.scale = yaricap
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    return o


def yol_tup(noktalar, yaricaplar, yan=20):
    """Noktalardan geçen, kalınlığı değişen, uçları yuvarlak tüp."""
    c = bpy.data.curves.new("Yol", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u, c.use_fill_caps = "3D", 1.0, yan // 4, 10, True
    s = c.splines.new("NURBS")
    s.points.add(len(noktalar) - 1)
    for p, n, r in zip(s.points, noktalar, yaricaplar):
        p.co, p.radius = (*n, 1), r
    s.use_endpoint_u, s.order_u = True, 3
    o = bpy.data.objects.new("Yol", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    u0 = elips(noktalar[0], (yaricaplar[0],) * 3)
    u1 = elips(noktalar[-1], (yaricaplar[-1],) * 3)
    return [o, u0, u1]


def kaynat(ad, parcalar, mat, voxel=0.028, yumusat=6):
    bpy.ops.object.select_all(action="DESELECT")
    for o in parcalar:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parcalar[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = ad
    m = o.modifiers.new("R", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", voxel, True
    y = o.modifiers.new("Y", "SMOOTH")
    y.factor, y.iterations = 0.6, yumusat
    bpy.ops.object.modifier_apply(modifier="R")
    bpy.ops.object.modifier_apply(modifier="Y")
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth, p.material_index = True, 0
    return o


def boya(o, mat):
    o.data.materials.clear()
    o.data.materials.append(mat)
    return o


def goz(yer, r, yon, beyaz, siyah):
    """Yumuşak parlak göz: siyah küre + iki beyaz parıltı."""
    n = Vector(yon).normalized()
    a = [boya(elips(yer, (r, r, r * 1.15)), siyah)]
    a.append(boya(elips(tuple(Vector(yer) + n * r * 0.80 + Vector((r * 0.2, 0, r * 0.38))), (r * 0.32,) * 3), beyaz))
    a.append(boya(elips(tuple(Vector(yer) + n * r * 0.88 + Vector((-r * 0.2, 0, -r * 0.3))), (r * 0.15,) * 3), beyaz))
    return a


fil_uc_x, fil_tepe = 0.75, 2.165     # hortum ucunun x'i ve filin en yüksek noktası


def fil(renk=(0.10, 0.27, 0.72)):
    """+x'e bakan fil; ayaklar z=0, hortum ucu (0.75, 0, 2.10). (kök, [kulak menteşeleri]) döner."""
    deri = malzeme("FilDeri", renk, rough=0.42, coat=0.35)
    pembe = malzeme("FilPembe", (1.0, 0.32, 0.45), rough=0.5, coat=0.2)
    beyaz = malzeme("FilBeyaz", (0.95, 0.93, 0.88), rough=0.25, coat=0.8)
    siyah = malzeme("FilSiyah", (0.01, 0.01, 0.015), rough=0.08, coat=1.0)
    kok = bpy.data.objects.new("Fil", None)
    bpy.context.scene.collection.objects.link(kok)
    p = [elips((0, 0, 0.86), (0.68, 0.50, 0.50)), elips((0.80, 0, 1.18), (0.42, 0.40, 0.42))]
    for x in (-0.42, 0.44):
        for y in (-0.27, 0.27):
            p += yol_tup([(x, y, 0.75), (x, y, 0.45), (x, y, 0.19)], [0.21, 0.19, 0.20])
    p += yol_tup([(1.05, 0, 1.12), (1.38, 0, 1.02), (1.62, 0, 1.30), (1.45, 0, 1.78), (1.05, 0, 1.82), (0.78, 0, 1.88), (0.75, 0, 2.06)],
                 [0.20, 0.175, 0.15, 0.13, 0.115, 0.10, 0.105])
    p += yol_tup([(-0.62, 0, 1.0), (-0.82, 0, 0.95), (-0.92, 0, 0.72)], [0.05, 0.04, 0.05])
    govde = kaynat("FilGovde", p, deri)
    # ayak tabanını düzle
    for v in govde.data.vertices:
        v.co.z = max(v.co.z, 0.0)
    parca = [govde]
    for sg in (-1, 1):
        for x in (-0.42, 0.44):
            for a in (-0.7, 0.0, 0.7):
                parca.append(boya(elips((x + 0.19 * math.cos(a), sg * 0.27 + 0.19 * math.sin(a), 0.07), (0.035, 0.05, 0.055), (0, 0, a)), beyaz))
        parca += goz((1.06, sg * 0.295, 1.30), 0.072, (0.45, sg, 0.1), beyaz, siyah)
        parca.append(boya(elips((1.08, sg * 0.315, 1.10), (0.065, 0.03, 0.045), (0, 0, sg * -0.6)), pembe))
        parca += [boya(q, beyaz) for q in yol_tup([(1.10, sg * 0.19, 0.98), (1.24, sg * 0.22, 0.90), (1.36, sg * 0.22, 0.95)], [0.055, 0.045, 0.02])]
    parca.append(boya(elips((-0.93, 0, 0.66), (0.06, 0.06, 0.09)), pembe))
    for q in parca:
        q.parent = kok
    kulak = []
    for sg in (-1, 1):
        m = bpy.data.objects.new("Kulak", None)
        bpy.context.scene.collection.objects.link(m)
        m.location, m.parent = (0.78, sg * 0.34, 1.30), kok
        for r, mat, dy in (((0.36, 0.055, 0.42), deri, 0), ((0.27, 0.03, 0.32), pembe, 0.04)):
            e = boya(elips((-0.27, sg * (0.07 + dy), -0.05), r), mat)
            e.parent = m
        m.rotation_euler = (0, 0, sg * -0.35)
        kulak.append(m)
    return kok, kulak


def _kok(ad, parca):
    k = bpy.data.objects.new(ad, None)
    bpy.context.scene.collection.objects.link(k)
    for q in parca:
        q.parent = k
    return k


def ordek():
    """+x'e bakan sarı ördek; taban z=0, tepe ~1.15."""
    sari = malzeme("OrdekSari", (1.0, 0.62, 0.02), rough=0.35, coat=0.5)
    turuncu = malzeme("OrdekGaga", (1.0, 0.18, 0.01), rough=0.3, coat=0.6)
    beyaz = malzeme("OrdekBeyaz", (0.95, 0.95, 0.95), rough=0.2, coat=0.8)
    siyah = malzeme("OrdekSiyah", (0.01, 0.01, 0.015), rough=0.08, coat=1.0)
    p = [elips((-0.05, 0, 0.36), (0.55, 0.42, 0.36)), elips((-0.52, 0, 0.55), (0.22, 0.20, 0.12), (0, 0.7, 0)), elips((0.30, 0, 0.82), (0.33, 0.32, 0.32))]
    a = [kaynat("Ordek", p, sari)]
    for v in a[0].data.vertices:
        v.co.z = max(v.co.z, 0.0)
    a.append(boya(elips((0.66, 0, 0.78), (0.19, 0.17, 0.055), (0, -0.12, 0)), turuncu))
    a.append(boya(elips((0.62, 0, 0.71), (0.13, 0.13, 0.04), (0, 0.15, 0)), turuncu))
    for sg in (-1, 1):
        a.append(boya(elips((-0.12, sg * 0.40, 0.42), (0.30, 0.07, 0.18), (0, 0.25, 0)), sari))
        a += goz((0.50, sg * 0.21, 0.93), 0.062, (0.6, sg, 0.1), beyaz, siyah)
    return _kok("OrdekK", a)


def domuz():
    """+x'e bakan pembe domuz; taban z=0, tepe ~1.45."""
    deri = malzeme("DomuzDeri", (1.0, 0.26, 0.36), rough=0.42, coat=0.35)
    koyu = malzeme("DomuzKoyu", (0.80, 0.08, 0.18), rough=0.45, coat=0.3)
    beyaz = malzeme("DomuzBeyaz", (0.95, 0.95, 0.95), rough=0.2, coat=0.8)
    siyah = malzeme("DomuzSiyah", (0.01, 0.01, 0.015), rough=0.08, coat=1.0)
    p = [elips((0, 0, 0.72), (0.66, 0.50, 0.48)), elips((0.62, 0, 0.92), (0.40, 0.40, 0.38))]
    for x in (-0.38, 0.38):
        for y in (-0.25, 0.25):
            p += yol_tup([(x, y, 0.6), (x, y, 0.35), (x, y, 0.16)], [0.17, 0.16, 0.16])
    p += [elips((1.0, 0, 0.86), (0.14, 0.18, 0.15))]
    for sg in (-1, 1):
        p += [elips((0.52, sg * 0.24, 1.27), (0.07, 0.14, 0.17), (sg * -0.35, 0.3, 0))]
    a = [kaynat("Domuz", p, deri)]
    for v in a[0].data.vertices:
        v.co.z = max(v.co.z, 0.0)
    for sg in (-1, 1):
        a.append(boya(elips((1.13, sg * 0.065, 0.87), (0.02, 0.03, 0.045)), koyu))
        a += goz((0.86, sg * 0.28, 1.05), 0.062, (0.6, sg, 0.1), beyaz, siyah)
        a.append(boya(elips((0.88, sg * 0.315, 0.87), (0.06, 0.03, 0.04), (0, 0, sg * -0.6)), koyu))
    a += [boya(q, deri) for q in yol_tup([(-0.62, 0, 0.85), (-0.78, 0.08, 0.95), (-0.80, -0.06, 1.05), (-0.90, 0, 0.98)], [0.04, 0.035, 0.035, 0.03])]
    return _kok("DomuzK", a)


def benekli():
    """Zürafa deseni: 'koor' vertex niteliğindeki dinlenme konumundan Voronoi benek; boyun bükülünce desen kaymaz."""
    m = malzeme("Benek", (1.0, 0.55, 0.12), rough=0.42, coat=0.35)
    nt = m.node_tree
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "koor"
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.feature = "DISTANCE_TO_EDGE"
    v.inputs["Scale"].default_value = 3.6
    r = nt.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[1].position = 0.075, 0.10
    e[0].color, e[1].color = (1.0, 0.62, 0.20, 1), (0.42, 0.09, 0.012, 1)
    nt.links.new(a.outputs["Vector"], v.inputs["Vector"])
    nt.links.new(v.outputs["Distance"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def koor(o, kayma=(0, 0, 0)):
    n = o.data.attributes.new("koor", "FLOAT_VECTOR", "POINT")
    for d, v in zip(n.data, o.data.vertices):
        d.vector = v.co + Vector(kayma)


BOYUN_TABAN, BOYUN_L, BOYUN_N, BOYUN_YAN = (0.34, 1.16), 1.95, 60, 40


def boyun_yolu(aci, taban=0.55, on=0.16):
    """Boynun orta çizgisi: [(x, z, teğet açısı)]. aci=0 dik (hafif öne), aci>0 geriye yatar; bükülme tabanda toplanır."""
    x, z = BOYUN_TABAN
    yol, ds = [], BOYUN_L / BOYUN_N
    for j in range(BOYUN_N + 1):
        s = j / BOYUN_N
        u = min(1.0, s / taban)
        t = on * (1 - min(1.0, abs(aci) / 0.8)) - aci * u * u * (3 - 2 * u)     # düşeyden öne doğru açı
        yol.append((x, z, t))
        x += math.sin(t) * ds
        z += math.cos(t) * ds
    return yol


def zurafa():
    """+x'e bakan zürafa; ayaklar z=0. (kök, boyun nesnesi, baş kökü) döner; duruş boyun_kur ile verilir."""
    ben = benekli()
    krem = malzeme("ZurafaKrem", (1.0, 0.66, 0.30), rough=0.42, coat=0.35)
    kahve = malzeme("ZurafaKahve", (0.20, 0.04, 0.008), rough=0.4, coat=0.4)
    pembe = malzeme("ZurafaPembe", (1.0, 0.25, 0.30), rough=0.5, coat=0.2)
    beyaz = malzeme("ZurafaBeyaz", (0.95, 0.95, 0.95), rough=0.2, coat=0.8)
    siyah = malzeme("ZurafaSiyah", (0.01, 0.01, 0.015), rough=0.08, coat=1.0)
    p = [elips((-0.05, 0, 0.98), (0.58, 0.36, 0.34), (0, -0.12, 0)), elips((0.33, 0, 1.12), (0.25, 0.25, 0.24))]
    for x in (-0.40, 0.32):
        for y in (-0.20, 0.20):
            p += yol_tup([(x, y, 0.95), (x, y, 0.5), (x, y, 0.12)], [0.15, 0.115, 0.125])
    g = kaynat("ZurafaGovde", p, ben)
    for v in g.data.vertices:
        v.co.z = max(v.co.z, 0.0)
    koor(g)
    a = [g] + [boya(elips((x, y, 0.07), (0.14, 0.14, 0.085)), kahve) for x in (-0.40, 0.32) for y in (-0.20, 0.20)]
    a += [boya(q, krem) for q in yol_tup([(-0.60, 0, 1.08), (-0.78, 0, 0.95), (-0.80, 0, 0.70)], [0.04, 0.03, 0.03])]
    a.append(boya(elips((-0.80, 0, 0.62), (0.06, 0.06, 0.11)), kahve))
    kok = _kok("ZurafaK", a)
    # boyun: dinlenme deseni sabit, köşeler her karede boyun_kur ile taşınır
    n = BOYUN_YAN
    v = [(0, 0, 0)] * ((BOYUN_N + 1) * n)
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(BOYUN_N) for i in range(n)]
    me = bpy.data.meshes.new("Boyun")
    me.from_pydata(v, [], f)
    me.materials.append(ben)
    for q in me.polygons:
        q.use_smooth = True
    b = bpy.data.objects.new("Boyun", me)
    bpy.context.scene.collection.objects.link(b)
    b.parent = kok
    # baş: yerel eksenler x = burun yönü, z = boynun devamı
    q = [elips((0.06, 0, 0.12), (0.25, 0.22, 0.22)), elips((0.36, 0, 0.03), (0.24, 0.165, 0.15))]
    h = [kaynat("ZurafaBas", q, krem, voxel=0.02)]
    for sg in (-1, 1):
        h += [boya(w, krem) for w in yol_tup([(-0.02, sg * 0.10, 0.26), (-0.05, sg * 0.12, 0.40), (-0.06, sg * 0.125, 0.48)], [0.035, 0.03, 0.03])]
        h.append(boya(elips((-0.06, sg * 0.125, 0.51), (0.06,) * 3), kahve))
        h.append(boya(elips((-0.10, sg * 0.30, 0.20), (0.05, 0.15, 0.075), (sg * 0.25, 0, sg * 0.3)), krem))
        h += goz((0.16, sg * 0.195, 0.18), 0.062, (0.4, sg, 0.15), beyaz, siyah)
        h.append(boya(elips((0.565, sg * 0.06, 0.07), (0.018, 0.02, 0.028)), kahve))
        h.append(boya(elips((0.24, sg * 0.185, 0.02), (0.05, 0.025, 0.035), (0, 0, sg * -0.4)), pembe))
    bas = _kok("ZurafaBasK", h)
    bas.parent = kok
    bas.rotation_mode = "XYZ"
    y0 = boyun_yolu(0.0)
    boyun_yaz(b, y0)
    koor(b, (0.13, 0.07, 0.0))
    return kok, b, bas


def boyun_yaricap(s):
    return 0.215 - 0.085 * min(1.0, s * 1.5)


def boyun_yaz(b, yol):
    n = BOYUN_YAN
    co = []
    for j, (x, z, t) in enumerate(yol):
        r = boyun_yaricap(j / BOYUN_N)
        for i in range(n):
            w = 2 * math.pi * i / n
            e = r * math.cos(w)
            co += [x + e * math.cos(t), r * math.sin(w), z - e * math.sin(t)]
    b.data.vertices.foreach_set("co", co)
    b.data.update()


def boyun_kur(b, bas, aci, bas_egim=0.0):
    """Duruşu uygular; bas_egim > 0 burnu aşağı indirir."""
    yol = boyun_yolu(aci)
    boyun_yaz(b, yol)
    x, z, t = yol[-1]
    bas.location = (x, 0, z)
    bas.rotation_euler = (0, t + bas_egim, 0)
