"""
"Last Magazine" görünüm denemesi: tek sinematik kare. Tüm modeller kodla kurulur.

    /opt/studyo/ortam/bin/python film/gorunum_son_sarjor.py --cikti cikti/sarjor.png [--en 1280 --ornek 96]
"""
import argparse
import math
import os
import random
import time

import bpy
from mathutils import Matrix, Vector

R = random.Random(7)


def node(nt, tip, **g):
    n = nt.nodes.new(tip)
    for k, v in g.items():
        n.inputs[k].default_value = v
    return n


def metal(ad, boya, pas=0.5, puruz=0.45, metalik=0.0):
    """Boyalı metal: kenarlarda çıplak çelik, lekeler halinde pas, girintilerde kir."""
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    L = nt.links.new
    koor = nt.nodes.new("ShaderNodeNewGeometry")
    n1 = node(nt, "ShaderNodeTexNoise", Scale=5.0, Detail=9.0, Roughness=0.7)
    n2 = node(nt, "ShaderNodeTexNoise", Scale=38.0, Detail=5.0, Roughness=0.6)
    for n in (n1, n2):
        L(koor.outputs["Position"], n.inputs["Vector"])
    # Kenar aşınması: yuvarlatılmış normal ile gerçek normalin farkı
    bev = node(nt, "ShaderNodeBevel", Radius=0.018)
    bev.samples = 2
    nokta = nt.nodes.new("ShaderNodeVectorMath")
    nokta.operation = "DOT_PRODUCT"
    L(bev.outputs[0], nokta.inputs[0])
    L(koor.outputs["True Normal"], nokta.inputs[1])
    kenar = nt.nodes.new("ShaderNodeMapRange")
    kenar.inputs[1].default_value, kenar.inputs[2].default_value = 0.995, 0.90
    L(nokta.outputs["Value"], kenar.inputs[0])
    carp = nt.nodes.new("ShaderNodeMath")
    carp.operation = "MULTIPLY"
    kes = nt.nodes.new("ShaderNodeMapRange")
    kes.inputs[1].default_value, kes.inputs[2].default_value = 0.42, 0.56
    L(n2.outputs[0], kes.inputs[0])
    L(kenar.outputs[0], carp.inputs[0])
    L(kes.outputs[0], carp.inputs[1])
    pasm = nt.nodes.new("ShaderNodeMapRange")
    pasm.inputs[1].default_value, pasm.inputs[2].default_value = 0.66 - 0.2 * pas, 0.74 - 0.2 * pas
    L(n1.outputs[0], pasm.inputs[0])

    def karis(a, bb, f):
        k = nt.nodes.new("ShaderNodeMix")
        k.data_type = "RGBA"
        for s, v in ((6, a), (7, bb)):
            if isinstance(v, tuple):
                k.inputs[s].default_value = (*v, 1)
            else:
                L(v, k.inputs[s])
        L(f, k.inputs[0])
        return k.outputs[2]

    ton = karis(tuple(c * 0.55 for c in boya), boya, n2.outputs[0])
    pasr = karis((0.045, 0.016, 0.008), (0.23, 0.075, 0.022), n2.outputs[0])
    r = karis(karis(ton, pasr, pasm.outputs[0]), (0.42, 0.41, 0.39), carp.outputs[0])
    ao = node(nt, "ShaderNodeAmbientOcclusion", Distance=0.12)
    ao.samples = 1
    kir = nt.nodes.new("ShaderNodeMapRange")
    kir.inputs[1].default_value, kir.inputs[2].default_value = 0.25, 0.8
    L(ao.outputs["AO"], kir.inputs[0])
    L(karis((0.012, 0.009, 0.007), r, kir.outputs[0]), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = metalik
    L(carp.outputs[0], b.inputs["Metallic"]) if metalik == 0 else None
    pr = nt.nodes.new("ShaderNodeMapRange")
    pr.inputs[3].default_value, pr.inputs[4].default_value = puruz - 0.15, puruz + 0.35
    L(n1.outputs[0], pr.inputs[0])
    L(pr.outputs[0], b.inputs["Roughness"])
    bump = node(nt, "ShaderNodeBump", Strength=0.22, Distance=0.01)
    L(n2.outputs[0], bump.inputs["Height"])
    L(bump.outputs[0], b.inputs["Normal"])
    return m


def duz(ad, renk, puruz=0.5, metalik=0.0, isik=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = puruz, metalik
    if isik:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*renk, 1), isik
    return m


def kutu(M, olcu, mat, pah=0.02, daral=1.0):
    """Pahlı kutu; daral: üst yüzün alt yüze oranı (zırh plakası biçimi)."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    for v in o.data.vertices:
        k = daral if v.co.z > 0 else 1
        v.co = Vector((v.co.x * olcu[0] * k, v.co.y * olcu[1] * k, v.co.z * olcu[2]))
    o.matrix_world = M
    b = o.modifiers.new("p", "BEVEL")
    b.width, b.segments = pah, 3
    o.data.materials.append(mat)
    return o


def silindir(p0, p1, r, mat, kose=32, pah=0.01, r2=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bpy.ops.mesh.primitive_cone_add(vertices=kose, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    o = bpy.context.object
    o.matrix_world = Matrix.LocRotScale((p0 + p1) / 2, d.to_track_quat("Z", "Y"), None)
    b = o.modifiers.new("p", "BEVEL")
    b.width, b.segments, b.limit_method = pah, 2, "ANGLE"
    o.data.materials.append(mat)
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    return o


def kablo(ps, r, mat):
    c = bpy.data.curves.new("k", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", r, 4
    s = c.splines.new("NURBS")
    s.points.add(len(ps) - 1)
    for q, p in zip(s.points, ps):
        q.co = (*p, 1)
    s.use_endpoint_u, s.order_u = True, 3
    o = bpy.data.objects.new("k", c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


def eksen(p0, p1, t=0.5, on=(0, -1, 0)):
    """Z ekseni p0->p1 olan, -Y yüzü 'on' yönüne bakan yerleşim matrisi."""
    p0, p1 = Vector(p0), Vector(p1)
    z = (p1 - p0).normalized()
    y = -(Vector(on) - z * Vector(on).dot(z)).normalized()
    x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = p0.lerp(p1, t)
    return M


def uzuv(p0, p1, en, B, C, K, on=(0, -1, 0)):
    """Kol/bacak parçası: iç mil, iki piston, üst üste binen zırh plakaları."""
    p0, p1 = Vector(p0), Vector(p1)
    u = (p1 - p0).length
    silindir(p0, p1, en * 0.24, C)
    M = eksen(p0, p1, 0.5, on)
    kutu(M @ Matrix.Translation((0, -en * 0.12, 0)), (en, en * 0.8, u * 0.62), B, 0.03, 0.86)
    kutu(M @ Matrix.Translation((0, -en * 0.5, u * 0.02)), (en * 0.62, en * 0.16, u * 0.46), B, 0.02, 0.8)
    for s in (-1, 1):
        a, b = M @ Vector((s * en * 0.42, en * 0.42, -u * 0.44)), M @ Vector((s * en * 0.42, en * 0.42, u * 0.44))
        silindir(a, a.lerp(b, 0.6), en * 0.085, C)
        silindir(a, b, en * 0.05, K)
        kutu(M @ Matrix.Translation((s * en * 0.52, -en * 0.1, u * 0.05)), (en * 0.08, en * 0.42, u * 0.3), B, 0.01)
        for k in range(3):   # cıvatalar
            c = M @ Vector((s * en * 0.24, -en * 0.58, u * (-0.14 + 0.14 * k)))
            silindir(c, c + (M.to_3x3() @ Vector((0, -0.02, 0))), 0.016, K, 6, 0.002)


def eklem(p, r, en, C, K):
    p = Vector(p)
    silindir(p - Vector((en / 2, 0, 0)), p + Vector((en / 2, 0, 0)), r, C)
    for s in (-1, 1):
        silindir(p + Vector((s * en / 2, 0, 0)), p + Vector((s * (en / 2 + 0.035), 0, 0)), r * 0.62, K)


def robot():
    B = metal("zirh", (0.115, 0.125, 0.085), 0.55)
    C = metal("celik", (0.055, 0.055, 0.058), 0.3, 0.4, 0.85)
    K = duz("krom", (0.32, 0.31, 0.29), 0.28, 1.0)
    G = duz("kaucuk", (0.012, 0.012, 0.013), 0.55)
    T = metal("tehlike", (0.42, 0.16, 0.02), 0.6)
    kalca, gogus = Vector((0, 0.25, 1.08)), Vector((0, -0.12, 2.25))
    for s in (-1, 1):
        h, d, a = (s * 0.36, 0.2, 1.08), (s * 0.62, -0.78, 1.16), (s * 0.60, -0.62, 0.2)
        uzuv(h, d, 0.36, B, C, K, (0, 0, 1))
        uzuv(a, d, 0.34, B, C, K)
        eklem(d, 0.19, 0.36, C, K)
        kutu(Matrix.Translation((d[0], d[1] - 0.17, d[2] + 0.05)) @ Matrix.Rotation(0.25, 4, "X"), (0.3, 0.1, 0.3), T if s > 0 else B, 0.03, 0.8)
        kutu(Matrix.Translation((a[0], a[1] - 0.12, 0.1)), (0.42, 0.8, 0.2), B, 0.04, 0.8)
        for k in (-1, 0, 1):
            kutu(Matrix.Translation((a[0] + k * 0.13, a[1] - 0.55, 0.075)), (0.11, 0.2, 0.13), C, 0.02, 0.8)
        o, e, w = (s * 0.86, 0.0, 2.2), (s * 1.08, -0.18, 1.55), (s * 0.55, -0.92, 1.42)
        uzuv(o, e, 0.3, B, C, K, (s, -0.4, 0))
        uzuv(e, w, 0.28, B, C, K, (s * 0.5, -0.3, 1))
        eklem(o, 0.2, 0.3, C, K)
        eklem(e, 0.15, 0.3, C, K)
        # Omuzluk: üst üste üç plaka
        for k in range(3):
            kutu(Matrix.Translation((s * (0.98 + 0.05 * k), -0.02, 2.42 - 0.13 * k)) @ Matrix.Rotation(s * (0.35 + 0.22 * k), 4, "Y"),
                 (0.52, 0.62 - 0.05 * k, 0.09), T if (k == 0 and s < 0) else B, 0.03, 0.9)
        # El: dizin üstünden kavrayan, boğumlu ve plakalı parmaklar
        av = eksen(w, (s * 0.6, -1.06, 1.38), 0.55, (0, -0.35, 1))
        kutu(av, (0.25, 0.1, 0.2), C, 0.025, 1.08)
        kutu(av @ Matrix.Translation((0, -0.06, 0)), (0.2, 0.05, 0.15), B, 0.018, 0.85)
        silindir(w, av.translation, 0.07, K)
        for k in range(4):
            x = s * 0.6 + (k - 1.5) * 0.066
            z = -0.012 * abs(k - 1.3)
            p = [Vector((x, -1.05, 1.375)), Vector((x * 1.01, -1.135, 1.29 + z)), Vector((x * 1.01, -1.14, 1.18 + z)), Vector((x, -1.09, 1.095 + z))]
            for i, (a1, b1) in enumerate(zip(p, p[1:])):
                M1 = eksen(a1, b1, 0.5, (0, -1, 0.4))
                kutu(M1, (0.05 - 0.004 * i, 0.055 - 0.005 * i, (b1 - a1).length * 0.8), C, 0.009, 0.9)
                kutu(M1 @ Matrix.Translation((0, -0.028, 0)), (0.036, 0.014, (b1 - a1).length * 0.55), B, 0.005, 0.8)
                silindir(a1 - Vector((0.03, 0, 0)), a1 + Vector((0.03, 0, 0)), 0.024, K, 14, 0.003)
        p = [Vector((s * 0.46, -0.98, 1.37)), Vector((s * 0.405, -1.06, 1.29)), Vector((s * 0.42, -1.1, 1.19))]
        for a1, b1 in zip(p, p[1:]):   # başparmak
            kutu(eksen(a1, b1, 0.5, (-s, -0.5, 0)), (0.055, 0.055, (b1 - a1).length * 0.85), C, 0.01, 0.88)
            silindir(a1 - Vector((0.02, 0.02, 0)), a1 + Vector((0.02, 0.02, 0)), 0.03, K, 14, 0.003)
        kablo([(s * 0.3, 0.32, 1.35), (s * 0.62, 0.42, 1.6), (s * 0.55, 0.36, 2.0), (s * 0.4, 0.2, 2.25)], 0.032, G)
        kablo([(s * 0.12, -0.42, 2.38), (s * 0.3, -0.62, 2.2), (s * 0.34, -0.5, 1.8), (s * 0.2, -0.12, 1.5)], 0.02, G)
    # Gövde
    M = eksen(kalca, gogus, 0.0)
    u = (gogus - kalca).length
    kutu(M @ Matrix.Translation((0, 0, 0.02)), (0.74, 0.5, 0.3), B, 0.04, 0.85)
    for k in range(4):   # bel boğumları
        kutu(M @ Matrix.Translation((0, 0, 0.22 + 0.085 * k)), (0.46 + 0.03 * k, 0.36, 0.06), C, 0.02)
    kutu(M @ Matrix.Translation((0, 0, u * 0.82)), (1.2, 0.72, 0.68), B, 0.06, 0.88)
    for s in (-1, 1):
        kutu(M @ Matrix.Translation((s * 0.29, -0.38, u * 0.86)) @ Matrix.Rotation(-0.14, 4, "X") @ Matrix.Rotation(s * 0.16, 4, "Z"), (0.5, 0.13, 0.5), B, 0.035, 0.84)
        for k in range(5):   # hava ızgarası
            kutu(M @ Matrix.Translation((s * 0.3, -0.36, u * 0.52 + 0.035 * k)), (0.3, 0.05, 0.016), C, 0.004)
        silindir(M @ Vector((s * 0.3, 0.42, u * 0.7)), M @ Vector((s * 0.3, 0.42, u * (1.02 if s > 0 else 1.2))), 0.09, C)
    kutu(M @ Matrix.Translation((0, -0.43, u * 0.8)), (0.14, 0.1, 0.42), C, 0.02)
    # Göğüs ayrıntıları: numara, paneller, mermi izleri, kopuk kablo
    yaz = bpy.data.curves.new("no", "FONT")
    yaz.body, yaz.size, yaz.extrude = "07", 0.2, 0.001
    yo = bpy.data.objects.new("no", yaz)
    yo.matrix_world = M @ Matrix.Translation((0.2, -0.452, u * 0.86)) @ Matrix.Rotation(-0.14, 4, "X") @ Matrix.Rotation(0.16, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    yaz.materials.append(metal("boya07", (0.5, 0.47, 0.4), 0.75))
    bpy.context.collection.objects.link(yo)
    for _ in range(26):
        x, z = R.uniform(-0.5, 0.5), u * R.uniform(0.62, 1.04)
        kutu(M @ Matrix.Translation((x, -0.37 - R.uniform(0.03, 0.06), z)), (R.uniform(0.03, 0.12), 0.05, R.uniform(0.02, 0.08)), C if R.random() < 0.6 else B, 0.006)
    for _ in range(9):
        q = M @ Vector((R.uniform(-0.48, 0.1), -0.44, u * R.uniform(0.74, 1.0)))
        silindir(q, q + Vector((0, -0.025, 0)), 0.022, K, 9, 0.004, 0.012)
    for s in (-1, 1):
        kutu(M @ Matrix.Translation((s * 0.56, -0.05, u * 0.82)), (0.12, 0.5, 0.5), C, 0.03, 0.9)
        kutu(M @ Matrix.Translation((s * 0.28, -0.1, u * 1.16)), (0.38, 0.4, 0.12), B, 0.03, 0.8)
    # Baş: öne eğik, tek göz
    bas = Matrix.Translation((0, -0.42, 2.66)) @ Matrix.Rotation(0.42, 4, "X")
    silindir((0, -0.15, 2.4), bas.translation, 0.12, C)
    onceki = set(bpy.data.objects)
    kutu(bas, (0.36, 0.44, 0.34), B, 0.05, 0.82)
    kutu(bas @ Matrix.Translation((0, -0.15, 0.13)), (0.42, 0.3, 0.09), B, 0.025, 0.9)
    kutu(bas @ Matrix.Translation((0, -0.2, -0.13)), (0.24, 0.12, 0.12), C, 0.02)
    for s in (-1, 1):
        silindir(bas @ Vector((s * 0.17, 0.02, 0)), bas @ Vector((s * 0.24, 0.02, 0)), 0.09, C)
    silindir(bas @ Vector((0.19, 0.1, 0.1)), bas @ Vector((0.24, 0.16, 0.62)), 0.008, K, 8, 0.001)
    kutu(bas @ Matrix.Translation((0, -0.225, 0.01)), (0.32, 0.05, 0.12), G, 0.015)
    silindir(bas @ Vector((0.05, -0.24, 0.01)), bas @ Vector((0.05, -0.275, 0.01)), 0.055, K)
    goz_mat = duz("goz", (1.0, 0.42, 0.08), isik=26)
    silindir(bas @ Vector((0.05, -0.27, 0.01)), bas @ Vector((0.05, -0.285, 0.01)), 0.036, goz_mat)
    g = bpy.data.lights.new("goz", "POINT")
    g.energy, g.color, g.shadow_soft_size = 7, (1, 0.45, 0.12), 0.04
    go = bpy.data.objects.new("goz", g)
    go.location = bas @ Vector((0.05, -0.4, -0.02))
    bpy.context.collection.objects.link(go)
    for r1, y1 in ((0.041, -0.288), (0.026, -0.287), (0.013, -0.287)):   # mercek halkaları
        bpy.ops.mesh.primitive_torus_add(major_radius=r1, minor_radius=0.0026, major_segments=40, minor_segments=8)
        o = bpy.context.object
        o.matrix_world = bas @ Matrix.Translation((0.05, y1, 0.01)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        o.data.materials.append(G)
    for x, z in ((-0.13, 0.13), (0.13, 0.13), (-0.06, 0.13), (-0.12, -0.02), (-0.12, 0.035)):   # cıvata ve çentikler
        q = bas @ Vector((x, -0.278 if z > 0.1 else -0.24, z))
        silindir(q, q + (bas.to_3x3() @ Vector((0, -0.016, 0))), 0.012, K, 6, 0.002)
    for k in range(5):
        kutu(bas @ Matrix.Translation((-0.055 + 0.027 * k, -0.262, -0.135)), (0.011, 0.012, 0.07), G, 0.002)
    bas_nesneler = [o for o in bpy.data.objects if o not in onceki]
    # Oturduğu mühimmat sandığı
    for x, z, a in ((-0.36, 0.23, 0.05), (0.42, 0.23, -0.06), (0.02, 0.69, 0.02)):
        S = Matrix.Translation((x, 0.42, z)) @ Matrix.Rotation(a, 4, "Z")
        kutu(S, (0.76 if z < 0.5 else 1.15, 0.78, 0.44), metal(f"sandik{x}", (0.05, 0.06, 0.035), 0.7), 0.025)
        for k in (-1, 1):
            kutu(S @ Matrix.Translation((k * 0.26, 0, 0)), (0.05, 0.82, 0.47), C, 0.01)
    # Yere dayalı makineli tüfek
    n0, n1 = Vector((-1.52, -0.62, 0.05)), Vector((-1.02, 0.05, 2.0))
    T1 = eksen(n0, n1, 0.0, (-0.6, -1, 0))
    def tk(x, y, z, olcu, mat, pah=0.012, daral=1.0, egim=0.0):
        return kutu(T1 @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(egim, 4, "X"), olcu, mat, pah, daral)

    def ts(a1, b1, r, mat, kose=24, pah=0.004, r2=None):
        return silindir(T1 @ Vector(a1), T1 @ Vector(b1), r, mat, kose, pah, r2)
    tk(0, 0, 0.66, (0.13, 0.2, 0.66), C)                         # gövde
    tk(0, 0.115, 0.7, (0.1, 0.05, 0.5), B, 0.015, 0.92)          # üst kapak
    tk(0, 0.0, 0.17, (0.07, 0.19, 0.3), B, 0.02, 0.72)           # dipçik
    tk(0, 0.0, 0.012, (0.085, 0.24, 0.03), G, 0.01)
    ts((0, 0.03, 0.2), (0, 0.03, 0.36), 0.035, C)
    tk(0, -0.16, 0.4, (0.055, 0.17, 0.08), G, 0.015, 1, 0.35)    # kabza
    tk(0, -0.125, 0.53, (0.02, 0.012, 0.16), C, 0.004)           # tetik korkuluğu
    ts((-0.11, -0.25, 0.74), (0.11, -0.25, 0.74), 0.165, B, 40, 0.012)   # tambur şarjör
    for x in (-0.115, 0.115):
        ts((x, -0.25, 0.74), (x * 1.08, -0.25, 0.74), 0.11, C, 40)
        ts((x, -0.25, 0.74), (x * 1.2, -0.25, 0.74), 0.03, K, 12)
        for k in range(6):
            c = k * math.pi / 3
            ts((x, -0.25 + 0.135 * math.cos(c), 0.74 + 0.135 * math.sin(c)), (x * 1.1, -0.25 + 0.135 * math.cos(c), 0.74 + 0.135 * math.sin(c)), 0.011, K, 6, 0.002)
    ts((0, 0, 0.95), (0, 0, 2.16), 0.03, C)                      # namlu ve delikli kılıf
    for k in range(8):
        ts((0, 0, 1.0 + 0.095 * k), (0, 0, 1.055 + 0.095 * k), 0.066, C, 28, 0.006)
    for k in range(4):
        c = k * math.pi / 2 + 0.78
        ts((0.055 * math.cos(c), 0.055 * math.sin(c), 0.98), (0.055 * math.cos(c), 0.055 * math.sin(c), 1.74), 0.012, K, 10)
    ts((0, 0, 2.08), (0, 0, 2.27), 0.05, K, 24, 0.006, 0.043)
    for k in range(3):
        ts((-0.056, 0, 2.12 + 0.05 * k), (0.056, 0, 2.12 + 0.05 * k), 0.012, G, 10, 0.001)
    ts((0, 0.1, 0.98), (0, 0.1, 1.6), 0.017, C, 14)              # gaz borusu, taşıma kolu, çatal ayak
    ts((0.0, 0.2, 0.98), (0.0, 0.2, 1.2), 0.022, G, 16)
    for z in (0.98, 1.2):
        ts((0, 0.05, z), (0, 0.2, z), 0.01, K, 10)
    for x in (-1, 1):
        ts((x * 0.05, -0.07, 1.72), (x * 0.085, -0.12, 1.12), 0.013, K, 10)
    return bas_nesneler, goz_mat, g


def kovanlar():
    """Yılların boş kovanı: robotun çevresinde yığınlar."""
    pirinc = metal("pirinc", (0.46, 0.27, 0.07), 0.35, 0.32, 0.9)
    silindir((0, 0, -0.065), (0, 0, 0.065), 0.019, pirinc, 14, 0.002, 0.017)
    ana = bpy.context.object
    ana.modifiers.clear()
    ana.location = (0, 0, -5)
    yiginlar = [(1.75, -0.7, 0.42, 0.62), (-1.95, -0.2, 0.36, 0.6), (0.0, -1.5, 0.10, 0.8), (2.6, 0.9, 0.5, 0.8)]

    def yuk(x, y):
        return sum(h * math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * s * s)) for a, b, h, s in yiginlar)

    bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=120, size=9)
    z = bpy.context.object
    for v in z.data.vertices:
        v.co.z = max(-0.05, yuk(v.co.x, v.co.y) - 0.06)
    z.data.materials.append(pirinc)
    for _ in range(9000):
        if R.random() < 0.72:
            a, b, h, s = R.choice(yiginlar)
            x, y = R.gauss(a, s * 1.05), R.gauss(b, s * 1.05)
        else:
            x, y = R.uniform(-4.5, 4.5), R.uniform(-4.2, 3)
        if abs(x) < 0.95 and -0.95 < y < 0.9:
            continue
        o = bpy.data.objects.new("kv", ana.data)
        o.location = (x, y, yuk(x, y) + R.uniform(0.0, 0.03) + 0.012)
        o.rotation_euler = (math.pi / 2 + R.gauss(0, 0.3), R.uniform(0, 6.3), R.uniform(0, 6.3))
        bpy.context.collection.objects.link(o)


def mekan(cizim=True):
    D = metal("kapi", (0.075, 0.09, 0.095), 0.4, 0.5)
    C = metal("kapic", (0.04, 0.042, 0.045), 0.5, 0.45, 0.6)
    y = 3.6
    for s in (-1, 1):
        for i in range(4):
            for k in range(5):
                kutu(Matrix.Translation((s * (0.72 + 1.42 * i), y + 0.1 * (i % 2), 0.75 + 1.52 * k)), (1.36, 0.3, 1.46), D, 0.05)
                kutu(Matrix.Translation((s * (0.72 + 1.42 * i), y - 0.17 + 0.1 * (i % 2), 0.75 + 1.52 * k)), (1.0, 0.08, 1.08), D, 0.03, 1)
        for x in (1.43, 4.27):
            kutu(Matrix.Translation((s * x, y - 0.28, 4)), (0.26, 0.34, 8), C, 0.03)
        for k in range(5):
            silindir((s * 0.16, y - 0.24, 1.2 + 1.5 * k), (s * 0.62, y - 0.24, 1.2 + 1.5 * k), 0.1, C)
        for x in (2.7, 3.0, 3.22) if s < 0 else (4.7, 4.95):
            silindir((s * x, y - 0.32, 0), (s * x, y - 0.32, 8), 0.06 + 0.03 * (x == 3.0), C)
    # Islak zemin
    m = metal("zemin", (0.05, 0.05, 0.052), 0.3, 0.3)
    bpy.ops.mesh.primitive_plane_add(size=40)
    bpy.context.object.data.materials.append(m)
    for _ in range(130):
        x, yy, b = R.uniform(-6, 6), R.uniform(-3.5, 3.2), R.uniform(0.05, 0.32)
        if abs(x) < 1.5 and yy > -2.6:
            continue
        kutu(Matrix.Translation((x, yy, b * 0.3)) @ Matrix.Rotation(R.uniform(0, 6), 4, (R.random(), R.random(), 1)), (b * 1.5, b, b * 0.7), D, 0.02)
    if not cizim:
        return
    # Çocuğun tebeşir çizimi: robot, el ele çocuk, güneş
    T = duz("tebesir", (0.85, 0.82, 0.74), 0.95)
    ox, oz, e = 2.72, 1.0, 0.92

    def ciz(ps, r=0.009):
        kablo([(ox + (x + R.gauss(0, .016)) * e, y - 0.215, oz + (z + R.gauss(0, .016)) * e) for x, z in ps], r, T)

    def kare(x, z, a, b):
        for p, q in (((x, z), (x + a, z)), ((x + a, z), (x + a, z + b)), ((x + a, z + b), (x, z + b)), ((x, z + b), (x, z))):
            ciz([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q])
    kare(0, .45, .5, .5), kare(.1, 1.0, .3, .25)
    ciz([(.25 + .05 * math.cos(t), 1.13 + .05 * math.sin(t)) for t in [k * .7 for k in range(11)]])
    for a, b in (((.12, .45), (.1, 0)), ((.38, .45), (.4, 0)), ((0, .85), (-.25, .5)), ((.5, .85), (.8, .5)), ((.8, .5), (1.0, .45)), ((1.0, .55), (1.0, .25)), ((1.0, .25), (.9, 0)), ((1.0, .25), (1.1, 0)), ((1.0, .45), (1.18, .6))):
        ciz([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b])
    ciz([(1.0 + .11 * math.cos(t), .66 + .11 * math.sin(t)) for t in [k * .6 for k in range(12)]])
    ciz([(1.05 + .12 * math.cos(t), 1.45 + .12 * math.sin(t)) for t in [k * .6 for k in range(12)]])
    for k in range(8):
        a = k * math.pi / 4
        ciz([(1.05 + r * math.cos(a), 1.45 + r * math.sin(a)) for r in (.17, .22, .28)])


def isik(tur, yer, hedef, guc, renk, boy=0.3, aci=None):
    l = bpy.data.lights.new("i", tur)
    l.energy, l.color = guc, renk
    if tur == "AREA":
        l.size = boy
    else:
        l.shadow_soft_size = boy
    if aci:
        l.spot_size, l.spot_blend = math.radians(aci), 0.4
    o = bpy.data.objects.new("i", l)
    o.location = yer
    o.rotation_euler = (Vector(hedef) - Vector(yer)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    return l


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", required=True)
    p.add_argument("--en", type=int, default=1280)
    p.add_argument("--ornek", type=int, default=96)
    a = p.parse_args()
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    robot(), mekan()
    s = bpy.context.scene
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.045, 0.06, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    # Sis
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -2, 4))
    o = bpy.context.object
    o.scale = (16, 13, 9)
    m = bpy.data.materials.new("sis")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    v = node(nt, "ShaderNodeVolumeScatter", Density=0.02, Anisotropy=0.45)
    nt.links.new(v.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    o.data.materials.append(m)
    # Işık: tepeden soğuk huzme, arkadan kenar, çizime sıcak lamba
    isik("SPOT", (-2.6, 1.8, 8.0), (0.1, -0.2, 1.4), 3800, (0.62, 0.86, 1.0), 0.12, 34)
    isik("AREA", (3.6, 2.4, 4.2), (0, 0, 2.0), 170, (0.45, 0.75, 1.0), 1.2)
    isik("SPOT", (3.7, 1.6, 4.0), (3.2, 3.5, 1.75), 640, (1.0, 0.58, 0.25), 0.05, 62)
    isik("AREA", (-4.0, -4.5, 2.4), (0, 0, 1.6), 120, (1.0, 0.62, 0.36), 2.5)
    c = bpy.data.objects.new("kam", bpy.data.cameras.new("kam"))
    bpy.context.collection.objects.link(c)
    s.camera = c
    c.location = (-1.35, -6.6, 1.05)
    c.rotation_euler = (Vector((1.0, 0, 1.6)) - c.location).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = 34
    c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, 6.4, 1.6
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.denoiser = a.ornek, True, "OPENIMAGEDENOISE"
    s.cycles.max_bounces, s.cycles.volume_bounces = 6, 1
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.35
    s.render.resolution_x, s.render.resolution_y = a.en, int(a.en / 2.39) // 2 * 2
    kovanlar()   # en sonda: binlerce nesne varken bpy.ops yavaşlar
    s.render.filepath = os.path.abspath(a.cikti)
    print("KURULDU", round(time.time() - t0), flush=True)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
