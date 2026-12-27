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
