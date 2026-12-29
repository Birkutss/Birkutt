"""
Burn Window, Bölüm 1 deneme sahnesi: kurye dron, üç avcı ve kapanan kapı.

    P=/opt/studyo/ortam/bin/python
    $P film/bw01_kovalamaca.py --cikti cikti/bw01on --kareler 12,30,60,86
    $P film/bw01_kovalamaca.py --cikti cikti/bw01
"""
import argparse
import math
import os
import random

import bpy
from mathutils import Euler, Matrix, Vector

FPS, KARE, KESME = 24, 100, 46   # KESME: 2. plana geçilen kare
HIZ = 42.0                       # birim/sn
KAPI_KARE = 88
KAPI_Y = HIZ * KAPI_KARE / FPS
VURUS = [(9, -4.2, 0.8), (17, 4.3, -1.2), (25, -4.3, -0.6), (33, 4.2, 1.4), (41, -4.2, 1.0),
         (52, 4.2, 0.2), (61, -4.2, 1.3), (70, 4.2, 1.0), (79, -4.2, -0.5)]


def mat(ad, renk=(0.1, 0.1, 0.1), puruz=0.5, metal=0.0, isik=None, guc=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = puruz
    b.inputs["Metallic"].default_value = metal
    if isik:
        b.inputs["Emission Color"].default_value = (*isik, 1)
        b.inputs["Emission Strength"].default_value = guc
    return m


KUP_V = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
KUP_F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def kutular(ad, liste, malzeme, ebeveyn=None):
    """(merkez, boyut[, euler]) listesini tek ağda birleştirir."""
    v, f = [], []
    for k in liste:
        d = Matrix.Translation(k[0]) @ (Euler(k[2]).to_matrix().to_4x4() if len(k) > 2 else Matrix())
        t = len(v)
        v += [tuple(d @ Vector((a * s for a, s in zip(p, k[1])))) for p in KUP_V]
        f += [tuple(t + i for i in y) for y in KUP_F]
    m = bpy.data.meshes.new(ad)
    m.from_pydata(v, [], f)
    m.materials.append(malzeme)
    o = bpy.data.objects.new(ad, m)
    bpy.context.collection.objects.link(o)
    o.parent = ebeveyn
    return o


def kure(r, yer, malzeme, ebeveyn=None, olcek=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=yer, segments=32, ring_count=16)
    o = bpy.context.object
    o.scale, o.parent = olcek, ebeveyn
    o.data.materials.append(malzeme)
    bpy.ops.object.shade_smooth()
    return o


def isik(tur, yer, renk, guc, ebeveyn=None, boy=0.2):
    d = bpy.data.lights.new("isik", tur)
    d.color, d.energy = renk, guc
    if tur == "POINT":
        d.shadow_soft_size = boy
    o = bpy.data.objects.new("isik", d)
    o.location, o.parent = yer, ebeveyn
    bpy.context.collection.objects.link(o)
    return o


def hendek():
    r = random.Random(7)
    y0, y1 = -40, KAPI_Y + 60
    govde, koyu, serit = [], [], []
    for yan in (-1, 1):
        govde.append(((yan * 6.5, (y0 + y1) / 2, 0), (2, y1 - y0, 14)))
        y = y0
        while y < y1:
            boy = r.uniform(1.2, 5)
            z = -4
            while z < 6.5:
                h = r.uniform(0.6, 2.4)
                cik = r.choice((0.15, 0.3, 0.6, 1.0))
                (govde if r.random() < 0.7 else koyu).append(
                    ((yan * (5.5 - cik / 2), y + boy / 2, z + h / 2), (cik, boy * 0.94, h * 0.92)))
                if r.random() < 0.13:
                    serit.append(((yan * (5.5 - cik - 0.02), y + boy / 2, z + h / 2), (0.05, boy * 0.7, 0.07)))
                z += h
            y += boy
    govde.append(((0, (y0 + y1) / 2, -5), (14, y1 - y0, 1)))
    y = y0
    while y < y1:
        boy = r.uniform(1.5, 4)
        for x in (-4, -2.2, 0, 2.2, 4):
            h = r.uniform(0.1, 0.9)
            koyu.append(((x + r.uniform(-.3, .3), y + boy / 2, -4.5 + h / 2), (r.uniform(1, 2), boy * 0.9, h)))
        y += boy
    y = y0 + 6
    while y < y1:   # üstten geçen köprüler: hız hissi ve ritmik gölge
        koyu.append(((0, y, 5.4), (12, r.uniform(1, 3), 0.8)))
        serit.append(((0, y - 0.2, 4.96), (5, 0.12, 0.05)))
        y += r.choice((14, 19, 24))
    kutular("govde", govde, mat("celik", (0.16, 0.17, 0.19), 0.42, 0.7))
    kutular("koyu", koyu, mat("koyu", (0.05, 0.055, 0.065), 0.5, 0.6))
    kutular("serit", serit, mat("serit", isik=(1.0, 0.55, 0.22), guc=3.2))


def yol(k):
    """Kuryenin k. karedeki konumu ve yatışı."""
    t = k / FPS
    sakin = min(1.0, max(0.0, (KAPI_KARE - 4 - k) / 18))   # kapıya yaklaşınca ortala
    x = sakin * (1.5 * math.sin(3.1 * t) + 0.5 * math.sin(7.3 * t + 1))
    z = sakin * (0.7 * math.sin(2.3 * t + 0.6)) - 0.2
    vx = sakin * (1.5 * 3.1 * math.cos(3.1 * t) + 0.5 * 7.3 * math.cos(7.3 * t + 1))
    return Vector((x, HIZ * t, z)), Euler((0, 0.10 * vx + (1 - sakin) * 1.35, -0.03 * vx))


def anahtarla(o, fonk, k0=1, k1=KARE):
    onceki = None
    for k in range(k0, k1 + 2):
        o.location, d = fonk(k)
        o.keyframe_insert("location", frame=k)
        if d is not None:
            if onceki:
                d = d.to_matrix().to_euler("XYZ", onceki)   # 180 derecede ters yönden tam tur atmasın
            onceki = d.copy()
            o.rotation_euler = d
            o.keyframe_insert("rotation_euler", frame=k)


def gorunur(o, k0, k1):
    for k, gizli in ((0, True), (k0, False), (k1 + 1, True)):
        o.hide_render = gizli
        o.keyframe_insert("hide_render", frame=k)


def bos(ad):
    o = bpy.data.objects.new(ad, None)
    bpy.context.collection.objects.link(o)
    return o


def kurye():
    g = bos("kurye")
    beyaz = mat("beyaz", (0.75, 0.73, 0.68), 0.35, 0.1)
    turuncu = mat("turuncu", (0.85, 0.22, 0.03), 0.4)
    gri = mat("gri", (0.08, 0.08, 0.09), 0.4, 0.8)
    alev = mat("alev", isik=(0.05, 0.42, 1.0), guc=11)
    kure(0.34, (0, 0, 0), beyaz, g, (1, 1.15, 0.9))
    kure(0.19, (0, 0.27, 0.03), gri, g)
    kure(0.105, (0, 0.40, 0.04), mat("goz", isik=(0.05, 0.62, 0.9), guc=4), g)
    for s in (-1, 1):
        kutular("kol", [((s * 0.42, -0.05, 0), (0.3, 0.12, 0.06))], gri, g)
        kure(0.14, (s * 0.60, -0.08, 0), turuncu, g, (0.85, 2.0, 0.85))
        kure(0.095, (s * 0.60, -0.36, 0), alev, g, (0.8, 1.6, 0.8))
        kutular("anten", [((s * 0.12, -0.2, 0.36), (0.02, 0.02, 0.3), (0.4, 0, 0))], gri, g)
    # Taşıdığı şey: parlayan küçük kapsül
    kutular("kafes", [((0, 0, -0.40), (0.34, 0.5, 0.05)), ((0, 0.22, -0.52), (0.34, 0.05, 0.22)),
                      ((0, -0.22, -0.52), (0.34, 0.05, 0.22))], gri, g)
    kure(0.11, (0, 0, -0.53), mat("kapsul", isik=(0.10, 0.9, 0.12), guc=7), g, (1, 1.5, 1))
    isik("POINT", (0, -0.9, 0.1), (0.3, 0.75, 1.0), 90, g)
    isik("POINT", (0, 1.0, 0.7), (0.6, 0.85, 1.0), 22, g)
    anahtarla(g, yol)


def avcilar():
    siyah = mat("siyah", (0.02, 0.02, 0.024), 0.28, 0.9)
    kirmizi = mat("kirmizi", isik=(1.0, 0.012, 0.004), guc=9)
    for i, (dx, dz, geri) in enumerate(((-1.7, 0.9, 6.0), (1.8, 0.5, 7.6), (0.2, 2.0, 9.8))):
        g = bos(f"avci{i}")
        kutular("govde", [((0, 0, 0), (0.5, 1.5, 0.28)), ((0, 0.65, 0.02), (0.3, 0.7, 0.18)),
                          ((-0.62, -0.1, 0.12), (1.0, 0.55, 0.07), (0, 0.45, 0.35)), ((0.62, -0.1, 0.12), (1.0, 0.55, 0.07), (0, -0.45, -0.35)),
                          ((-0.62, -0.1, -0.16), (1.0, 0.4, 0.06), (0, -0.5, 0.35)), ((0.62, -0.1, -0.16), (1.0, 0.4, 0.06), (0, 0.5, -0.35))], siyah, g)
        kutular("goz", [((0, 1.01, 0.03), (0.24, 0.03, 0.05)), ((-1.0, 0.0, 0.36), (0.05, 0.5, 0.05)), ((1.0, 0.0, 0.36), (0.05, 0.5, 0.05))], kirmizi, g)
        isik("POINT", (0, 1.4, 0.2), (1.0, 0.06, 0.02), 60, g)

        def konum(k, dx=dx, dz=dz, geri=geri, i=i):
            p, _ = yol(k - 5 - 2 * i)
            q, _ = yol(k)
            yakin = geri - 1.8 * min(1, k / KESME)
            t = k / FPS
            return (Vector((0.6 * p.x + dx, q.y - yakin, 0.6 * p.z + dz + 0.12 * math.sin(9 * t + i))),
                    Euler((0, 0.35 * math.sin(3.1 * t - 0.5 - i), 0)))
        anahtarla(g, konum)
        for o in [g, *g.children]:
            gorunur(o, 1, KESME - 1)


def lazerler():
    m = mat("lazer", isik=(1.0, 0.02, 0.006), guc=16)
    ates = mat("ates", isik=(1.0, 0.30, 0.05), guc=16)
    kor = mat("kor", isik=(1.0, 0.22, 0.03), guc=9)
    r = random.Random(3)
    for n, (kv, hx, hz) in enumerate(VURUS):
        ileri = 3.5 if kv < KESME else 13
        hedef = Vector((hx, yol(kv)[0].y - ileri * (0.6 if kv < KESME else -1), hz))
        bas = Vector((-0.4 * hx, yol(kv)[0].y - 14, 1.2))
        yon = (hedef - bas).normalized()
        o = kutular(f"lazer{n}", [((0, 0, 0), (0.05, 2.6, 0.05))], m)
        o.rotation_euler = yon.to_track_quat("Y", "Z").to_euler()
        for k in range(kv - 6, kv + 1):
            o.location = bas.lerp(hedef, (k - kv + 6) / 6)
            o.keyframe_insert("location", frame=k)
        gorunur(o, kv - 6, kv - 1)
        # İsabet: parlama, ışık ve kıvılcımlar
        p = kure(0.5, hedef, ates)
        for k, b in ((kv, 0.5), (kv + 2, 1.3), (kv + 5, 0.1)):
            p.scale = (b, b, b)
            p.keyframe_insert("scale", frame=k)
        gorunur(p, kv, kv + 5)
        ic = isik("POINT", hedef - Vector((math.copysign(1.0, hx), 0, 0)), (1.0, 0.5, 0.2), 0, boy=0.6)
        for k, e in ((kv - 1, 0), (kv, 2600), (kv + 3, 900), (kv + 7, 0)):
            ic.data.energy = e
            ic.data.keyframe_insert("energy", frame=k)
        for _ in range(14):
            v = Vector((-math.copysign(r.uniform(3, 11), hx), r.uniform(4, 34), r.uniform(-4, 7)))
            b = r.uniform(0.03, 0.10)
            s = kutular("kor", [((0, 0, 0), (b, b * 4, b))], kor)
            s.rotation_euler = v.to_track_quat("Y", "Z").to_euler()
            for k in range(kv, kv + 13, 3):
                t = (k - kv) / FPS
                s.location = hedef + v * t + Vector((0, 0, -9 * t * t))
                s.keyframe_insert("location", frame=k)
            gorunur(s, kv, kv + 12)


def kapi():
    celik = mat("kapi", (0.22, 0.20, 0.17), 0.45, 0.7)
    uyari = mat("uyari", isik=(1.0, 0.30, 0.01), guc=6)
    koyu = mat("kapikoyu", (0.03, 0.03, 0.035), 0.5, 0.6)
    for s in (-1, 1):
        g = bos("kanat")
        kutular("kanat", [((s * 3, 0, 0.5), (6, 1.4, 11))], celik, g)
        kutular("kaburga", [((s * (0.9 + 1.3 * i), -0.8, 0.5), (0.5, 0.3, 11)) for i in range(4)], koyu, g)
        kutular("uyari", [((s * 0.16, -0.74, z), (0.16, 0.06, 0.8), (0, s * 0.6, 0)) for z in range(-4, 6)], uyari, g)
        for k, a in ((KESME - 6, 4.6), (KAPI_KARE, 0.62), (KAPI_KARE + 4, 0.0)):
            g.location = (s * a, KAPI_Y, 0)
            g.keyframe_insert("location", frame=k)
    isik("POINT", (0, KAPI_Y - 3, 3.5), (1.0, 0.5, 0.12), 900, boy=0.5)
    isik("POINT", (0, KAPI_Y + 9, 1.5), (0.45, 0.8, 1.0), 5000, boy=1.5)   # kapının ardındaki soğuk ışık


def kameralar():
    r = random.Random(11)
    sars = {k: Vector((r.gauss(0, 1), 0, r.gauss(0, 1))) for k in range(-2, KARE + 4)}
    vurus = {k: max((max(0, 1 - (k - kv) / 6) for kv, *_ in VURUS if k >= kv), default=0) for k in range(-2, KARE + 4)}
    kam = []
    for ad, mercek in (("on", 30), ("arka", 24)):
        c = bpy.data.objects.new(ad, bpy.data.cameras.new(ad))
        c.data.lens, c.data.clip_end = mercek, 6000
        c.data.sensor_fit = "VERTICAL"
        bpy.context.collection.objects.link(c)
        kam.append(c)

    def bak(p, h):
        return (h - p).to_track_quat("-Z", "Y").to_euler()

    def on(k):
        q, _ = yol(k)
        s = sars[k] * (0.012 + 0.05 * vurus[k])
        p = Vector((0.7 * q.x + 0.9, q.y + 5.4 - 0.9 * k / KESME, 0.7 * q.z - 0.5)) + s
        return p, bak(p, Vector((0.88 * q.x + 0.1, q.y - 2, q.z + 0.55)) + s)

    def arka(k):
        q, _ = yol(k)
        s = sars[k] * (0.015 + 0.06 * vurus[k] + (0.12 if KAPI_KARE + 3 <= k <= KAPI_KARE + 6 else 0))
        y = q.y - 5.0
        sinir = KAPI_Y - 8.5   # kapı kapanırken kamera yavaşlayıp dışarıda kalır
        if y > sinir - 6:
            y = sinir - 6 * math.exp(-(y - sinir + 6) / 6)
        p = Vector((0.72 * q.x, y, 0.6 * q.z + 0.75)) + s
        return p, bak(p, Vector((0.86 * q.x, max(q.y, y) + 8, 0.45)) + s)

    anahtarla(kam[0], on)
    anahtarla(kam[1], arka)
    kam[1].data.lens = 24
    return kam


def ortam():
    s = bpy.context.scene
    w = bpy.data.worlds.new("uzay")
    s.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    n["Background"].inputs[0].default_value = (0.05, 0.11, 0.18, 1)   # sahneyi dolduran soğuk ışık
    n["Background"].inputs[1].default_value = 0.9
    # Kameranın gördüğü gökyüzü ayrı: koyu uzay ve yıldızlar
    gok, yildiz, rampa = n.new("ShaderNodeBackground"), n.new("ShaderNodeTexVoronoi"), n.new("ShaderNodeValToRGB")
    koor, isin, karis = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeLightPath"), n.new("ShaderNodeMixShader")
    yildiz.inputs["Scale"].default_value = 95
    e = rampa.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.9, 0.95, 1, 1)
    e[1].position, e[1].color = 0.085, (0.004, 0.009, 0.018, 1)
    l.new(koor.outputs["Generated"], yildiz.inputs["Vector"])
    l.new(yildiz.outputs["Distance"], rampa.inputs[0])
    l.new(rampa.outputs[0], gok.inputs[0])
    l.new(isin.outputs["Is Camera Ray"], karis.inputs[0])
    l.new(n["Background"].outputs[0], karis.inputs[1])
    l.new(gok.outputs[0], karis.inputs[2])
    l.new(karis.outputs[0], n["World Output"].inputs[0])
    # Halkalı dev gezegen: iki planda da görünsün diye önde ve arkada birer tane
    m = mat("gezegen", (0.55, 0.26, 0.13), 0.9)
    gur, dal = m.node_tree.nodes.new("ShaderNodeTexWave"), m.node_tree.nodes.new("ShaderNodeValToRGB")
    gur.bands_direction = "Z"
    gur.inputs["Scale"].default_value, gur.inputs["Distortion"].default_value = 0.0028, 7
    dal.color_ramp.elements[0].color, dal.color_ramp.elements[1].color = (0.30, 0.10, 0.05, 1), (0.80, 0.48, 0.28, 1)
    k = m.node_tree.nodes.new("ShaderNodeNewGeometry")
    m.node_tree.links.new(k.outputs["Position"], gur.inputs["Vector"])
    m.node_tree.links.new(gur.outputs[0], dal.inputs[0])
    m.node_tree.links.new(dal.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    for yer in ((-90, 1900, 560), (130, -1900, 520)):
        o = kure(330, yer, m)
        o.visible_shadow = False
    g = isik("SUN", (0, 0, 20), (1.0, 0.62, 0.36), 4.5)
    g.data.angle = 0.02
    g.rotation_euler = (0.55, 0.75, 0)


def kur():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.use_denoising, s.cycles.denoiser, s.cycles.max_bounces = True, "OPENIMAGEDENOISE", 4
    s.render.resolution_x, s.render.resolution_y = 540, 960
    s.render.fps, s.frame_start, s.frame_end = FPS, 1, KARE
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, 0.45
    s.render.motion_blur_position = "START"
    s.view_settings.view_transform = "AgX"
    ortam()
    hendek()
    kurye()
    avcilar()
    lazerler()
    kapi()
    return kameralar()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", required=True)
    p.add_argument("--kareler")
    p.add_argument("--ornek", type=int, default=16)
    a = p.parse_args()
    kam = kur()
    s = bpy.context.scene
    s.cycles.samples = a.ornek
    kok = os.path.abspath(a.cikti)
    os.makedirs(kok, exist_ok=True)
    for k in ([int(x) for x in a.kareler.split(",")] if a.kareler else range(1, KARE + 1)):
        yol_ = f"{kok}/k{k:04d}.png"
        if not a.kareler and os.path.exists(yol_):
            continue
        s.camera = kam[0 if k < KESME else 1]
        s.frame_set(k)
        s.render.filepath = yol_
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
