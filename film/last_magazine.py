"""
Last Magazine, açılış sahnesi: 10 sn, 24 kare/sn, 240 kare, 2.39:1.

    /opt/studyo/ortam/bin/python film/last_magazine.py --cikti cikti/lm [--kareler 30,120] [--en 960 --ornek 16]
Var olan kareler atlanır; yarıda kesilirse aynı komut kaldığı yerden sürer.
"""
import argparse
import math
import os
import random
import sys
import time

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunum_son_sarjor as g  # noqa: E402

SON, B_BAS, C_BAS = 240, 77, 157          # plan başlangıçları: A=1, B=77, C=157
GOZ, LAMBA, DARBE = 22, 84, (170, 206)    # göz yanar, lamba açılır, kapıya darbeler
KAPI_Y = -9.0
R = random.Random(11)


def yumusak(k, a, b):
    t = min(1, max(0, (k - a) / (b - a)))
    return t * t * (3 - 2 * t)


def sonum(k, a, tau):
    return math.exp(-(k - a) / tau) if k >= a else 0.0


def kanat(s, mat):
    """Kapı kanadı: tek parça ağ; 'goc' anahtarı darbede hem içeri büker hem ortadaki aralığı açar."""
    en, boy, nx, nz = 3.3, 6.4, 88, 170
    bm = bmesh.new()
    iz = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, z = i / nx * en, j / nz * boy
            pu, pz = (u - 0.1) % 1.05, (z - 0.12) % 1.26
            y = 0.0
            if 0.12 < pu < 0.93 and 0.14 < pz < 1.12:
                y = -0.09
                if 0.3 < pu < 0.76 and 0.36 < pz < 0.9:
                    y = -0.03
            if u < 0.09:
                y = 0.07
            iz.append(bm.verts.new((s * (0.012 + u), y, z)))
    for j in range(nz):
        for i in range(nx):
            q = [iz[j * (nx + 1) + i], iz[j * (nx + 1) + i + 1], iz[(j + 1) * (nx + 1) + i + 1], iz[(j + 1) * (nx + 1) + i]]
            bm.faces.new(q if s < 0 else q[::-1])
    me = bpy.data.meshes.new("kanat")
    bm.to_mesh(me)
    o = bpy.data.objects.new("kanat", me)
    o.location = (0, KAPI_Y, 0)
    bpy.context.collection.objects.link(o)
    me.materials.append(mat)
    o.shape_key_add(name="Basis")
    for ad, cx, cz, gen, der in (("goc1", 0.7, 2.5, 0.8, 0.42), ("goc2", 0.25, 3.3, 1.15, 0.75)):
        k = o.shape_key_add(name=ad)
        for v in k.data:
            x = abs(v.co.x)
            e = math.exp(-(((x - cx) / gen) ** 2 + ((v.co.z - cz) / (gen * 1.15)) ** 2))
            kir = 0.05 * math.sin(9 * x + 5 * v.co.z) + 0.04 * math.sin(13 * v.co.z - 4 * x)
            v.co.y += e * (der + kir)
            v.co.x += s * 0.17 * e * math.exp(-x / 0.5)
    return o


def kapi():
    D = g.metal("kapid", (0.10, 0.105, 0.10), 0.5, 0.45)
    C = g.metal("kapice", (0.045, 0.046, 0.05), 0.5, 0.45, 0.6)
    T = g.metal("kapit", (0.45, 0.2, 0.02), 0.6)
    kn = [kanat(-1, D), kanat(1, D)]
    for s in (-1, 1):
        g.kutu(Matrix.Translation((s * 3.75, KAPI_Y + 0.25, 3.6)), (0.95, 1.1, 7.6), C, 0.06)
        g.kutu(Matrix.Translation((s * 3.3, KAPI_Y + 0.5, 3.3)), (0.12, 0.7, 6.7), T, 0.02)
        g.kutu(Matrix.Translation((s * 6.4, KAPI_Y, 4)), (4.6, 0.6, 9), C, 0.05)
        for z in (1.0, 3.2, 5.4):
            g.silindir((s * 3.05, KAPI_Y + 0.3, z), (s * 3.75, KAPI_Y + 0.85, z), 0.16, C)
        # Duvarda kablolar ve soğuk nöbet lambası
        for q in (4.6, 4.85, 5.2):
            g.silindir((s * q, KAPI_Y + 0.4, 0), (s * q, KAPI_Y + 0.4, 8), 0.06, C)
    g.kutu(Matrix.Translation((0, KAPI_Y + 0.25, 7.0)), (8.4, 1.1, 1.2), C, 0.06)
    # Kilit kolları: darbede yerinden fırlayan iki sürgü
    surgu = [g.kutu(Matrix.Translation((0, KAPI_Y + 0.2, z)), (1.5, 0.16, 0.24), T, 0.03) for z in (1.75, 4.45)]
    # Dışarıdaki ateş
    ates = g.duz("ates", (1.0, 0.24, 0.05), isik=1)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, KAPI_Y - 0.9, 3.2), rotation=(math.pi / 2, 0, 0), scale=(1, 1, 1))
    bpy.context.object.scale = (6.6, 7, 1)
    bpy.context.object.data.materials.append(ates)
    li = g.isik("SPOT", (0, KAPI_Y - 0.7, 3.0), (0, 2, 1.6), 0, (1.0, 0.36, 0.10), 0.10, 120)
    return kn, surgu, ates, li


