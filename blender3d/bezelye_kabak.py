"""
3D Shorts: "Bir bezelye 1 tonluk kabağı oynatır mı?" (F5a: küçükten deve zincirleme) - her meyve 1,6 kat büyüğünü yuvarlar.

12 meyve/sebze: 8 mm bezelyeden 1,4 m'lik dev kabağa; kabak sonda oyuncak kaleyi yıkar. Kamera boyla birlikte uzaklaşır.
Doruktan sonra kamera kabağın gözbebeğine dalar ve bezelyenin gözbebeğinden çıkar (döngü). Zincirin fiziği bezelye_fizik.py'de.

Kullanım:
    python3 blender3d/bezelye_kabak.py --cikti cikti/bezelye --onizleme --kareler 1,40,100
    PIXELDROP_CPU=1 python3 blender3d/bezelye_kabak.py --cikti cikti/bezelye --carpan 0.75 --ornek 16
    python3 blender3d/montaj.py cikti/bezelye --video videolar/3d-39-bezelye-kabak.mp4 --yazi-y 0.06 --yazi "CAN A PEA MOVE\\nA 1-TON PUMPKIN?"
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bezelye_fizik as F  # noqa: E402
import gpu_ayar  # noqa: E402
from damla_havuz import DIK, birlestir, duz, silindir, top  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from ziplama_yuzde import kutu  # noqa: E402

FPS = 30
R, N, H = F.ORAN, F.N, F.H
AG = ["0.3 g", "1 g", "5 g", "19 g", "75 g", "300 g", "1.3 kg", "5 kg", "21 kg", "87 kg", "360 kg", "1.4 TONS"]
K1 = 7                                              # bezelyenin yaban mersinine çarptığı kare
TUR = [round(a) for a in np.linspace(25, 38, N - 2)]
SON = 42                                            # kabağın vurulmasından kaleye çarpmasına
VUR = [0, K1] + [K1 + sum(TUR[:i + 1]) for i in range(N - 2)]   # VUR[i]: i. topun vurulduğu kare
DORUK = VUR[-1] + SON
KARE = DORUK + 18
KES = DORUK + 11                                    # bu kareden sonra bezelyenin gözünden çıkılır
SURE = KARE / FPS
SA, CA = math.sin(F.ALFA), math.cos(F.ALFA)
L, NR = np.array([0, -CA, -SA]), np.array([0, -SA, CA])         # yol boyunca aşağı, yola dik yukarı
S0 = F.denge(H[-1]) / H[-1]                         # bekleme noktası (çap birimi)
S1, RY = 6.35, 2.2                                  # yolun düzleşmeye başladığı yer, dönüş yarıçapı (kabak çapı birimi)
SK = S0 + 2.80                                      # kabak merkezinin kaleye değdiği yer

_t, _o, _vur, _hiz = F.zincir()
_o = _o[:-1]
_t = _t[:-1]
_T = np.array([0] + list(_vur[1:]))                  # fiziksel vuruş anları


def _kabak():
    """Kabağın vurulduktan sonraki (zaman, konum) eğrisi: eğimde çözüm, düzlükte sabit hız."""
    i0 = int(np.searchsorted(_t, _vur[-1]))
    s = _o[i0:, -1] / H[-1]
    t = _t[i0:] - _t[i0]
    j = int(np.argmax(s > S1 + 0.6))
    assert j > 0, "kabak tümseği aşamıyor"
    v = (s[j] - s[j - 5]) / (t[j] - t[j - 5])
    tt = np.concatenate([t[:j], t[j] + np.linspace(0, 2, 400)])
    ss = np.concatenate([s[:j], s[j] + v * np.linspace(0, 2, 400)])
    tc = float(np.interp(SK, ss, tt))
    return tt, ss, tc, v


KT, KS, KTC, KV = _kabak()


def konum(k):
    """k karesinde bütün topların s konumu (m)."""
    k = max(k, 0)
    if k <= VUR[-1]:
        i = min(max(int(np.searchsorted(VUR, k, "right")) - 1, 0), N - 2)
        t = _T[i] + (_T[i + 1] - _T[i]) * (k - VUR[i]) / (VUR[i + 1] - VUR[i])
    else:
        t = _T[-1] + KTC * (k - VUR[-1]) / SON
    s = np.array([np.interp(t, _t, _o[:, j]) for j in range(N)])
    if k > VUR[-1]:
        if k <= DORUK:
            s[-1] = H[-1] * np.interp(t - _T[-1], KT, KS)
        else:                                        # kaleye girince yavaşlar; toplam dönüş bir tam tur olur
            s[-1] = H[-1] * (SK + (S0 + math.pi - SK) * (1 - math.exp(-(k - DORUK) / 4)))
    return s


def yer(s, h):
    """Topun merkezi (dünya)."""
    if s > S1 * H[-1]:
        q, c = (s / H[-1] - S1), RY * H[-1]
        a = min(q / RY, F.ALFA)
        p = L * S1 * H[-1] + NR * c                  # dönüş merkezi
        d = math.cos(a) * (-NR) + math.sin(a) * L
        p = p + d * (c - h / 2)
        e = max(0.0, q - RY * F.ALFA) * H[-1]
        return p + np.array([0, -e, 0])
    return L * s + NR * (h / 2 + float(F.yol(s)[0]))


DUZ_Z = float((L * S1 * H[-1] + NR * RY * H[-1])[2] - RY * H[-1])   # düzlüğün yüksekliği
DUZ_Y = float((L * S1 * H[-1] + NR * RY * H[-1])[1])               # dönüşün bittiği y

_k = np.arange(KARE + 1)
_l = np.interp(_k, [0] + VUR[1:] + [DORUK, KARE], [0.0] + [a - 0.35 for a in range(1, N)] + [N - 1 + 0.30] * 2)
LOGS = gaussian_filter1d(_l, 8, mode="nearest")
LOGS = (LOGS - LOGS[0]) * math.log(R) + math.log(H[0])


def olaylar():
    gam = [0, 2, 4, 7, 9]
    o = []
    for n in range(1, N):
        b = N - 1 - n
        f = 87.31 * 2 ** ((gam[b % 5] + 12 * (b // 5)) / 12)
        o += [{"kare": VUR[n], "tur": "ahsap", "nota": max(110.0, f), "guc": 0.9 + 0.03 * n}, {"kare": VUR[n], "tur": "nota", "nota": f, "uzunluk": 0.3}]
        o.append({"kare": VUR[n] + round(0.42 * (TUR[n - 1] if n < N - 1 else SON)), "tur": "tik", "nota": f * 2, "guc": 1.2})
        if n >= 6:
            o.append({"kare": VUR[n], "tur": "bonk"})
    for j in range(5):
        o.append({"kare": DORUK + 1 + j * 2, "tur": "ahsap", "nota": 520.0 - 70 * j})
    o += [{"kare": VUR[-1] + 24, "tur": "bonk"}, {"kare": DORUK, "tur": "final"}, {"kare": DORUK, "tur": "bonk"}, {"kare": DORUK + 5, "tur": "firlat"}]
    return sorted(o, key=lambda a: a["kare"])


def denetle():
    kg = 1000 * math.pi / 6 * H ** 3
    print("[denetim] kg", kg.round(4), f"boy {H[0] * 1000:.0f} mm -> {H[-1]:.2f} m")
    assert (_vur[1:] > 0).all() and (np.diff(_vur[1:]) > 0).all(), "zincir kopuyor"
    d = F.kontrol()
    print(f"[denetim] bezelye 10 kat hızla doğrudan çarpınca kabak en çok {d:.4f} çap oynar; zincirle tümseği {KV:.2f} çap/sn aşar")
    assert d < 0.05
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    print(f"[denetim] {KARE} kare {SURE:.2f} sn, doruk {DORUK / FPS:.2f}, en uzun sessizlik {ara} kare, turlar {TUR}")
    assert ara <= FPS and 0.3 <= (KARE - DORUK) / FPS <= 0.65


KAM_YER = np.array([2.1, -13.0, 3.1])
KAM_HEDEF = np.array([-0.12, -5.75, -2.30])
KAM_LENS = 42
ORTA = (np.array([-4.8, 1.0, -1.5]), np.array([0.75, 0.15, 0.1]))   # 4.-7. sn: kamera öbür yana, alçağa iner


def orta(k):
    """4.-7. saniyede kadraj değişsin diye 0 -> 1 -> 0 geçiş."""
    a, b = (min(1.0, max(0.0, x)) for x in ((k - 112) / 34, (222 - k) / 38))
    a = min(a, b)
    return a * a * a * (a * (6 * a - 15) + 10)


YUZ = (KAM_YER - L * 6) / np.linalg.norm(KAM_YER - L * 6)       # yüzün baktığı yön
YUZ = np.array([YUZ[0], YUZ[1], YUZ[2] * 0.55])
YUZ /= np.linalg.norm(YUZ)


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
        e[0].color, e[1].color, e[1].position = (0.30, 0.78, 1.0, 1), (0.03, 0.25, 0.85, 1), 0.6
        nt.nodes["Background"].inputs[1].default_value = 0.8
        sc.world = w
        self.M = {k: malzeme(k, *a) for k, a in {
            "beyaz": ((0.95, 0.95, 0.95), 0.25, 0.8), "siyah": ((0.0, 0.0, 0.0), 0.25, 0.6), "isilti": ((1, 1, 1), 0.3, 0.0, 1.5),
            "sap": ((0.16, 0.30, 0.04), 0.6, 0.1), "yaprak": ((0.10, 0.55, 0.06), 0.5, 0.2), "agac": ((0.55, 0.28, 0.10), 0.6, 0.2),
            "cim0": ((0.20, 0.62, 0.08), 0.8, 0.0), "cim1": ((0.30, 0.74, 0.12), 0.8, 0.0), "sari": ((1.0, 0.60, 0.01), 0.3, 0.8),
            "oluk0": ((0.55, 0.13, 0.85), 0.25, 0.8), "oluk1": ((0.95, 0.90, 0.98), 0.25, 0.8), "tumsek": ((1.0, 0.45, 0.02), 0.25, 0.8),
            "yazi": ((0.02, 0.02, 0.03), 0.5, 0.0), "pembe": ((0.98, 0.20, 0.48), 0.3, 0.6), "mavi": ((0.05, 0.35, 0.95), 0.3, 0.6),
            "kirmizi": ((0.92, 0.03, 0.04), 0.25, 0.9)}.items()}
        self.nes = []
        self.meyveler()
        self.yol()
        self.kale()
        self.kamera()

    def ekle(self, ad, me, fn):
        o = bpy.data.objects.new(ad, me)
        self.sc.collection.objects.link(o)
        if fn:
            self.nes.append((o, fn))
        return o

    # ---------- toplar (çapı 1, merkez sıfırda; sap +z) ----------
    def top_agi(self, n):
        M = self.M
        def mat(ad, c, r=0.3, coat=0.7):
            return malzeme(ad, c, r, coat)

        def dilimli(a, d, m, bas=1.0, seg=160):
            """Dilimli küre: a dilim sayısı, d derinlik."""
            o = top(0.5, (0, 0, 0), m, seg=seg)
            for v in o.data.vertices:
                f = math.atan2(v.co.y, v.co.x)
                r = math.hypot(v.co.x, v.co.y) / 0.5
                g = 1 - d * (1 - abs(math.sin(a * f / 2)) ** 0.7) * r
                kz = 1 - 0.18 * math.exp(-(r / 0.28) ** 2)          # sap çukuru
                v.co = (v.co.x * g, v.co.y * g, v.co.z * kz * bas)
            return o

        def sap(r, b, z=0.46, m=None, eg=0.25):
            return silindir(r, b, (0, 0, z + b / 2 - 0.03), (eg, 0, 0), m or M["sap"], 24, r * 0.7)

        def yaprak(x, z, rz, s=1.0):
            return top(0.13 * s, (x * math.cos(rz), x * math.sin(rz), z), M["yaprak"], (1.3, 0.7, 0.16), 24)
        if n == 0:
            p = [top(0.5, (0, 0, 0), mat("Bezelye", (0.30, 0.80, 0.04)))]
        elif n == 1:
            p = [top(0.5, (0, 0, 0), mat("Mersin", (0.05, 0.10, 0.55), 0.5, 0.3))]
            p += [silindir(0.05, 0.13, (0.15 * math.cos(a), 0.15 * math.sin(a), 0.48), (0, 0, a), p[0].data.materials[0], 3, 0.005) for a in np.arange(5) * 1.2566]
        elif n == 2:
            p = [dilimli(2, 0.05, mat("Kiraz", (0.80, 0.01, 0.03), 0.12, 1.0)), sap(0.022, 0.42, 0.40)]
        elif n == 3:
            p = [dilimli(1, 0.06, mat("Erik", (0.32, 0.03, 0.42), 0.3, 0.6)), sap(0.03, 0.14, 0.41), yaprak(0.16, 0.47, 0.7)]
        elif n == 4:
            p = [top(0.5, (0, 0, 0), mat("Misket", (0.22, 0.66, 0.03), 0.35, 0.6)), top(0.07, (0, 0, 0.47), p0 := M["yaprak"], (1, 1, 0.6), 20)]
        elif n == 5:
            p = [top(0.5, (0, 0, 0), mat("Portakal", (1.0, 0.30, 0.0), 0.4, 0.5)), sap(0.03, 0.06, 0.47), yaprak(0.15, 0.50, 2.4, 1.2)]
        elif n == 6:
            p = [top(0.5, (0, 0, 0), mat("Greyfurt", (1.0, 0.22, 0.16), 0.4, 0.5)), sap(0.035, 0.05, 0.47)]
        elif n == 7:
            p = [dilimli(12, 0.035, mat("Kavun", (0.98, 0.62, 0.22), 0.55, 0.2)), sap(0.035, 0.12, 0.40)]
        elif n == 8:
            m = malzeme("Karpuz", (0.05, 0.36, 0.05), 0.2, 0.9)
            p = [top(0.5, (0, 0, 0), m, seg=420), sap(0.03, 0.10, 0.47)]
            k = malzeme("KarpuzCizgi", (0.30, 0.68, 0.14), 0.2, 0.9)
            p[0].data.materials.append(k)
            for f in p[0].data.polygons:
                a = math.atan2(f.center.y, f.center.x) * 5 / math.pi
                a += 0.22 * math.sin(f.center.z * 24) + 0.09 * math.sin(f.center.z * 51 + 1)
                f.material_index = int((a % 2) > 1.25)
        else:
            c = [(1.0, 0.36, 0.01), (0.98, 0.72, 0.42), (1.0, 0.24, 0.0)][n - 9]
            p = [dilimli([10, 12, 14][n - 9], 0.10, mat(f"Kabak{n}", c, 0.35, 0.5)), sap(0.06, 0.24, 0.36, eg=0.3)]
            if n == 11:
                p.append(yaprak(0.2, 0.47, 0.5, 1.3))
        # yüz
        z = Vector((0, 0, 1))
        f = Vector(YUZ)
        sag = z.cross(f).normalized()
        yuk = f.cross(sag).normalized()
        self.bebek = []
        yuzey = 0.485 if n in (9, 10, 11) else 0.5
        for sg in (-1, 1):
            d = (f + sag * sg * 0.29 + yuk * 0.10).normalized()
            q = top(0.115, (0, 0, 0), M["beyaz"], (1, 1, 0.45), 72)
            q.rotation_mode = "QUATERNION"
            q.rotation_quaternion = d.to_track_quat("Z", "Y")
            q.location = d * yuzey * 0.985
            b = top(0.068, (0, 0, 0), M["siyah"], (1, 1, 0.35), 72)
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = d.to_track_quat("Z", "Y")
            b.location = d * (yuzey + 0.032)
            self.bebek.append(np.array(d * (yuzey + 0.054)))
            i = top(0.017, d * (yuzey + 0.054) + sag * 0.026 + yuk * 0.03, M["isilti"], seg=40)
            p += [q, b, i]
        d = (f - yuk * 0.17).normalized()
        a = top(0.045, d * yuzey, M["siyah"], (1, 1, 1), 24)
        a.rotation_mode = "QUATERNION"
        a.rotation_quaternion = d.to_track_quat("Z", "Y")
        a.scale = (1.3, 0.8, 0.35)
        p.append(a)
        return birlestir(f"Top{n}", p)

    def meyveler(self):
        s0 = [F.denge(h) for h in H]

        def don(n, s):
            return Matrix.Rotation((s - s0[n]) / (H[n] / 2), 3, "X")
        self.don = don
        for n in range(N):
            self.ekle(f"Top{n}", self.top_agi(n), lambda k, n=n: (yer(self.s[n], H[n]), H[n], don(n, self.s[n])))
        # ağırlık levhaları
        M = self.M
        font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
        lev = birlestir("Levha", [kutu("l", (1.0, 0.07, 0.42), (0, 0, 0.95), M["beyaz"], 0.05), silindir(0.045, 1.6, (0, 0.04, 0.1), (0, 0, 0), M["agac"], 24)])
        D = Matrix.Rotation(0.42, 3, "Z") @ Matrix.Rotation(-0.25, 3, "X")
        for n in range(N):
            p = L * S0 * H[n] + np.array([-1.18, 0.05, -0.42]) * H[n]
            self.ekle(f"Levha{n}", lev, lambda k, p=p, n=n: (p, H[n], D))
            c = bpy.data.curves.new(f"Yazi{n}", "FONT")
            c.body, c.font, c.size, c.extrude = AG[n], font, 0.40, 0.01
            c.align_x, c.align_y = "CENTER", "CENTER"
            c.materials.append(M["yazi"])
            o = self.ekle(f"Yazi{n}", c, None)
            bpy.context.view_layer.update()
            kc = min(0.95, 0.88 / o.dimensions.x)
            q = p + np.array(D @ Vector((0, -0.045, 0.95))) * H[n]
            self.nes.append((o, lambda k, q=q, n=n, kc=kc: (q, H[n] * kc, D @ Matrix.Rotation(math.pi / 2, 3, "X"))))

    def yol(self):
        """Oluk: kendine benzer dilimler; sonda düzlüğe döner. Çimen yamaç ve düzlük."""
        M = self.M
        yar, kal, ac = 0.60, 0.05, math.radians(68)

        def dilim(ad, ss, m, son=False):
            """ss: yol uzaklıkları (çap birimi, h=1)."""
            an = np.linspace(-ac, ac, 33)
            v, nc = [], 2 * len(an)
            for s in ss:
                if son and s > S1:
                    a = min((s - S1) / RY, F.ALFA)
                    c0 = L * S1 + NR * RY
                    d = math.cos(a) * (-NR) + math.sin(a) * L
                    p, nn = c0 + d * RY + np.array([0, -max(0.0, s - S1 - RY * F.ALFA), 0]), -d
                else:
                    p, nn = L * s + NR * float(F.yol(np.array([s * H[-1]]))[0]) / H[-1], NR
                for r, dizi in ((yar, an), (yar + kal, an[::-1])):
                    for a in dizi:
                        v.append(p + nn * (yar - r * math.cos(a)) + np.array([r * math.sin(a), 0, 0]))
            f = [(i * nc + j, i * nc + (j + 1) % nc, (i + 1) * nc + (j + 1) % nc, (i + 1) * nc + j) for i in range(len(ss) - 1) for j in range(nc)]
            f += [tuple(range(nc)), tuple((len(ss) - 1) * nc + j for j in range(nc))[::-1]]
            me = bpy.data.meshes.new(ad)
            me.from_pydata([tuple(q) for q in v], [], f)
            for q in (m if isinstance(m, list) else [m]):
                me.materials.append(q)
            if isinstance(m, list):
                for i, p in enumerate(me.polygons):
                    s = ss[min(i // nc, len(ss) - 2)]
                    p.material_index = int(abs(s - F.CC - F.TD) < 0.20)
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            for p in me.polygons:
                p.use_smooth = len(p.vertices) == 4
            o = bpy.data.objects.new(ad, me)
            self.sc.collection.objects.link(o)
            return birlestir(ad, [o])
        a, b = 4.55, 4.55 * R
        ag = [dilim(f"Oluk{j}", np.linspace(a, b, 90), [self.M[f"oluk{j}"], M["tumsek"]]) for j in (0, 1)]
        for n in range(-7, N - 1):
            h = H[0] * R ** n
            self.ekle(f"Oluk{n}", ag[n % 2], lambda k, h=h: (np.zeros(3), h, None))
        ss = np.concatenate([np.linspace(a, S1, 70), S1 + np.linspace(0, RY * F.ALFA, 20)[1:], [S1 + RY * F.ALFA + 0.25]])
        self.ekle("OlukSon", dilim("OlukSon", ss, [self.M[f"oluk{(N - 1) % 2}"], M["tumsek"]], True), lambda k: (np.zeros(3), H[-1], None))
        # yamaç: tepeden geçen, oluktan biraz dik düzlem (kendine benzer çizgiler)
        dg = F.ALFA + math.radians(6.5)
        Lg = np.array([0, -math.cos(dg), -math.sin(dg)])
        cim = []
        for j in (0, 1):
            me = bpy.data.meshes.new(f"Cim{j}")
            v = [tuple(Lg * s + np.array([x, 0, 0])) for s in (4.0, 4.0 * math.sqrt(R)) for x in (-60, 60)]
            me.from_pydata(v, [], [(0, 2, 3, 1)])
            me.materials.append(M[f"cim{j}"])
            cim.append(me)
        self.zem_y = None
        z_duz = DUZ_Z / H[-1] - 0.02
        s_max = -z_duz / math.sin(dg)
        for i in range(-10, 2 * N + 3):
            h = H[0] * math.sqrt(R) ** i
            if 4.0 * h > s_max * H[-1]:
                continue
            self.ekle(f"Cim{i}", cim[i % 2], lambda k, h=h: (np.zeros(3), h, None))
        d = birlestir("Duzluk", [duz((400, 200, 1), (0, -100 - 2.0, z_duz - 0.5), M["cim0"])])
        self.ekle("Duzluk", d, lambda k: (np.zeros(3), H[-1], None))
        # papatyalar ve direkler
        cic = birlestir("Papatya", [silindir(0.015, 0.22, (0, 0, 0.10), (0, 0, 0), M["yaprak"], 12), top(0.045, (0, 0, 0.22), M["sari"], (1, 1, 0.6), 16)]
                        + [top(0.05, (0.075 * math.cos(q), 0.075 * math.sin(q), 0.215), M["beyaz"], (1, 0.6, 0.25), 12) for q in np.arange(7) * 0.8976])
        dir_ = birlestir("Direk", [silindir(0.07, 1.6, (0, 0, -0.80), (0, 0, 0), M["agac"], 32)])
        rng = random.Random(5)
        yr = [(rng.choice((-1, 1)) * rng.uniform(1.1, 3.2), rng.uniform(4.3, 4.3 * R), rng.uniform(0.8, 1.6)) for _ in range(13)]
        for n in range(-3, N + 1):
            h = H[0] * R ** n
            for x, s, o in yr:
                p = (Lg * s + np.array([x, 0, 0])) * h
                if p[2] > DUZ_Z:
                    self.ekle("Papatya", cic, lambda k, p=p, o=o, h=h: (p, o * h, None))
            if n < N:
                p = L * 4.9 * h - NR * 0.04 * h
                self.ekle("Direk", dir_, lambda k, p=p, h=h: (p, h, None))
        for x, y, o in ((-1.9, -8.6, 1.5), (1.7, -9.3, 1.3), (-1.5, -10.0, 1.4), (2.2, -8.2, 1.6), (0.9, -10.6, 1.2)):
            self.ekle("Papatya", cic, lambda k, x=x, y=y, o=o: (np.array([x, y, z_duz]) * H[-1], o * H[-1], None))

    def kale(self):
        """Oyuncak bloklardan kale; yıkılışı Blender katı cisim çözücüsüyle, kabak birimi (çap = 1) içinde."""
        M, sc = self.M, self.sc
        y0 = (yer(SK * H[-1], H[-1])[1] / H[-1]) - 0.5 - 0.13
        z0 = DUZ_Z / H[-1]
        b = 0.24
        rk = [M["pembe"], M["mavi"], M["sari"], M["beyaz"]]
        par = []
        for kat in range(4):
            for i in range(-2 + kat % 2, 3 - kat % 2):
                if kat < 2 and i == 0 and kat % 2 == 0:
                    pass
                par.append((kutu("B", (b * 0.97, b * 0.97, b * 0.97), (i * b, y0, z0 + b * (kat + 0.5)), rk[(kat + i) % 4], 0.018), "BOX"))
        for sg in (-1, 1):
            for kat in range(4):
                par.append((silindir(0.17, 0.27, (sg * 0.66, y0, z0 + 0.27 * (kat + 0.5)), (0, 0, 0), rk[(kat + (sg > 0)) % 4], 40), "CYLINDER"))
            par.append((silindir(0.22, 0.34, (sg * 0.66, y0, z0 + 0.27 * 4 + 0.17), (0, 0, 0), M["kirmizi"], 40, 0.01), "CONVEX_HULL"))
        par.append((silindir(0.16, 0.26, (0, y0, z0 + 4 * b + 0.13), (0, 0, 0), M["kirmizi"], 40, 0.01), "CONVEX_HULL"))
        zem = duz((40, 40, 1), (0, y0, z0 - 0.5), M["cim0"])
        kab = top(0.5, (0, 0, 0), M["sari"])
        bpy.ops.rigidbody.world_add()
        rw = sc.rigidbody_world
        rw.substeps_per_frame, rw.solver_iterations = 20, 30
        ol = (KTC / SON) * FPS                          # ekrandaki 1 sn = ol fiziksel sn
        sc.gravity = (0, 0, -F.G / H[-1] * ol ** 2)

        def kati(o, tip, sekil, kutle=1.0):
            bpy.context.view_layer.objects.active = o
            for q in bpy.context.selected_objects:
                q.select_set(False)
            o.select_set(True)
            bpy.ops.rigidbody.object_add(type=tip)
            r = o.rigid_body
            r.collision_shape, r.mass, r.friction, r.restitution = sekil, kutle, 0.5, 0.25
            r.use_margin, r.collision_margin = True, 0.002
            return r
        for o, sek in par:
            kati(o, "ACTIVE", sek, 0.5)
            o.rigid_body.use_deactivation, o.rigid_body.use_start_deactivated = True, True
        kati(zem, "PASSIVE", "BOX")
        kati(kab, "PASSIVE", "SPHERE").kinematic = True
        bas = DORUK - 6
        for k in range(bas, KARE + 1):
            kab.location = yer(konum(k)[-1], H[-1]) / H[-1]
            kab.keyframe_insert("location", frame=k - bas + 1)
        from ziplama_yuzde import sabitle
        sabitle(kab, "LINEAR")
        sc.frame_start, sc.frame_end = 1, KARE - bas + 1
        rw.point_cache.frame_start, rw.point_cache.frame_end = 1, KARE - bas + 1
        yolu = [[] for _ in par]
        for f in range(1, KARE - bas + 2):
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            for i, (o, _) in enumerate(par):
                yolu[i].append(o.evaluated_get(dg).matrix_world.copy())
        self.kale_oyn = np.mean([(yolu[i][-1].translation - yolu[i][0].translation).length for i in range(len(par))])
        self.kale_erken = max((yolu[i][4].translation - yolu[i][0].translation).length for i in range(len(par)))
        mesler = []
        for o, _ in par:
            dg = bpy.context.evaluated_depsgraph_get()
            m = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            mesler.append(m)
        bpy.ops.rigidbody.world_remove()
        for o in [q for q, _ in par] + [zem, kab]:
            bpy.data.objects.remove(o)
        for i, m in enumerate(mesler):
            def kon(k, i=i):
                T = yolu[i][min(max(k - bas, 0), len(yolu[i]) - 1)]
                return np.array(T.translation) * H[-1], H[-1], T.to_3x3().normalized()
            self.ekle(f"Kale{i}", m, kon)
        # konfeti
        rng = random.Random(4)
        c = [kutu("K", (0.05, 0.05, 0.012), (0, 0, 0), q, 0.003) for q in rk + [M["kirmizi"], M["oluk0"]]]
        c = [birlestir("Konfeti", [q]) for q in c]
        for q in range(80):
            a, h, dn = rng.uniform(0, 6.283), rng.uniform(1.2, 4.0), [rng.uniform(-11, 11) for _ in range(3)]

            def ucus(k, a=a, h=h, dn=dn):
                d = (k - DORUK) / FPS
                if d <= 0:
                    return None
                p = np.array([(0.3 + h * d) * math.cos(a), y0 + (0.3 + h * d) * math.sin(a) * 0.6, z0 + 0.9 + h * 1.3 * d - 4 * d * d])
                from mathutils import Euler
                return p * H[-1], H[-1], Euler([z * d for z in dn]).to_matrix()
            self.ekle("Konfeti", c[q % 6], ucus)

    def kamera(self):
        cv = bpy.data.cameras.new("Kamera")
        cv.sensor_fit, cv.sensor_height, cv.lens = "VERTICAL", 36, KAM_LENS
        cv.clip_start, cv.clip_end = 0.0005, 5000
        self.kam = self.ekle("Kamera", cv, None)
        self.sc.camera = self.kam
        l = bpy.data.lights.new("Gunes", "SUN")
        l.energy, l.angle, l.color = 4.6, 0.10, (1, 0.95, 0.88)
        self.ekle("Gunes", l, None).rotation_euler = Vector((-0.62, 0.45, -0.95)).to_track_quat("-Z", "Y").to_euler()

    def goz(self, n, k, s):
        """n. topun kameraya yakın gözbebeğinin görüntü uzayındaki yeri ve dış normali."""
        D = np.array(self.don(n, self.s[n]))
        d = D @ self.bebek[1]
        return (yer(self.s[n], H[n]) + d * H[n]) / s, d / np.linalg.norm(d)

    def kare(self, k):
        kk = k if k < KES else k - KARE
        self.s = konum(kk)
        s = math.exp(LOGS[max(kk, 0)])
        for o, fn in self.nes:
            r = fn(kk)
            o.hide_render = r is None
            if r is None:
                continue
            p, olc, D = r
            p = np.asarray(p) / s
            uz = float(np.linalg.norm(p))
            o.hide_render = bool((uz > 90 and olc / s > 3 and not o.name.startswith(("Duz", "Oluk", "Cim"))) or olc / s < 0.004 or olc / s > 400)
            o.matrix_world = Matrix.Translation(p) @ (D.to_4x4() if D is not None else Matrix.Identity(4)) @ Matrix.Scale(olc / s, 4)
        u = min(1.0, max(0.0, (kk - VUR[-1]) / 34))
        u = u * u * (3 - 2 * u)
        y, h = KAM_YER + SON_KAY[0] * u, KAM_HEDEF + SON_KAY[1] * u
        y, h = y + ORTA[0] * orta(kk), h + ORTA[1] * orta(kk)
        d = k - DORUK
        if 0 <= d:
            y = y + np.array([0, 0, 0.10 * math.cos(2.4 * d) * math.exp(-d / 2.5)])
        if d >= 4:                                      # göze dalış ve bezelyenin gözünden çıkış
            n = N - 1 if k < KES else 0
            w = (d - 4) / 6 if k < KES else (KARE - k) / (KARE - KES)
            w = min(1.0, max(0.0, w))
            w = w * w * (3 - 2 * w)
            g, nr = self.goz(n, kk, s)
            b = H[n] / s
            son, uz0 = g + nr * 0.022 * b, np.linalg.norm(y - g)
            uz = math.exp((1 - w) * math.log(uz0) + w * math.log(0.022 * b))
            yon = (1 - w) * (y - g) / uz0 + w * nr
            y = g + yon / np.linalg.norm(yon) * uz
            h = h + (g - h) * min(1.0, w * 1.8)
        if d >= 4 and k < KES:                          # dalışta merceğin önüne gelen bloklar çizilmez
            e = (g - y) / np.linalg.norm(g - y)
            for o, _ in self.nes:
                if o.name.startswith(("Kale", "Konfeti")) and not o.hide_render:
                    q = np.array(o.matrix_world.translation) - y
                    a = float(q @ e)
                    if -0.5 < a < np.linalg.norm(g - y) + 0.2 and np.linalg.norm(q - a * e) < 0.30 + 0.14 * max(a, 0):
                        o.hide_render = True
        self.kam.location = y
        self.kam.rotation_euler = Vector(h - y).to_track_quat("-Z", "Y").to_euler()


SON_KAY = (np.array([0.0, -1.2, -0.2]), np.array([0.0, -1.2, -0.35]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/bezelye")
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
    print(f"[denetim] kale: ortalama savrulma {S.kale_oyn:.2f} çap, çarpmadan önce {S.kale_erken:.4f}")
    assert S.kale_oyn > 0.3 and S.kale_erken < 0.02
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
