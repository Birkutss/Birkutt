"""
3D Shorts: "Bir damla havuzu doldurur mu?" (F5a: küçükten deve zincirleme) - damla yüksüğü devirir, her kap 1,6 kat büyüğüne dökülür.

14 kap: 2 cm'lik yüksükten 9 m'lik tanka; sonuncusu dev ördekli havuza boşalır. Kamera boyla birlikte uzaklaşır. Doruktan sonra
ekrandan bir su perdesi geçer, arkasından ilk kare çıkar (döngü). Su damla_fizik.py benzetiminden gelir (kesintisiz tek zincir).

Kullanım:
    python3 blender3d/damla_havuz.py --cikti cikti/damla --onizleme --kareler 1,40,100
    PIXELDROP_CPU=1 python3 blender3d/damla_havuz.py --cikti cikti/damla --carpan 0.75 --ornek 16
    python3 blender3d/montaj.py cikti/damla --video videolar/3d-38-damla-havuz.mp4 --yazi-y 0.06 --yazi "CAN ONE DROP\\nFILL A POOL?"
"""
import argparse
import hashlib
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import damla_fizik as F  # noqa: E402
import gpu_ayar  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from ziplama_yuzde import kutu  # noqa: E402

FPS = 30
R = F.ORAN
N = 14                                  # kap sayısı
H = 0.02 * R ** np.arange(-3, N + 4)    # boylar (m); H[n + 3] = n. kap
XC, ZC = F.AX / (R - 1), F.AZ / (R - 1)
K0 = 8                                  # damlanın yüksüğe değdiği kare
TUR = [round(a) for a in np.linspace(23, 34, N - 1)]
SON_TUR = (40, 1.2)                     # son dökülüş: kare, benzetim süresi
BAS = [K0 + sum(TUR[:i]) for i in range(N)]
DORUK = BAS[-1] + 24                    # son su havuza çarpar
KARE = DORUK + 18
KES = KARE - 7                          # bu kareden sonra perdenin arkasında ilk sahne vardır
SURE = KARE / FPS


def boy(n):
    return 0.02 * R ** n


def _sim():
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cikti", "damla_sim")
    os.makedirs(d, exist_ok=True)
    iz = hashlib.md5(open(F.__file__, "rb").read() + repr((TUR, SON_TUR)).encode()).hexdigest()[:10]
    f = os.path.join(d, iz + ".npz")
    if not os.path.exists(f):
        z = F.zincir(TUR, SON_TUR)
        np.savez_compressed(f, **{f"{a}_{b}": k.astype(np.float16) for a, t in enumerate(z) for b, k in enumerate(t)})
    return np.load(f)


def tur_an(k):
    """(etkin kap, tur içi kare, tur içi benzetim süresi)"""
    if k < K0:
        return 0, 0, 0.0
    n = max(i for i in range(N) if BAS[i] <= k)
    hiz = SON_TUR[1] / SON_TUR[0] if n == N - 1 else 1 / TUR[n]
    return n, k - BAS[n], (k - BAS[n]) * hiz


def kap_aci(n, k):
    """n. kabın k karesindeki açısı."""
    e, _, t = tur_an(k)
    if n > e or k < K0:
        return 0.0
    return F.aci(t + (e - n)) if e - n < 3 else 0.0


# görüntü ölçeği (log): etkin kabı izler
_k = np.arange(KARE + 1)
_l = np.interp(_k, [0] + BAS + [DORUK, KARE], [0] + list(range(N)) + [N - 1 + 0.52] * 2)
LOGS = gaussian_filter1d(_l, 7, mode="nearest")
LOGS = (LOGS - LOGS[0]) * math.log(R) + math.log(boy(0))


def olcek(k):
    return math.exp(LOGS[k])


def hacim_yazi(n):
    v = F.ic_hacim() * boy(n) ** 3 * 1000                      # litre
    if v < 0.1:
        return f"{v * 1000:.0f} ml"
    if v < 1:
        return f"{round(v * 100) * 10} ml"
    b = 10 ** (len(str(int(v))) - 2)
    return f"{round(v / b) * b:,.0f} L" if v >= 10 else f"{v:.0f} L"