class Sahne:
    def __init__(self, en, ornek):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = self.s = bpy.context.scene
        nes, self.goz, self.gozl = g.robot()
        g.mekan(cizim=False)
        self.kanat, self.surgu, self.ates, self.atesl = kapi()
        self.bas = bpy.data.objects.new("bas", None)
        self.bas.location = (0, -0.18, 2.5)
        s.collection.objects.link(self.bas)
        bpy.context.view_layer.update()
        for o in nes:
            m = o.matrix_world.copy()
            o.parent = self.bas
            o.matrix_parent_inverse = Matrix.Translation((0, 0.18, -2.5))
            o.matrix_world = m
        w = bpy.data.worlds.new("w")
        s.world = w
        w.use_nodes = True
        self.dunya = w.node_tree.nodes["Background"]
        self.dunya.inputs[0].default_value = (0.02, 0.045, 0.06, 1)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -2.6, 4))
        bpy.context.object.scale = (17, 13.6, 9)
        m = bpy.data.materials.new("sis")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        self.sis = g.node(nt, "ShaderNodeVolumeScatter", Density=0.02, Anisotropy=0.45)
        nt.links.new(self.sis.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
        bpy.context.object.data.materials.append(m)
        self.huzme = g.isik("SPOT", (-2.6, 1.8, 8.0), (0.1, -0.2, 1.4), 0, (0.62, 0.86, 1.0), 0.12, 34)
        self.kenar = g.isik("AREA", (3.6, 2.4, 4.2), (0, 0, 2.0), 0, (0.45, 0.75, 1.0), 1.2)
        self.dolgu = g.isik("AREA", (-4.0, -4.5, 2.4), (0, 0, 1.6), 0, (1.0, 0.62, 0.36), 2.5)
        self.kapil = g.isik("SPOT", (0, -5.2, 7.6), (0, KAPI_Y, 2.8), 0, (0.55, 0.8, 1.0), 0.15, 85)
        # Havada asılı toz
        toz = g.duz("toz", (0.6, 0.57, 0.5), 0.9)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(0, 0, -6))
        ana = bpy.context.object
        ana.data.materials.append(toz)
        self.toz = []
        for i in range(420):
            o = bpy.data.objects.new("toz", ana.data)
            p = Vector((R.uniform(-2.6, 2.6), R.uniform(-4.5, 1.8), R.uniform(0.4, 3.9)))
            b = R.uniform(0.0016, 0.0042)
            o.scale = (b, b, b)
            s.collection.objects.link(o)
            self.toz.append((o, p, [R.uniform(0, 6.3) for _ in range(3)], Vector((R.uniform(-.05, .05), R.uniform(-.05, .05), R.uniform(-.05, .01)))))
        # Tavandan ve kapıdan dökülen parçalar: (nesne, darbe, çıkış yeri, hız, dönüş)
        tas = g.metal("tas", (0.10, 0.095, 0.085), 0.2, 0.7)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -6))
        kup = bpy.context.object
        kup.data.materials.append(tas)
        self.parca = []
        for d, adet in zip(DARBE, (150, 260)):
            for i in range(adet):
                o = bpy.data.objects.new("tas", kup.data)
                tavan = i % 3 == 0
                p = Vector((R.uniform(-3.4, 3.4), R.uniform(-8.6, -1.5), R.uniform(6.5, 9))) if tavan else Vector((R.gauss(0, 0.8), KAPI_Y + 0.35, abs(R.gauss(3, 1.3))))
                v = Vector((0, 0, -0.5)) if tavan else Vector((R.gauss(0, 1.9), abs(R.gauss(3.4, 1.8)), R.gauss(1.4, 1.5)))
                b = R.uniform(0.012, 0.05) * (1.5 if R.random() < 0.08 else 1)
                o.scale = (b, b * R.uniform(.5, 1), b * R.uniform(.4, 1))
                s.collection.objects.link(o)
                self.parca.append((o, d, p, v, [R.uniform(-9, 9) for _ in range(3)]))
        g.kovanlar()
        self.kovan = []
        for o in bpy.data.objects:   # kameraya yakın kovanlar darbede zıplar
            if o.name.startswith("kv") and o.location.y > -5 and R.random() < 0.3:
                self.kovan.append((o, o.location.copy(), o.rotation_euler.copy(), R.uniform(0.4, 1.3), R.uniform(-9, 9)))
        self.kam = bpy.data.objects.new("kam", bpy.data.cameras.new("kam"))
        s.collection.objects.link(self.kam)
        s.camera = self.kam
        s.render.engine = "CYCLES"
        c = s.cycles
        c.samples, c.use_denoising, c.denoiser = ornek, True, "OPENIMAGEDENOISE"
        c.max_bounces, c.volume_bounces, c.use_adaptive_sampling = 4, 0, False
        c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 2, 2, 0
        c.sample_clamp_indirect = 4
        s.render.use_persistent_data = True
        s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
        s.view_settings.exposure = 0.35
        s.render.resolution_x, s.render.resolution_y = en, int(en / 2.39) // 2 * 2

    def kamera(self, yer, bakis, mercek, odak, f):
        c = self.kam
        c.location = yer
        c.rotation_euler = (Vector(bakis) - Vector(yer)).to_track_quat("-Z", "Y").to_euler()
        c.data.lens = mercek
        c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, odak, f

    def poz(self, k):
        t = k / 24
        plan = "A" if k < B_BAS else "B" if k < C_BAS else "C"
        d1, d2 = sonum(k, DARBE[0], 5), sonum(k, DARBE[1], 7)
        # Göz: iki kısa titreme, sonra yanıp yerleşir
        e = 0.0 if k < GOZ else {0: 1.0, 1: .7, 2: 0, 3: 0, 4: 0, 5: .8, 6: .15, 7: 0, 8: 0}.get(k - GOZ, None)
        if e is None:
            e = 0.35 + 0.65 * yumusak(k, GOZ + 9, GOZ + 24) + 0.5 * sonum(k, GOZ + 9, 3)
        self.goz.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.02 + 26 * e
        self.gozl.energy = 7 * e
        # Lamba: üç vuruşta açılır, darbelerde titrer
        h = {0: 1.0, 1: .25, 2: 0, 3: 0, 4: .8, 5: .3}.get(k - LAMBA, 0.0 if k < LAMBA else 1.0)
        for d in DARBE:
            if 0 <= k - d < 9:
                h *= [0.2, 0.0, 0.6, 0.1, 0.9, 0.4, 1, 0.6, 1][k - d]
        self.huzme.energy = 3800 * h + (55 if plan == "A" else 60)
        self.kenar.energy = {"A": 60, "B": 14 + 160 * h, "C": 8 + 26 * h}[plan]
        self.dolgu.energy = {"A": 1.5, "B": 6 + 160 * h, "C": 25 * h}[plan]
        self.kapil.energy = 0 if plan != "C" else 150 + 1100 * h
        self.dunya.inputs[1].default_value = 0.06 if plan == "A" else 0.12 + 0.22 * h
        self.sis.inputs["Density"].default_value = {"A": 0.016, "B": 0.02, "C": 0.02 + 0.005 * (k > DARBE[0]) + 0.008 * yumusak(k, DARBE[1], DARBE[1] + 14)}[plan]
        # Baş: kalkar; geniş planda kapıya doğrulur; darbede irkilir
        egim = 0.30 * (1 - yumusak(k, 44, 70)) - 0.10 * yumusak(k, 122, 146) - 0.05 * d1 - 0.09 * d2
        don = 0.10 * yumusak(k, 48, 74) - 0.24 * yumusak(k, 120, 142) + 0.012 * math.sin(40 * t) * yumusak(k, 44, 50) * (1 - yumusak(k, 62, 72))
        self.bas.rotation_euler = (egim, 0.02 * d2, don)
        # Kapı
        s1 = (1 - math.exp(-(k - DARBE[0] + 1) / 1.0)) if k >= DARBE[0] else 0
        s2 = (1 - math.exp(-(k - DARBE[1] + 1) / 1.1)) if k >= DARBE[1] else 0
        for o in self.kanat:
            a = o.data.shape_keys.key_blocks
            a["goc1"].value = min(1, s1 * (1 + 0.25 * d1 * math.cos((k - DARBE[0]) * 2)))
            a["goc2"].value = min(1, s2 * (0.9 + 0.1 * math.cos((k - DARBE[1]) * 1.8) * d2))
        for i, o in enumerate(self.surgu):   # alttaki eğilir, üstteki ikinci darbede fırlar
            z0 = (1.75, 4.45)[i]
            if i and k >= DARBE[1]:
                u = (k - DARBE[1]) / 24
                o.location = (0.9 * u, KAPI_Y + 0.9 + 4.2 * u, max(0.15, z0 + 1.6 * u - 4.9 * u * u))
                o.rotation_euler = (7 * u, 4 * u, 0.5 + 3 * u)
            else:
                o.location = (0, KAPI_Y + 0.2 + 0.4 * s1 + 0.35 * s2, z0)
                o.rotation_euler = (0.12 * s1, 0.10 * s1 + 0.3 * s2, 0.05 * s1)
        yan = 0.35 * s1 + 0.65 * s2 + 1.3 * d1 + 2.4 * d2
        yan *= 1 + 0.12 * math.sin(k * 1.7) + 0.08 * math.sin(k * 0.9)
        self.ates.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0 if k < DARBE[0] else 9 * yan
        self.atesl.energy = 0 if k < DARBE[0] else 2600 * yan
        # Parçacıklar
        for o, p, f, v in self.toz:
            o.location = p + v * t * 1.6 + Vector((0.05 * math.sin(0.7 * t + f[0]), 0.05 * math.sin(0.6 * t + f[1]), 0.04 * math.sin(0.5 * t + f[2])))
        for o, d, p, v, w in self.parca:
            u = (k - d) / 24
            o.hide_render = u < 0 or plan != "C"
            if o.hide_render:
                continue
            q = p + v * u + Vector((0, 0, -4.9 * u * u))
            if q.z < 0.03:   # yere düşünce kal
                u0 = (v.z + math.sqrt(v.z ** 2 + 19.6 * p.z)) / 9.8
                q, u = p + v * min(u, u0) * 1.0, u0
                q.z = 0.02
            o.location, o.rotation_euler = q, (w[0] * u, w[1] * u, w[2] * u)
        for o, p, r, v, w in self.kovan:
            y, a = 0.0, 0.0
            for d, gk in zip(DARBE, (0.8, 1.35)):
                u, vz = (k - d) / 24, v * gk
                if 0 < u < 2 * vz / 9.8:
                    y, a = vz * u - 4.9 * u * u, w * u
            o.location, o.rotation_euler = p + Vector((0, 0, y)), (r.x + a, r.y, r.z + a * 0.5)
        # Kamera
        sars = lambda q, f: (0.035 * d1 + 0.075 * d2) * math.sin(k * f + q)  # noqa: E731
        if plan == "A":
            u = yumusak(k, -20, B_BAS + 25)
            self.kamera((-1.05 + 0.14 * u, -2.75 + 0.42 * u, 2.42 + 0.05 * u), (0.12 + 0.02 * u, -0.45, 2.60), 62, 2.45 - 0.42 * u, 2.0)
        elif plan == "B":
            u = (k - B_BAS) / (C_BAS - B_BAS)
            self.kamera((-1.9 + 0.55 * u, -7.0 + 0.8 * u, 0.8 + 0.22 * u), (0.75 - 0.2 * u, 0, 1.70 + 0.02 * u), 36, 6.7 - 0.7 * u, 1.8)
        else:
            u = (k - C_BAS) / (SON - C_BAS)
            self.kamera((2.35 - 0.12 * u + sars(0, 2.3), 3.0 - 0.4 * u, 1.75 + sars(1, 2.9)), (-1.15 + sars(2, 2.6), KAPI_Y, 2.7 + sars(4, 3.1)), 27, 10.0, 3.5)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", required=True)
    p.add_argument("--kareler")
    p.add_argument("--en", type=int, default=960)
    p.add_argument("--ornek", type=int, default=16)
    a = p.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    t0 = time.time()
    sh = Sahne(a.en, a.ornek)
    print("KURULDU", round(time.time() - t0, 1), flush=True)
    for k in [int(x) for x in a.kareler.split(",")] if a.kareler else sorted(range(1, SON + 1), key=lambda k: (-min(k & -k, 8), k)):   # önce seyrek kareler
        yol = os.path.abspath(f"{a.cikti}/k{k:04d}.png")
        if os.path.exists(yol) and not a.kareler:
            continue
        t0 = time.time()
        sh.poz(k)
        sh.s.render.filepath = yol + ".tmp.png"
        bpy.ops.render.render(write_still=True)
        os.replace(yol + ".tmp.png", yol)   # yarım kare asla tamam sayılmasın
        print("KARE", k, round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
