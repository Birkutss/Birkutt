"""
Müşteriye gösterilecek üç örnek döngü: serum (ürün), kutu içecek ve logo.

Etiketlerde gerçek marka yoktur: "YOUR BRAND" yazısı müşterinin adıyla değişir
(--marka "ADINIZ"). Logo örneği Pixel Drop kanalının kendi markasıdır.

Kullanım:
    python3 blender3d/ornekler.py serum --cikti cikti/serum --kareler 1,31,61 --onizleme
    python3 blender3d/ornekler.py serum --cikti cikti/serum
    python3 blender3d/montaj.py cikti/serum --tur 2 --video ornekler/ornek-1-serum.mp4

serum ve icecek 4 sn'lik döngüdür (montajda --tur 2 ile 8 sn). logo 8 sn'dir;
hareket zamanda simetrik olduğu için 121 kare render edilir, kalanı ayna kopyadır.
"""
import argparse
import json
import math
import os
import random
import shutil

import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

FPS = 30
TAU = 2 * math.pi
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


# ---------- ortak ----------
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * t * (t * (6 * t - 15) + 10)


def malzeme(ad, renk, rough=0.35, metal=0.0, kat=0.0, cam=0.0, ior=1.45, emis=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = kat
    b.inputs["Transmission Weight"].default_value = cam
    b.inputs["IOR"].default_value = ior
    if emis:
        b.inputs["Emission Color"].default_value = (*renk, 1)
        b.inputs["Emission Strength"].default_value = emis
    return m


def bagla(o, ebeveyn=None):
    if ebeveyn:
        o.parent = ebeveyn
    return o


def bos(ad):
    o = bpy.data.objects.new(ad, None)
    bpy.context.scene.collection.objects.link(o)
    return o


def kutu(olcu, pah, m, konum=(0, 0, 0), ebeveyn=None, seg=6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.active_object
    for v in o.data.vertices:
        v.co = Vector((v.co.x * olcu[0], v.co.y * olcu[1], v.co.z * olcu[2]))
    b = o.modifiers.new("Pah", "BEVEL")
    b.width, b.segments = pah, seg
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    o.location = konum
    return bagla(o, ebeveyn)


def kure(r, m, konum=(0, 0, 0), ebeveyn=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24, location=konum)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return bagla(o, ebeveyn)


def torna(profil, m, ebeveyn=None, n=128, uv=False):
    """(yarıçap, z) noktalarını z ekseni etrafında döndürür. uv: silindirik doku."""
    v, f, uvler = [], [], []
    for r, z in profil:
        for i in range(n):
            a = TAU * i / n
            v.append((r * math.sin(a), -r * math.cos(a), z))
    z0, z1 = profil[0][1], profil[-1][1]
    for k in range(len(profil) - 1):
        for i in range(n):
            j = (i + 1) % n
            f.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
            va, vb = ((profil[q][1] - z0) / ((z1 - z0) or 1) for q in (k, k + 1))
            uvler += [(i / n, va), ((i + 1) / n, va), ((i + 1) / n, vb), (i / n, vb)]
    me = bpy.data.meshes.new("Torna")
    me.from_pydata(v, [], f)
    if uv:
        kat = me.uv_layers.new(name="UV")
        for l, c in zip(kat.data, uvler):
            l.uv = c
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.materials.append(m)
    me.update()
    o = bpy.data.objects.new("Torna", me)
    bpy.context.scene.collection.objects.link(o)
    return bagla(o, ebeveyn)


def yazi(metin, boy, m, konum, ebeveyn=None, kalinlik=0.004, aralik=1.0, en=None):
    c = bpy.data.curves.new("Yazi", "FONT")
    c.body, c.size, c.extrude = metin, boy, kalinlik
    c.font = bpy.data.fonts.load(FONT, check_existing=True)
    c.align_x, c.align_y = "CENTER", "CENTER"
    c.space_character = aralik
    c.materials.append(m)
    o = bpy.data.objects.new("Yazi", c)
    bpy.context.scene.collection.objects.link(o)
    o.location = konum
    o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    if en and o.dimensions.x > en:   # uzun marka adı etikete sığsın
        c.size *= en / o.dimensions.x
    return bagla(o, ebeveyn)


def isik(konum, enerji, boy, renk=(1, 1, 1), hedef=(0, 0, 0)):
    l = bpy.data.lights.new("Isik", "AREA")
    l.energy, l.size, l.color = enerji, boy, renk
    o = bpy.data.objects.new("Isik", l)
    o.location = konum
    o.rotation_euler = (Vector(hedef) - Vector(konum)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def kamera(konum, hedef, lens):
    c = bpy.data.cameras.new("Kamera")
    c.lens = lens
    o = bpy.data.objects.new("Kamera", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o

    def yonelt(k, h=hedef):
        o.location = k
        o.rotation_euler = (Vector(h) - Vector(k)).to_track_quat("-Z", "Y").to_euler()
    yonelt(konum)
    return yonelt


def sahne(carpan, ornek, dunya, guc, sicrama):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.fps, r.engine = FPS, "CYCLES"
    r.resolution_x, r.resolution_y = round(1080 * carpan), round(1920 * carpan)
    r.image_settings.file_format = "PNG"
    r.use_persistent_data = True
    c = sc.cycles
    c.device, c.samples = "CPU", ornek
    c.use_denoising = c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.05
    c.max_bounces, c.transmission_bounces = sicrama, sicrama
    c.caustics_reflective = c.caustics_refractive = False
    sc.view_settings.view_transform = "Khronos PBR Neutral"  # marka renklerini soldurmaz
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*dunya, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = guc
    sc.world = w
    return sc


def fon(ic, dis, y=9, merkez=0.0, yaricap=7.5):
    """Kameranın gördüğü ışımalı arka plan: ortası açık, kenarı koyu."""
    m = bpy.data.materials.new("Fon")
    m.use_nodes = True
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    n.clear()
    geo, uz, har, ramp, em, out = (n.new("ShaderNode" + x) for x in (
        "NewGeometry", "VectorMath", "MapRange", "ValToRGB", "Emission", "OutputMaterial"))
    uz.operation = "DISTANCE"
    uz.inputs[1].default_value = (0, y, merkez)
    har.inputs["From Max"].default_value = yaricap
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (*ic, 1), (*dis, 1)
    l.new(geo.outputs["Position"], uz.inputs[0])
    l.new(uz.outputs["Value"], har.inputs["Value"])
    l.new(har.outputs["Result"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], em.inputs["Color"])
    l.new(em.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, y, 0), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(m)


# ---------- 1. serum ----------
def serum(carpan, ornek, marka):
    sahne(carpan, ornek, (0.95, 0.5, 0.55), 0.6, 6)
    zemin = [malzeme(f"Z{i}", c, 0.4, kat=0.3) for i, c in enumerate(
        [(0.93, 0.42, 0.42), (0.97, 0.60, 0.55), (0.98, 0.76, 0.68)])]
    fon((1.0, 0.72, 0.62), (0.86, 0.30, 0.33), y=13, merkez=1.5)
    altin = malzeme("Altin", (0.95, 0.62, 0.28), 0.18, metal=1.0)
    krem = malzeme("Krem", (0.96, 0.9, 0.85), 0.4, kat=0.4)
    cam = malzeme("Cam", (1.0, 0.72, 0.62), 0.04, cam=1.0, ior=1.3)
    koyu = malzeme("Koyu", (0.22, 0.04, 0.06), 0.4)

    # altıgen sütun denizi: ürünün çevresinde dışa yayılan dalga
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.29, depth=3, location=(0, 0, 0))
    s = bpy.context.active_object
    b = s.modifiers.new("Pah", "BEVEL")
    b.width, b.segments = 0.045, 3
    bpy.ops.object.modifier_apply(modifier="Pah")
    mesler = []
    for m in zemin:
        me = s.data.copy()
        me.materials.append(m)
        mesler.append(me)
    bpy.data.objects.remove(s)
    sutun, dx, dy = [], 0.29 * math.sqrt(3) + 0.02, 0.29 * 1.5 + 0.02
    rnd = random.Random(4)
    for j in range(-9, 26):
        for i in range(-12, 13):
            x, y = (i + 0.5 * (j % 2)) * dx, j * dy
            r = math.hypot(x, y)
            o = bpy.data.objects.new("S", rnd.choice(mesler))
            bpy.context.scene.collection.objects.link(o)
            sutun.append((o, x, y, r))

    kaide = torna([(0, -0.6), (1.25, -0.6), (1.25, 0.10), (1.21, 0.16), (1.15, 0.18), (0, 0.18)], krem)
    sise = bos("Sise")
    kutu((1.3, 0.72, 1.75), 0.2, cam, (0, 0, 0.9), sise, 8)
    kutu((1.302, 0.05, 1.08), 0.02, krem, (0, -0.352, 0.86), sise, 3).scale = (0.82, 1, 1)
    yazi(marka, 0.17, koyu, (0, -0.381, 1.1), sise, en=0.94)
    yazi("SERUM", 0.12, koyu, (0, -0.381, 0.84), sise, aralik=1.35)
    yazi("30 ML", 0.08, koyu, (0, -0.381, 0.5), sise, aralik=1.2)
    torna([(0.0, 1.74), (0.34, 1.74), (0.34, 1.98), (0.31, 2.0), (0, 2.0)], altin, sise)
    torna([(0, 2.0), (0.25, 2.0), (0.25, 2.42), (0.22, 2.47), (0, 2.47)], krem, sise)
    torna([(0, 2.47), (0.15, 2.47), (0.17, 2.6), (0.16, 2.8), (0.1, 2.9), (0, 2.92)], koyu, sise)

    damla = malzeme("Damla", (1.0, 0.55, 0.4), 0.03, cam=1.0, ior=1.35)
    toplar = [(kure(r, m), a, R, z) for r, m, a, R, z in [
        (0.20, altin, 0.0, 1.5, 1.5), (0.13, damla, 0.17, 1.35, 2.2), (0.24, damla, 0.36, 1.55, 0.9),
        (0.10, altin, 0.52, 1.3, 2.5), (0.17, krem, 0.68, 1.5, 1.9), (0.12, altin, 0.84, 1.45, 0.7)]]

    isik((-4, -4, 6), 520, 3, (1, 0.93, 0.88), (0, 0, 1))
    isik((4.5, -1, 3.5), 260, 2.5, (1, 0.75, 0.7), (0, 0, 1))
    isik((0, 4, 5), 420, 3, (1, 0.85, 0.75), (0, 0, 1.2))
    kamera((0, -9.2, 3.6), (0, 0, 1.3), 57)

    def kare(t, T=120):
        f = TAU * t / T
        for o, x, y, r in sutun:
            o.location = (x, y, -1.95 + 0.30 * math.sin(2.1 * r - 2 * f) * smooth(1.1, 2.2, r))
        sise.location = (0, 0, 0.42 + 0.10 * math.sin(f))
        sise.rotation_euler = (0, 0, math.radians(20) * math.sin(f + 0.6))
        for o, a, R, z in toplar:
            b = f + TAU * a
            o.location = (R * math.cos(b), R * math.sin(b), z + 0.4 + 0.12 * math.sin(f * 2 + 9 * a))
    ses = [{"kare": k, "tur": "zip", "nota": n} for k, n in [(0, 523.25), (30, 659.25), (60, 783.99), (90, 659.25)]]
    return kare, 120, ses


# ---------- 2. kutu içecek ----------
def etiket(marka, yol):
    W, H = 4096, 2048
    im = Image.new("RGB", (W, H), (250, 104, 22))
    d = ImageDraw.Draw(im)
    for x in range(W):  # dalgalı krem bant
        y = 1330 + 90 * math.sin(TAU * x / (W / 4))
        d.line([(x, y), (x, y + 210)], fill=(255, 238, 205))
        d.line([(x, y + 210), (x, H)], fill=(12, 122, 104))
    for cx in (W // 4, 3 * W // 4):  # iki yüz: 180° dönüş döngüyü kapatır
        boy = 330
        while d.textlength(marka, font=ImageFont.truetype(FONT, boy)) > 1150:
            boy -= 10
        d.text((cx, 760), marka, font=ImageFont.truetype(FONT, boy), fill=(255, 246, 226), anchor="mm")
        d.text((cx, 1040), "ORANGE SODA", font=ImageFont.truetype(FONT, 120), fill=(92, 24, 4), anchor="mm")
        d.ellipse([cx - 150, 260, cx + 150, 560], fill=(255, 238, 205))
        d.ellipse([cx - 125, 285, cx + 125, 535], fill=(255, 160, 30))
        for k in range(8):
            a = TAU * k / 8
            d.line([(cx, 410), (cx + 125 * math.cos(a), 410 + 125 * math.sin(a))], fill=(255, 238, 205), width=12)
        d.text((cx, 1800), "330 ML", font=ImageFont.truetype(FONT, 90), fill=(255, 238, 205), anchor="mm")
    im.save(yol)


def icecek(carpan, ornek, marka):
    sahne(carpan, ornek, (0.10, 0.62, 0.60), 0.75, 7)
    fon((0.30, 0.90, 0.80), (0.01, 0.30, 0.33))
    yol = os.path.abspath("cikti/etiket.png")
    os.makedirs("cikti", exist_ok=True)
    etiket(marka, yol)
    boya = malzeme("Boya", (1, 1, 1), 0.28, metal=0.25, kat=0.6)
    nt = boya.node_tree
    dk = nt.nodes.new("ShaderNodeTexImage")
    dk.image = bpy.data.images.load(yol)
    nt.links.new(dk.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    alu = malzeme("Alu", (0.86, 0.87, 0.9), 0.22, metal=1.0)
    su = malzeme("Su", (0.95, 1, 1), 0.02, cam=1.0, ior=1.33)
    ter = malzeme("Ter", (1, 1, 1), 0.05, kat=1.0)
    ter.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.22
    buz = malzeme("Buz", (0.85, 0.97, 1.0), 0.08, cam=1.0, ior=1.2)
    kabuk = malzeme("Kabuk", (0.98, 0.33, 0.02), 0.45, kat=0.3)
    beyaz = malzeme("Beyaz", (1.0, 0.86, 0.62), 0.5)
    et = malzeme("Et", (1.0, 0.36, 0.03), 0.25, kat=0.8, emis=0.12)

    grup = bos("Kutu")
    torna([(0.66, -1.12), (0.72, -1.0), (0.72, 1.0), (0.66, 1.12)], boya, grup, uv=True)
    torna([(0, -1.2), (0.52, -1.22), (0.6, -1.2), (0.66, -1.12)], alu, grup)
    torna([(0.66, 1.12), (0.58, 1.22), (0.6, 1.25), (0.57, 1.26), (0.55, 1.2), (0, 1.19)], alu, grup)
    kutu((0.2, 0.36, 0.03), 0.014, alu, (0, -0.08, 1.23), grup, 3)
    # terleme damlaları: iki yüzde aynı dizilim (180° simetri)
    rnd = random.Random(11)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=16, ring_count=8)
    d0 = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    d0.data.materials.append(ter)
    dm = d0.data
    bpy.data.objects.remove(d0)
    for _ in range(170):
        a, z, r = rnd.uniform(0, math.pi), rnd.uniform(-0.98, 0.98), rnd.choice([0.012, 0.016, 0.02, 0.03])
        for y in (0, math.pi):
            o = bpy.data.objects.new("D", dm)
            bpy.context.scene.collection.objects.link(o)
            o.parent = grup
            o.location = (0.722 * math.sin(a + y), -0.722 * math.cos(a + y), z)
            o.scale = (r, r, r * 1.25)

    def dilim():
        g = bos("Dilim")
        torna([(0, -0.055), (0.47, -0.055), (0.50, -0.03), (0.50, 0.03), (0.47, 0.055), (0, 0.055)], kabuk, g, 64)
        torna([(0, -0.062), (0.455, -0.062), (0.455, 0.062), (0, 0.062)], beyaz, g, 64)
        for k in range(8):
            a0, a1, n = TAU * k / 8 + 0.07, TAU * (k + 1) / 8 - 0.07, 8
            om = (a0 + a1) / 2
            ic = (0.07 * math.cos(om), 0.07 * math.sin(om))
            hal = [ic] + [(0.42 * math.cos(a0 + (a1 - a0) * q / n), 0.42 * math.sin(a0 + (a1 - a0) * q / n)) for q in range(n + 1)]
            N = len(hal)
            v = [(x, y, z) for z in (-0.07, 0.07) for x, y in hal]
            f = [tuple(range(N - 1, -1, -1)), tuple(range(N, 2 * N))] + [
                (q, (q + 1) % N, N + (q + 1) % N, N + q) for q in range(N)]
            me = bpy.data.meshes.new("Et")
            me.from_pydata(v, [], f)
            me.materials.append(et)
            o = bpy.data.objects.new("Et", me)
            bpy.context.scene.collection.objects.link(o)
            o.parent = g
        return g

    # üç dilim + üç buz: bir döngüde 120° ilerler, her parça sıradakinin yerini alır
    ucan = []
    for k in range(3):
        ucan.append((dilim(), k / 3, 1.42, 0, 1))
        ucan.append((kutu((0.44, 0.44, 0.44), 0.07, buz), k / 3 + 1 / 6, 1.42, 0, -1))
    kucuk = [(kure(r, su), a, x, y) for r, a, x, y in [
        (0.07, 0.0, -1.0, -0.6), (0.045, 0.3, 0.95, -0.7), (0.09, 0.55, 1.2, 0.8), (0.05, 0.8, -1.2, 0.5), (0.06, 0.45, -0.5, 1.2)]]

    isik((-4, -4, 5), 600, 2.5, (1, 0.97, 0.92))
    isik((4, -3, 1), 260, 2.5, (1, 0.9, 0.8))
    isik((0, 4.5, 3), 500, 3, (0.8, 1, 0.95))
    kamera((0, -9.5, 1.5), (0, 0, 0), 56)
    egim = math.radians(9)

    def kare(t, T=120):
        f = TAU * t / T
        # eğik eksen etrafında 180° dönüş, ortada yavaşlayarak etiketi okutur
        aci = f / 2 - 0.42 * math.sin(f)
        grup.matrix_world = Matrix.Translation((0, 0, 0.08 * math.sin(f))) @ Matrix.Rotation(egim, 4, "Y") @ Matrix.Rotation(aci - math.pi / 2, 4, "Z")
        for o, a, R, z, yon in ucan:
            b = f / 3 + TAU * a
            o.location = (R * math.cos(b), R * math.sin(b), z + 1.05 * math.sin(b))  # önde alçak: yazıyı kapatmaz
            o.rotation_euler = (math.radians(75) + 0.35 * math.sin(3 * b), yon * 0.4 * math.cos(3 * b),
                                0.7 * math.cos(3 * b))
        for o, a, x, y in kucuk:
            s = (t / T + a) % 1.0   # aşağıdan yukarı, kadraj dışında başa sarar
            o.location = (x + 0.05 * math.sin(TAU * s), y, -3.6 + 7.2 * s)
    ses = [{"kare": k, "tur": "zip", "nota": n} for k, n in [(0, 587.33), (30, 739.99), (60, 880.0), (90, 739.99)]]
    return kare, 120, ses


# ---------- 3. logo ----------
def logo(carpan, ornek, marka):
    sahne(carpan, ornek, (0.42, 0.36, 0.75), 0.55, 4)
    P = ["XXXXX.", "XXXXXX", "XX..XX", "XX..XX", "XXXXXX", "XXXXX.", "XX....", "XX...."]
    pal = [malzeme(f"P{i}", c, 0.4, kat=0.4) for i, c in enumerate(
        [(0.36, 0.78, 0.74), (1.0, 0.55, 0.48), (1.0, 0.9, 0.72), (0.7, 0.62, 0.95)])]
    U, rnd, kup = 0.42, random.Random(21), []
    onceki = {}
    for s, satir in enumerate(P):
        for k, c in enumerate(satir):
            if c == ".":
                continue
            sec = [q for q in range(4) if q not in (onceki.get((s - 1, k)), onceki.get((s, k - 1)))]
            q = rnd.choice(sec)
            onceki[(s, k)] = q
            o = kutu((0.39, 0.39, 0.39), 0.06, pal[q], seg=4)
            ev = Vector(((k - 2.5) * U, 0, (3.5 - s) * U + 0.75))
            uz = Vector((rnd.uniform(-2.1, 2.1), rnd.uniform(-2.5, 2.8), rnd.uniform(-3.4, 4.0)))
            don = Vector([rnd.choice((-1, 1)) * rnd.uniform(2, 5) for _ in range(3)])
            # alt satırlar önce yerine oturur
            kup.append((o, ev, uz, don, 6 + (7 - s) * 4 + k * 1.5))
    top = kure(0.37, malzeme("Top", (0.95, 0.05, 0.2), 0.1, kat=1.0))
    delik = Vector((0.0, 0, 1.0 * U + 0.75))
    koyu = malzeme("Yazi", (1.0, 0.94, 0.86), 0.35, kat=0.4)
    harf, ad = [], marka
    toplam = yazi(ad, 0.52, koyu, (0, 0, 0))
    gen = toplam.dimensions.x
    boy = 0.52 * min(1.0, 3.1 / gen)
    bpy.data.objects.remove(toplam)
    # harfleri tek tek yerleştir (gerçek font genişliğiyle)
    f = ImageFont.truetype(FONT, 1000)
    tum = f.getlength(ad)
    olcek = min(3.1, gen) / tum
    for i, c in enumerate(ad):
        if c == " ":
            continue
        x = (f.getlength(ad[:i]) + f.getlength(c) / 2) * olcek - tum * olcek / 2
        harf.append((yazi(c, boy, koyu, (x, 0, -1.65), kalinlik=0.06), x, i))
    arka = malzeme("Duvar", (0.40, 0.33, 0.72), 0.7)
    kutu((30, 0.2, 30), 0.01, arka, (0, 5, 0), seg=1)
    isik((-4, -5, 6), 700, 2.5, (1, 0.95, 0.9))
    isik((4.5, -3, 0), 220, 3, (1, 0.7, 0.75))
    yonelt = kamera((0, -10, 0.6), (0, 0, 0.2), 50)
    T = 240

    def kare(t, T=T):
        for o, ev, uz, don, bas in kup:
            s = smooth(bas, bas + 38, t)
            yuz = 0.12 * math.sin(math.pi * t / 60) * (1 - s)
            o.location = uz.lerp(ev, s) + Vector((0, 0, yuz))
            o.rotation_euler = don * (1 - s)
            # top oturunca harften dışa tek bir dalga
            d = (ev - delik).length
            g = math.exp(-((t - 94 - 9 * d) / 5) ** 2)
            o.location.y -= 0.22 * g
        s = min(1.0, max(0.0, (t - 62) / 28))
        top.location = delik + Vector((0, -2.2 * (1 - s), 3.6 * (1 - s * s)))
        for o, x, i in harf:
            s = smooth(64 + i * 2, 86 + i * 2, t)
            o.location = (x, 0, -1.65 - 2.6 * (1 - s))
            o.rotation_euler = (math.pi / 2 - 1.2 * (1 - s), 0, 0)
        a = 0.25 * (1 + math.cos(math.pi * t / 120))  # tutuşta tam karşıdan
        yonelt((10 * math.sin(a), -10 * math.cos(a), 0.6 + 0.5 * a), (0, 0, 0.2))
    ses = [{"kare": k, "tur": "zip", "nota": n} for k, n in [(30, 523.25), (50, 587.33), (70, 659.25)]]
    ses += [{"kare": 90, "tur": "final"}, {"kare": 150, "tur": "firlat"}]
    return kare, T, ses


SAHNELER = {"serum": serum, "icecek": icecek, "logo": logo}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("sahne", choices=SAHNELER)
    p.add_argument("--cikti")
    p.add_argument("--marka", help="etikette/logoda görünen ad")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--carpan", type=float, default=2 / 3)
    p.add_argument("--ornek", type=int, default=16)
    p.add_argument("--kareler", help="ör. 1,60,90")
    a = p.parse_args()
    marka = a.marka or ("PIXEL DROP" if a.sahne == "logo" else "YOUR BRAND")
    cikti = os.path.abspath(a.cikti or f"cikti/{a.sahne}")
    os.makedirs(cikti, exist_ok=True)
    kare, T, ses = SAHNELER[a.sahne](0.3 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek, marka)
    with open(os.path.join(cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": T, "olaylar": ses}, f)
    yol = lambda k: os.path.join(cikti, f"kare_{k:04d}.png")
    ayna = a.sahne == "logo"
    secim = [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, (T // 2 + 1 if ayna else T) + 1)
    for k in secim:
        if os.path.exists(yol(k)):
            continue  # kaldığı yerden devam
        kare(k - 1)
        bpy.context.scene.render.filepath = yol(k)
        bpy.ops.render.render(write_still=True)
        print(f"[{k}]", flush=True)
    if ayna and not a.kareler:
        for k in range(T // 2 + 2, T + 1):
            shutil.copyfile(yol(T + 2 - k), yol(k))


if __name__ == "__main__":
    main()