def olaylar():
    gam = [0, 2, 4, 7, 9]
    o = [{"kare": K0, "tur": "damla", "nota": 1174.7, "guc": 1.3}]
    for n in range(N):
        b = N - 1 - n
        f = 87.31 * 2 ** ((gam[b % 5] + 12 * (b // 5)) / 12)
        ks = TUR[n] if n < N - 1 else 34
        o.append({"kare": BAS[n] + 1, "tur": "ahsap", "nota": max(110.0, f)})
        d = BAS[n] + round(0.62 * ks) if n < N - 1 else DORUK - 1
        o += [{"kare": d, "tur": "nota", "nota": f, "uzunluk": 0.3},
              {"kare": d - 1, "tur": "su", "nota": max(160.0, 1500 * R ** (-n * 0.42)), "guc": 0.55 + 0.05 * n, "uzunluk": 0.45 + 0.06 * n}]
        if n < 8:
            o.append({"kare": d + 5, "tur": "damla", "nota": f * 2, "guc": 0.7})
        if n >= 9:
            o.append({"kare": d, "tur": "bonk"})
    o += [{"kare": DORUK, "tur": "final"}, {"kare": DORUK + 5, "tur": "firlat"}]
    return sorted(o, key=lambda a: a["kare"])


def denetle():
    v = [F.ic_hacim() * boy(n) ** 3 for n in range(N)]
    print("[denetim]", [hacim_yazi(n) for n in range(N)], f"boy {boy(0) * 100:.0f} cm -> {boy(N - 1):.1f} m")
    assert all(F.DOLU + a / b * 0.97 > 0.94 for a, b in zip(v, v[1:])), "gelen su bir sonrakini doldurmuyor"
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    print(f"[denetim] {KARE} kare {SURE:.2f} sn, doruk {DORUK / FPS:.2f}, en uzun sessizlik {ara} kare, turlar {TUR}")
    assert ara <= FPS and 0.3 <= (KARE - DORUK) / FPS <= 0.65 and 13 <= SURE <= 20



def birlestir(ad, parca):
    """Parçaları tek ağa çevirir (malzemeler korunur), özgünleri siler."""
    import bmesh
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm, mats = bmesh.new(), []
    for o in parca:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        ix = []
        for m in o.data.materials:
            if m not in mats:
                mats.append(m)
            ix.append(mats.index(m))
        n0 = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:
            f.material_index = ix[f.material_index]
    me = bpy.data.meshes.new(ad)
    bm.to_mesh(me)
    for m in mats:
        me.materials.append(m)
    for o in parca:
        bpy.data.objects.remove(o)
    return me


def top(r, yer, mat, olcek=(1, 1, 1), seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=yer)
    bpy.ops.object.shade_smooth()
    o = bpy.context.active_object
    o.scale = olcek
    o.data.materials.append(mat)
    return o


def silindir(r, d, yer, don, mat, v=48, r2=None):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r2 is None else r2, depth=d, location=yer, rotation=don, vertices=v)
    o = bpy.context.active_object
    b = o.modifiers.new("Pah", "BEVEL")
    b.width, b.segments = min(r, d) * 0.12, 2
    bpy.ops.object.shade_smooth_by_angle(angle=0.7)
    o.data.materials.append(mat)
    return o


def torna(prof, mats, sec, S=96):
    v = [(r * math.cos(2 * math.pi * q / S), r * math.sin(2 * math.pi * q / S), z) for r, z in prof for q in range(S)]
    f = [(h * S + q, h * S + (q + 1) % S, (h + 1) * S + (q + 1) % S, (h + 1) * S + q) for h in range(len(prof) - 1) for q in range(S)]
    me = bpy.data.meshes.new("Torna")
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    for i, p in enumerate(me.polygons):
        p.use_smooth, p.material_index = True, sec(i // S)
    o = bpy.data.objects.new("Torna", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def duz(boyut, yer, mat):
    """Pahsız, düz gölgeli kutu (büyük yüzeylerde ton farkı olmasın)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=yer)
    o = bpy.context.active_object
    o.scale = boyut
    o.data.materials.append(mat)
    return o


DIK = (math.pi / 2, 0, 0)
KENAR = 0.44                             # basamağın sağ kenarı (kap birimi)
ON_Y = -1.0                              # basamağın ön yüzü
KAM_YER = (3.2, -5.6, 0.75)
KAM_HEDEF = (2.26, 0.0, -2.56)
GOK = (0.10, 0.72, 0.80, 1)
SIS = (170, 225)                        # zeminin gök renginden yeşile geçtiği kareler
ORTA = (np.array([2.3, 0.9, 1.5]), np.array([0.0, 0.0, 0.15]))   # 4.-7. sn: kamera yana döner (yer, hedef kayması)


def orta(k):
    """4.-7. saniyede kadraj değişsin diye 0 -> 1 -> 0 geçiş."""
    a, b = (min(1.0, max(0.0, x)) for x in ((k - 112) / 34, (222 - k) / 38))
    a = min(a, b)
    return a * a * a * (a * (6 * a - 15) + 10)


class Sahne:
    def __init__(self, carpan, ornek):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = self.sc = bpy.context.scene
        sc.render.fps = FPS
        sc.render.engine = "CYCLES"
        gpu_ayar.cihaz(sc)
        sc.cycles.samples = ornek
        sc.cycles.use_denoising = True
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.max_bounces = 3
        sc.render.use_persistent_data = True
        sc.render.resolution_x, sc.render.resolution_y = int(1080 * carpan), int(1920 * carpan)
        sc.render.image_settings.file_format = "PNG"
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Very High Contrast"
        sc.view_settings.exposure = -0.75
        w = bpy.data.worlds.new("Dunya")
        w.use_nodes = True
        nt = w.node_tree
        kor, ayir, ramp = (nt.nodes.new(f"ShaderNode{a}") for a in ("TexCoord", "SeparateXYZ", "ValToRGB"))
        nt.links.new(kor.outputs["Generated"], ayir.inputs[0])
        nt.links.new(ayir.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], nt.nodes["Background"].inputs[0])
        e = ramp.color_ramp.elements
        e[0].color, e[1].color, e[1].position = GOK, (0.02, 0.30, 0.72, 1), 0.6
        nt.nodes["Background"].inputs[1].default_value = 0.8
        sc.world = w
        M = {k: malzeme(k, *a) for k, a in {
            "su": ((0.0, 0.20, 0.95), 0.04, 1.0, 0.07), "beyaz": ((0.95, 0.95, 0.95), 0.25, 0.8), "siyah": ((0.004, 0.004, 0.006), 0.12, 1.0),
            "isilti": ((1, 1, 1), 0.3, 0.0, 1.5), "gri": ((0.75, 0.78, 0.84), 0.2, 1.0), "altin": ((1.0, 0.55, 0.08), 0.25, 0.4),
            "kirmizi": ((0.92, 0.03, 0.04), 0.25, 1.0), "sari": ((1.0, 0.60, 0.01), 0.25, 1.0), "turuncu": ((1.0, 0.22, 0.01), 0.3, 0.8),
            "cam": ((0.03, 0.10, 0.22), 0.1, 1.0), "yesil": ((0.06, 0.45, 0.07), 0.7, 0.0), "agac": ((0.28, 0.12, 0.04), 0.8, 0.0),
            "zemin": ((0.22, 0.62, 0.10), 0.8, 0.0), "fayans": ((0.55, 0.86, 0.92), 0.25, 0.8), "yazi": ((1, 1, 1), 0.5, 0.0, 0.35)}.items()}
        self.M = M
        self.nes = []                                     # (nesne, işlev(k) -> dünya konumu, ölçek, dönüş matrisi ya da None)
        sut = [malzeme(f"Sutun{j}", c, 0.5, 0.2) for j, c in enumerate([(1.0, 0.42, 0.03), (0.98, 0.16, 0.14), (0.55, 0.12, 0.80), (0.95, 0.12, 0.42)])]
        kr = [malzeme(f"Kap{j}", c, 0.2, 1.0) for j, c in enumerate([(0.95, 0.93, 0.88), (1.0, 0.72, 0.02), (0.10, 0.68, 0.30), (0.98, 0.45, 0.62), (0.05, 0.62, 0.66)])]
        self.sutun(sut)
        self.kaplar(kr, sut)
        self.esyalar()
        self.havuz()
        # su nesneleri
        self.su = self.ekle("Su", bpy.data.meshes.new("Bos"), None)
        self.sim = _sim()
        X = self.sim["0_0"].astype(float)
        c = X[X[:, 2] < F.AZ + F.ORAN * 0.95]
        sev = float(np.percentile(c[:, 2], 99.7)) + 0.012 - F.AZ
        z = sev / R
        r = F.RB + (F.RT - F.RB) * (z - F.ZB) / (1 - F.ZB) - 0.01
        disk = birlestir("Durgun", [silindir(r, 0.02, (0, 0, z - 0.01), (0, 0, 0), M["su"], 96)])
        for n in range(2, N):
            self.ekle(f"Durgun{n}", disk, lambda k, n=n: (self.taban(n), boy(n), None) if n > tur_an(max(k, 0))[0] + 1 else None)
        hw = (F.HAV[1] - F.HAV[0], 2 * F.HAV[2], F.HSU + 0.015)
        hs = birlestir("HavuzSu", [kutu("h", hw, ((F.HAV[0] + F.HAV[1]) / 2, 0, F.HAV[3] + hw[2] / 2), M["su"], 0.005)])
        self.ekle("HavuzSu", hs, lambda k: (self.taban(N - 1), boy(N - 1), None) if tur_an(max(k, 0))[0] < N - 1 else None)
        self.damla()
        self.kamera()

    @staticmethod
    def taban(n):
        return np.array([XC, 0, ZC]) * boy(n)

    def ekle(self, ad, me, fn):
        o = bpy.data.objects.new(ad, me)
        self.sc.collection.objects.link(o)
        if fn:
            self.nes.append((o, fn))
        return o

    def sutun(self, sut):
        x0 = -F.AX / R + KENAR / R
        gen, boyu = KENAR - x0, 60.0
        ag = [birlestir(f"Sutun{j}", [kutu("s", (gen, 1.2 - ON_Y, boyu), (KENAR - gen / 2, (1.2 + ON_Y) / 2, -boyu / 2), m, 0.018)]) for j, m in enumerate(sut)]
        font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
        for n in range(-4, N):
            self.ekle(f"Sutun{n}", ag[n % len(ag)], lambda k, n=n: (self.taban(n), boy(n), None))
            if n < 0:
                continue
            c = bpy.data.curves.new(f"Yazi{n}", "FONT")
            c.body, c.font, c.size, c.extrude, c.bevel_depth = hacim_yazi(n), font, 0.42, 0.012, 0.006
            c.align_x, c.align_y = "CENTER", "CENTER"
            c.materials.append(self.M["yazi"])
            o = self.ekle(f"Yazi{n}", c, None)
            bpy.context.view_layer.update()
            kc = min(1.0, 0.82 / o.dimensions.x)
            self.nes.append((o, lambda k, n=n, kc=kc: (self.taban(n) + np.array([KENAR - gen / 2, ON_Y - 0.01, -0.34]) * boy(n), boy(n) * kc, Matrix.Rotation(math.pi / 2, 3, "X"))))

    def kaplar(self, kr, sut):
        M, k = self.M, F.KAL / 2
        eg = math.atan2(F.RT - F.RB, 1 - F.ZB)
        nx, nz = math.cos(eg), -math.sin(eg)
        def cizgi(z, yon):
            r = F.RB + (F.RT - F.RB) * (z - F.ZB) / (1 - F.ZB)
            return r + yon * k * nx, z + yon * k * nz
        ayak = birlestir("Ayak", [a for y in (-0.60, 0.60) for a in (
            kutu("d", (0.13, 0.07, F.PZ + 0.07), (F.PX, y, (F.PZ + 0.07) / 2), M["gri"], 0.02), kutu("t", (0.26, 0.13, 0.05), (F.PX, y, 0.025), M["gri"], 0.015),
            silindir(0.045, 0.03, (F.PX, y + math.copysign(0.045, y), F.PZ), DIK, M["altin"], 32))])
        dz = np.linspace(F.ZB + 0.02, 1.0, 30)
        for n in range(N):
            an, ser = kr[n % 5], [M["beyaz"], M["beyaz"], M["beyaz"], M["beyaz"], M["beyaz"]][n % 5] if n % 5 else M["kirmizi"]
            dis = [cizgi(z, 1) for z in dz]
            agiz = [(F.RT + k * math.cos(a), 1.0 + k * math.sin(a)) for a in np.linspace(0, math.pi, 9)[1:-1]]
            ic = [cizgi(z, -1) for z in dz[::-1]]
            kose = [(F.RB + k * math.sin(a), F.ZB - k * math.cos(a)) for a in np.linspace(0, math.pi / 2, 7)]
            prof = [(0.001, F.ZB - k)] + kose + dis + agiz + ic + [(F.RB - k, F.ZB + k), (0.001, F.ZB + k)]
            bant = [(0.80, 0.90), (0.14, 0.22)] if n % 2 else [(0.80, 0.90)]
            b0 = 1 + len(kose)
            sec = lambda h: int(any(a <= prof[h][1] <= b for a, b in bant)) if b0 <= h < b0 + len(dis) else 0
            pr = [torna(prof, [an, ser], sec), silindir(0.03, 1.2, (F.PX, 0, F.PZ), DIK, M["gri"], 24) if False else silindir(0.032, 0.32, (F.PX, -0.45, F.PZ), DIK, M["gri"], 24),
                  silindir(0.032, 0.32, (F.PX, 0.45, F.PZ), DIK, M["gri"], 24)]
            if n % 3 == 1:                                  # kulp
                bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.04, location=(-0.46, 0, 0.55), rotation=DIK, major_segments=48)
                bpy.ops.object.shade_smooth()
                t = bpy.context.active_object
                t.data.materials.append(an)
                pr.append(t)
            for sg in (-1, 1):
                x = -0.07 + sg * 0.135
                y = -math.sqrt(0.445 ** 2 - x * x)
                pr.append(top(0.098, (x, y, 0.56), M["beyaz"], (1, 0.55, 1.15)))
            me = birlestir(f"Kap{n}", pr)
            goz = []
            for sg in (-1, 1):
                x = -0.07 + sg * 0.135
                y = -math.sqrt(0.445 ** 2 - x * x) - 0.043
                goz += [top(0.054, (x, y, 0.56), M["siyah"], (1, 0.4, 1.1), 24), top(0.017, (x + 0.02, y - 0.02, 0.585), M["isilti"], seg=12)]
            gm = birlestir(f"Goz{n}", goz)
            piv = np.array([F.PX, 0, F.PZ])

            def yer(kk, n=n, kay=(0, 0, 0)):
                a = kap_aci(n, max(kk, 0))
                D = Matrix.Rotation(a, 3, "Y")
                p = piv + np.array(D @ Vector(np.array(kay) - piv))
                return self.taban(n) + p * boy(n), boy(n), D

            def bak(kk, n=n):
                e = tur_an(max(kk, 0))[0]
                d = (-0.022, 0, 0.034) if n > e else (0.022, 0, -0.030) if n == e and kk >= K0 else (-0.01, 0, 0.034) if n == e else (0.024, 0, -0.02)
                return yer(kk, n, d)
            self.ekle(f"Kap{n}", me, yer)
            self.ekle(f"Goz{n}", gm, bak)
            self.ekle(f"Ayak{n}", ayak, lambda kk, n=n: (self.taban(n), boy(n), None))

    def ordek(self):
        M = self.M
        p = [top(0.5, (0, 0, 0.32), M["sari"], (1.15, 0.85, 0.72)), top(0.33, (0.32, 0, 0.88), M["sari"]), top(0.2, (-0.55, 0, 0.52), M["sari"], (1, 0.7, 0.8)),
             top(0.14, (0.66, 0, 0.82), M["turuncu"], (1.2, 1.0, 0.45))]
        for sg in (-1, 1):
            p += [top(0.065, (0.50, sg * 0.24, 0.98), M["siyah"], seg=20), top(0.3, (-0.1, sg * 0.36, 0.40), M["sari"], (1.1, 0.4, 0.65))]
        return birlestir("Ordek", p)

    def esyalar(self):
        """Ölçek eşyaları (metre), basamağın önünde solda."""
        M = self.M
        para = birlestir("Para", [silindir(0.0120, 0.0022, (0, 0, 0.012), DIK, M["altin"], 96), silindir(0.0095, 0.0028, (0, 0, 0.012), DIK, M["altin"], 96)])
        bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=1)
        ico = bpy.context.active_object
        nok = [v.co.normalized() for v in ico.data.vertices]
        bpy.data.objects.remove(ico)
        f = [top(0.11, (0, 0, 0.11), M["beyaz"])]
        for q in nok:
            c = silindir(0.036, 0.012, tuple(q * 0.1045 + Vector((0, 0, 0.11))), (0, 0, 0), M["siyah"], 5)
            c.rotation_mode = "QUATERNION"
            c.rotation_quaternion = q.to_track_quat("Z", "Y")
            f.append(c)
        futbol = birlestir("Futbol", f)
        koni = birlestir("Koni", [silindir(0.20, 0.62, (0, 0, 0.34), (0, 0, 0), M["turuncu"], 48, 0.03), silindir(0.155, 0.14, (0, 0, 0.32), (0, 0, 0), M["beyaz"], 48, 0.115),
                                  kutu("t", (0.5, 0.5, 0.05), (0, 0, 0.025), M["turuncu"], 0.015)])
        ar = [kutu("a", (3.9, 1.7, 0.62), (0, 0, 0.62), M["kirmizi"], 0.16), kutu("b", (2.1, 1.5, 0.62), (-0.15, 0, 1.13), M["cam"], 0.2),
              kutu("c", (1.8, 1.4, 0.12), (-0.15, 0, 1.43), M["kirmizi"], 0.05)]
        ar += [silindir(0.34, 0.25, (x, y, 0.34), DIK, M["siyah"]) for x in (-1.2, 1.2) for y in (-0.8, 0.8)]
        araba = birlestir("Araba", ar)
        self.ord = self.ordek()
        for me, n, x, y, o, rz in ((para, 2, -0.24, -0.74, 1, 0.25), (self.ord, 4, -0.22, -0.78, 0.055, -0.5), (futbol, 7, -0.24, -0.74, 1, 0), (koni, 9, -0.22, -0.72, 1, 0.3), (araba, 13, -0.20, -0.80, 1, 0.12)):
            D = Matrix.Rotation(rz, 3, "Z")
            self.ekle("Esya", me, lambda k, n=n, x=x, y=y, o=o, D=D: (self.taban(n) + np.array([x, y, 0]) * boy(n), o, D))

    def havuz(self):
        M, (x0, x1, yy, z0, z1) = self.M, F.HAV
        kn = (lambda k: (self.taban(N - 1), boy(N - 1), None) if k >= SIS[0] else None)
        nt = M["zemin"].node_tree                           # uzaktaki zemin gök renginden yeşile yumuşak geçer
        ck = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        ye = ck.inputs["Surface"].links[0].from_socket
        gk, self.sis = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
        gk.inputs["Color"].default_value, gk.inputs["Strength"].default_value = GOK, 0.8
        nt.links.new(gk.outputs[0], self.sis.inputs[1])
        nt.links.new(ye, self.sis.inputs[2])
        nt.links.new(self.sis.outputs[0], ck.inputs["Surface"])
        b, d = 40.0, 3.0
        zem = [duz((b, yy * 2, d), (x0 - b / 2, 0, z1 - d / 2), M["zemin"]), duz((b, yy * 2, d), (x1 + b / 2, 0, z1 - d / 2), M["zemin"])]
        zem += [duz((2 * b, b, d), (0, sg * (yy + b / 2), z1 - d / 2), M["zemin"]) for sg in (-1, 1)]
        zem += [duz((0.006, 2 * yy, z1 - z0), (x, 0, (z0 + z1) / 2), M["fayans"]) for x in (x0, x1)]
        zem += [duz((x1 - x0, 0.006, z1 - z0), ((x0 + x1) / 2, y, (z0 + z1) / 2), M["fayans"]) for y in (-yy, yy)]
        for q in ((x0 - 0.05, 0, 0.1, 2 * yy + 0.2), (x1 + 0.05, 0, 0.1, 2 * yy + 0.2), ((x0 + x1) / 2, -yy - 0.05, x1 - x0, 0.1), ((x0 + x1) / 2, yy + 0.05, x1 - x0, 0.1)):
            zem.append(kutu("k", (q[2], q[3], 0.05), (q[0], q[1], z1 + 0.012), M["beyaz"], 0.012))
        zem.append(kutu("t", (x1 - x0 + 0.02, 2 * yy + 0.02, 0.1), ((x0 + x1) / 2, 0, z0 - 0.05), M["fayans"], 0.002))
        self.ekle("Havuz", birlestir("Havuz", zem), kn)
        ag = birlestir("Agac", [silindir(0.22, 2.6, (0, 0, 1.3), (0, 0, 0), M["agac"])]
                       + [top(r, q, M["yesil"]) for r, q in ((1.5, (0, 0, 3.6)), (1.1, (-0.9, -0.3, 3.0)), (1.1, (0.95, -0.2, 3.1)), (1.1, (0.1, 0, 4.7)))])
        for x, y, o in ((1.0, 1.9, 1.1), (1.9, 2.3, 1.35), (2.8, 1.8, 1.0), (3.6, 2.4, 1.3), (4.4, 1.6, 1.1)):
            self.ekle("Agac", ag, lambda k, x=x, y=y, o=o: (self.taban(N - 1) + np.array([x, y, z1]) * boy(N - 1), o, None))
        sem = birlestir("Semsiye", [silindir(0.05, 2.6, (0, 0, 1.3), (0, 0, 0), M["beyaz"]), silindir(1.7, 0.7, (0, 0, 2.6), (0, 0, 0), M["kirmizi"], 10, 0.05),
                                    kutu("h", (1.1, 2.6, 0.12), (1.5, 0, 0.06), M["sari"], 0.04), kutu("h", (1.1, 0.7, 0.16), (1.5, 0.9, 0.10), M["beyaz"], 0.05)])
        for x, y, r in ((0.95, -1.32, 0.3), (1.85, -1.25, 0.1)):
            self.ekle("Semsiye", sem, lambda k, x=x, y=y, r=r: (self.taban(N - 1) + np.array([x, y, z1]) * boy(N - 1), 1.0, Matrix.Rotation(r, 3, "Z")))
        # ördek: su yüzeyini izler
        sim = _sim()
        sx, sy = 1.86, 0.26
        z = []
        for f in range(SON_TUR[0]):
            X = sim[f"{N - 1}_{f}"].astype(float)
            c = X[(np.abs(X[:, 0] - sx) < 0.22) & (X[:, 1] < 0.5) & (X[:, 2] < z1 + 0.25)]
            z.append(np.percentile(c[:, 2], 90) if len(c) > 30 else np.nan)
        z = np.array(z)
        z = np.where(np.isnan(z), np.nanmin(z), z)
        z = np.maximum.accumulate(gaussian_filter1d(np.maximum(z, F.HAV[3] + F.HSU), 2.0, mode="nearest"))

        def ord(k):
            e, f, _ = tur_an(max(k, 0))
            q = z[min(f, len(z) - 1)] if e == N - 1 else F.HAV[3] + F.HSU
            sal = max(0, k - DORUK) if k > 0 else 0
            D = Matrix.Rotation(-0.6, 3, "Z") @ Matrix.Rotation(0.30 * math.sin(sal * 0.35) * min(1, sal / 4), 3, "Y") @ Matrix.Rotation(0.12 * math.sin(k * 0.12), 3, "X")
            return self.taban(N - 1) + np.array([sx, sy, q - 0.05]) * boy(N - 1), 0.42 * boy(N - 1), D
        self.ekle("DevOrdek", self.ord, ord)

    def damla(self):
        M = self.M
        t = birlestir("Musluk", [silindir(0.05, 1.15, (-0.80, 0, 1.22 + 0.57), (0, 0, 0), M["gri"], 32), top(0.075, (-0.80, 0, 2.36), M["altin"], seg=24),
                                 silindir(0.05, 0.80, (-0.40, 0, 2.36), (0, math.pi / 2, 0), M["gri"], 32), top(0.075, (0, 0, 2.36), M["gri"], seg=24),
                                 silindir(0.075, 0.22, (0, 0, 2.24), (0, 0, 0), M["gri"], 32, 0.06), silindir(0.10, 0.05, (0, 0, 2.13), (0, 0, 0), M["altin"], 32)])
        self.ekle("Musluk", t, lambda k: (self.taban(0), boy(0), None))
        d = birlestir("Damla", [top(0.105, (0, 0, 0), M["su"]), silindir(0.092, 0.20, (0, 0, 0.138), (0, 0, 0), M["su"], 48, 0.004)])

        def yer(k):
            if k >= K0:
                return None
            if k < 0:
                return self.taban(0) + np.array([0, 0, 2.08]) * boy(0), boy(0) * (0.75 + 0.25 * (k + 7) / 7), None
            return self.taban(0) + np.array([0, 0, 2.06 - 1.08 * (k + 1) ** 2 / (K0 + 1) ** 2]) * boy(0), boy(0), None
        self.ekle("Damla", d, yer)

    def kamera(self):
        cv = bpy.data.cameras.new("Kamera")
        cv.sensor_fit, cv.sensor_height, cv.lens = "VERTICAL", 36, 47
        cv.clip_start, cv.clip_end = 0.02, 5000
        co = self.ekle("Kamera", cv, None)
        co.location = KAM_YER
        co.rotation_euler = (Vector(KAM_HEDEF) - Vector(KAM_YER)).to_track_quat("-Z", "Y").to_euler()
        self.sc.camera = self.kam = co
        l = bpy.data.lights.new("Gunes", "SUN")
        l.energy, l.angle, l.color = 4.6, 0.10, (1, 0.95, 0.88)
        self.ekle("Gunes", l, None).rotation_euler = Vector((-0.45, 0.75, -0.95)).to_track_quat("-Z", "Y").to_euler()
        # su perdesi: kamera uzayında dalgalı levha, aşağıdan yukarı geçer
        d = 0.5
        self.eh = d * 36 / 47                               # ekran yüksekliği
        nx, ny = 90, 260
        u, v = np.meshgrid(np.linspace(-0.62, 0.62, nx), np.linspace(-1, 1, ny))
        kn = 0.07 * np.sin(u * 9 + 0.6) + 0.045 * np.sin(u * 21 + 2) + 0.02 * np.sin(u * 43)
        y = v + kn * np.abs(v) ** 3
        zz = 0.010 * np.sin(u * 14 + 5 * v) + 0.013 * np.sin(v * 17 + 4 * np.sin(u * 5)) + 0.002 * np.sin(u * 31 - v * 23)
        P = np.stack([u * self.eh, y * self.eh, zz * self.eh * 1.6], -1).reshape(-1, 3)
        i = np.arange(nx * (ny - 1)).reshape(ny - 1, nx)[:, :-1].ravel()
        me = bpy.data.meshes.new("Perde")
        me.from_pydata(P.tolist(), [], np.stack([i, i + 1, i + nx + 1, i + nx], 1).tolist())
        me.polygons.foreach_set("use_smooth", np.ones(len(i), bool))
        me.materials.append(self.M["su"])
        self.perde = self.ekle("Perde", me, None)
        self.perde.parent = co
        self.perde_z = -d

    def kare(self, k):
        """k (0 tabanlı) karesini kurar."""
        kk = k if k < KES else k - KARE
        s = olcek(max(kk, 0))
        u = min(1.0, max(0.0, (kk - BAS[-1] - 2) / 20))
        self.kam.location = np.array(KAM_YER) + np.array([0.50, 0, 0.18]) * (u * u * (3 - 2 * u)) + ORTA[0] * orta(kk)
        self.kam.rotation_euler = (Vector(np.array(KAM_HEDEF) + ORTA[1] * orta(kk)) - Vector(np.array(KAM_YER) + ORTA[0] * orta(kk))).to_track_quat("-Z", "Y").to_euler()
        a = min(1.0, max(0.0, (kk - SIS[0]) / (SIS[1] - SIS[0])))
        self.sis.inputs[0].default_value = a * a * (3 - 2 * a)
        d = k - DORUK
        if d >= 0:                                         # çarpma sarsıntısı
            s *= 1 + 0.018 * math.cos(2.4 * d) * math.exp(-d / 3)
        for o, fn in self.nes:
            r = fn(kk)
            o.hide_render = r is None
            if r is None:
                continue
            yer, olc, D = r
            p = np.asarray(yer) / s
            uz = float(np.abs(p).max())
            o.hide_render = (uz > 60 and o.name != "Havuz") or (olc / s < 0.004 and uz < 0.05)
            o.matrix_world = Matrix.Translation(p) @ (D.to_4x4() if D is not None else Matrix.Identity(4)) @ Matrix.Scale(olc / s, 4)
        n, f, _ = tur_an(max(kk, 0))
        X = self.sim[f"{n}_{min(f, (TUR + [SON_TUR[0]])[n] - 1)}"].astype(float)
        t = X[:, 1] < 0.01                                 # simetri düzlemine yapışan ince tabaka komşu boşluğa yayılır
        X[t, 1] = 0.065 * ((X[t, 0] * 617.0 + X[t, 2] * 389.0) % 1.0)
        V, Y = F.yuzey(X)
        me = bpy.data.meshes.new("Su")
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(Y.size)
        me.loops.foreach_set("vertex_index", Y.ravel().astype(np.int32))
        me.polygons.add(len(Y))
        me.polygons.foreach_set("loop_start", np.arange(0, Y.size, 4, dtype=np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.ones(len(Y), bool))
        me.materials.append(self.M["su"])
        eski, self.su.data = self.su.data, me
        bpy.data.meshes.remove(eski)
        self.su.matrix_world = Matrix.Translation(self.taban(n) / s) @ Matrix.Scale(boy(n) / s, 4)
        u = (k - DORUK - 4) / (KARE - 1 - DORUK - 4)
        self.perde.hide_render = not 0 <= u <= 1
        self.perde.location = (0, (-1.62 + 3.24 * u) * self.eh, self.perde_z)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/damla")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=16)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    denetle()
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    if a.render_yok:
        return
    S = Sahne(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    for k in [int(q) for q in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        S.kare(k - 1)
        S.sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
