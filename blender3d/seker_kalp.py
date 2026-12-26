"""
3D Shorts: "Kalbi Kaç Şeker Doldurur?" (E4: dolma) - iki borudan akan şekerler kalbi renk renk doldurur, sayaç artar.

Renk sırası bırakılma sırasıdır; kat kat gökkuşağı elle dizilmedi, yığılmadan çıkar. İki ağız da tıkanınca kalp
doludur: bir kez atar ve bütün şekerler kameraya fırlar (doruk), boş kalpte ilk şeker yeniden düşer (döngü).

Fizik (x-z düzlemi, tek sıra): yay-sönümleyici temaslı ayrık eleman yöntemi, Coulomb sürtünmesi ve dönme.
Şeker sayısı elle yazılmadı: ağızda yer kalmayınca akış durur. Son fırlama sahne efektidir, benzetim değildir.

Kullanım:
    python3 blender3d/seker_kalp.py --cikti cikti/kalp --onizleme --kareler 1,40,100
    python3 blender3d/seker_kalp.py --cikti cikti/kalp --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/kalp --video videolar/3d-31-seker-kalp.mp4 --yazi-y 0.06 --yazi "HOW MANY FILL IT?"
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from kac_derece import dokulu  # noqa: E402
from ziplama_yuzde import kutu, sabitle, tup  # noqa: E402

FPS = 30
G = 24.0
R = 0.125                    # şeker yarıçapı
OLCEK = 0.142                # kalp eğrisinin ölçeği
AGIZ = 0.24                  # ağzın yarı genişliği
KN = 1.2e5
MU = 0.05                    # cilalı şeker: az sürtünme
DT = 1 / 8000
MAX_N = 420
SURE_MAX = 22.0
F0 = 11                      # videonun ilk karesi = benzetimin 11. karesi (ilk şeker havada)
SON = 15                     # fırlamadan sonraki kare sayısı
IZ = 0.012                   # uzaklık ızgarasının aralığı


def kalp(t):
    return np.array([16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t) + 2.5]) * OLCEK


_t = np.linspace(0, math.pi, 4001)
_e = kalp(_t)
TUP_X = float(_e[0][np.argmax(_e[1])])
Z_AGIZ = float(_e[1].max())
TUP_Z = Z_AGIZ + 1.15        # şekerin göründüğü yükseklik (borunun içi)
_acik = np.abs(_e[0] - TUP_X) < AGIZ
_acik &= _e[1] > 0
_i0, _i1 = np.where(_acik)[0][[0, -1]]
IC_YOL = _e[:, :_i0]         # çentikten ağzın iç kenarına
DIS_YOL = _e[:, _i1 + 1:]    # ağzın dış kenarından uca


def izgara():
    """Sağ yarının duvarlarına (kalp + boru) en yakın uzaklık; sol yarı aynadır."""
    yollar = [np.c_[IC_YOL, [IC_YOL[0, -1], TUP_Z + 1]], np.c_[[DIS_YOL[0, 0], TUP_Z + 1], DIS_YOL]]
    A, B = [], []
    for y in yollar:
        ad = np.r_[0:y.shape[1]:15, y.shape[1] - 2, y.shape[1] - 1]
        ad = np.unique(np.r_[ad, 0, 1])
        A.append(y[:, ad[:-1]])
        B.append(y[:, ad[1:]])
    A, B = np.hstack(A), np.hstack(B)
    x = np.arange(-1.0, 2.9, IZ)
    z = np.arange(-2.9, TUP_Z + 0.6, IZ)
    gx, gz = np.meshgrid(x, z, indexing="ij")
    en = np.full(gx.shape, 9.0)
    for a, b in zip(A.T, B.T):
        e = b - a
        u = np.clip(((gx - a[0]) * e[0] + (gz - a[1]) * e[1]) / (e @ e + 1e-15), 0, 1)
        en = np.minimum(en, np.hypot(gx - a[0] - u * e[0], gz - a[1] - u * e[1]))
    return en


UZ = izgara()


@njit(cache=False)
def uzaklik(U, x, z):
    a, b = (x + 1.0) / IZ, (z + 2.9) / IZ
    i, j = int(a), int(b)
    if i < 0 or j < 0 or i >= U.shape[0] - 1 or j >= U.shape[1] - 1:
        return 9.0, 0.0, 0.0
    a, b = a - i, b - j
    p, q, r, s = U[i, j], U[i + 1, j], U[i, j + 1], U[i + 1, j + 1]
    return ((1 - b) * ((1 - a) * p + a * q) + b * ((1 - a) * r + a * s),
            ((1 - b) * (q - p) + b * (s - r)) / IZ, ((1 - a) * (r - p) + a * (s - q)) / IZ)


@njit(cache=False)
def benzet(U, sapma, sure):
    n = len(sapma)
    bx, bz = np.zeros(n), np.full(n, 99.0)
    bvx, bvz, bw, ba = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    degme = np.full(n, -1.0)
    bitti = np.zeros(2)
    adim, her = int(round(sure / DT)), int(round(1 / FPS / DT))
    B = np.full((adim // her + 1, n, 3), 99.0)
    m, siradaki = 0, 0.0
    cb = 2 * 0.30 * math.sqrt(KN * 0.5)
    komsu = np.zeros((n, 24), np.int64)
    ks = np.zeros(n, np.int64)
    for q in range(adim + 1):
        t = q * DT
        if q % her == 0:
            f = q // her
            B[f, :m, 0], B[f, :m, 1], B[f, :m, 2] = bx[:m], bz[:m], ba[:m]
        if t >= siradaki and m < n and bitti.min() == 0:
            y = m % 2
            if bitti[y]:
                y = 1 - y
            sg = 1.0 if y == 0 else -1.0
            dolu = az = False
            for i in range(m):
                if bx[i] * sg > 0 and bz[i] > Z_AGIZ - 0.9 * R and t - degme[i] > 0.12 and degme[i] >= 0:
                    dolu = True
                if bz[i] > Z_AGIZ - 5 * R and t - degme[i] > 0.5 and degme[i] >= 0:
                    az = True               # ağza yaklaştı: şekerler tek tek gelir
            if dolu:
                bitti[y] = t
            else:
                bx[m], bz[m] = sg * (TUP_X + sapma[m] * 0.04), TUP_Z
                bvx[m], bvz[m] = sapma[m] * 0.5, -3.2
                m += 1
                siradaki = t + (0.24 if az else max(0.050, 0.28 * 0.958 ** m))
        if q % 40 == 0:                       # komşu listesi
            for i in range(m):
                ks[i] = 0
                for k in range(i):
                    if abs(bx[i] - bx[k]) < 2 * R + 0.10 and abs(bz[i] - bz[k]) < 2 * R + 0.10 and ks[i] < 24:
                        komsu[i, ks[i]] = k
                        ks[i] += 1
        fx, fz, mo = np.zeros(m), np.full(m, -G), np.zeros(m)
        for i in range(m):
            for sg in (1.0, -1.0):
                d, dx, dz = uzaklik(U, sg * bx[i], bz[i])
                if d < R:
                    L = math.sqrt(dx * dx + dz * dz) + 1e-12
                    dx, dz = sg * dx / L, dz / L
                    Fn = max(0.0, KN * (R - d) - cb * (bvx[i] * dx + bvz[i] * dz))
                    vt = bvx[i] * dz - bvz[i] * dx + bw[i] * R
                    Ft = -max(-MU * Fn, min(MU * Fn, 12.0 * vt))
                    fx[i] += Fn * dx + Ft * dz
                    fz[i] += Fn * dz - Ft * dx
                    mo[i] += Ft * R
                    if degme[i] < 0 and bz[i] < Z_AGIZ - R:
                        degme[i] = t
            for a in range(ks[i]):
                k = komsu[i, a]
                dx, dz = bx[i] - bx[k], bz[i] - bz[k]
                d2 = dx * dx + dz * dz
                if d2 >= 4 * R * R or d2 < 1e-12:
                    continue
                d = math.sqrt(d2)
                dx, dz = dx / d, dz / d
                vx, vz = bvx[i] - bvx[k], bvz[i] - bvz[k]
                Fn = max(0.0, KN * (2 * R - d) - cb * (vx * dx + vz * dz))
                vt = vx * dz - vz * dx + (bw[i] + bw[k]) * R
                Ft = -max(-MU * Fn, min(MU * Fn, 12.0 * vt))
                px, pz = Fn * dx + Ft * dz, Fn * dz - Ft * dx
                fx[i] += px
                fz[i] += pz
                fx[k] -= px
                fz[k] -= pz
                mo[i] += Ft * R
                mo[k] += Ft * R
                if degme[i] < 0:
                    degme[i] = t
        for i in range(m):
            bvx[i] += (fx[i] - 0.25 * bvx[i]) * DT
            bvz[i] += (fz[i] - 0.25 * bvz[i]) * DT
            bw[i] += mo[i] / (0.4 * R * R) * DT - 0.8 * bw[i] * DT
            bx[i] += bvx[i] * DT
            bz[i] += bvz[i] * DT
            ba[i] += bw[i] * DT
        if bitti.min() > 0 and t > bitti.max() + 1.0:
            break
    return B, degme, m, bitti


_r = random.Random(31)
B, DEGME, ADET, BITTI = benzet(UZ, np.array([_r.uniform(-1, 1) for _ in range(MAX_N)]), SURE_MAX)
K_DORUK = math.ceil(DEGME[:ADET].max() * FPS) - F0 + 5      # son şeker de oturdu, kalp bir kez attı: fırlama
KARE = K_DORUK + SON
SURE = KARE / FPS
_K_DEG = np.sort(np.maximum(0, np.round(DEGME[:ADET] * FPS) - F0))


def sayac(k):
    return max(1, int(np.searchsorted(_K_DEG, k, "right")))


KAM_YER = (0.0, -14.4, 0.55)
_rf = random.Random(7)
_hiz = [(_rf.uniform(-2.5, 2.5), -14.4 / _rf.uniform(0.16, 0.40), _rf.uniform(-1.5, 3.0), _rf.uniform(-14, 14)) for _ in range(MAX_N)]


def seker(k, i):
    """(x, y, z, açı): fırlamadan sonra kameranın yanından geçer; None: görünmez."""
    f = k + F0
    if k <= K_DORUK:
        x, z, a = B[f, i]
        return None if z > 50 else (x, 0.0, z, a)
    x, z, a = B[K_DORUK + F0, i]
    d = (k - K_DORUK) / FPS
    vx, vy, vz, w = _hiz[i]
    y = vy * d
    return None if y < KAM_YER[1] - 0.6 else (x * (1 + 1.2 * d) + vx * d, y, z + vz * d, a + w * d)


def denetle():
    assert BITTI.min() > 0 and ADET < MAX_N, ("kalp dolmadı", ADET, BITTI)
    en = 0.0
    for k in range(0, K_DORUK + 1):
        p = B[k + F0, :ADET, :2]
        p = p[p[:, 1] < 50]
        if len(p) > 1:
            d = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) + 9 * np.eye(len(p))
            en = max(en, 2 * R - d.min())
        for x, z in p:
            u = min(uzaklik(UZ, x, z)[0], uzaklik(UZ, -x, z)[0])
            assert u > 0.75 * R, (k, x, z, u)
    assert en < 0.35 * R, f"iç içe geçme {en / R:.2f} R"
    son = B[K_DORUK + F0, :ADET]
    alan = 2 * np.trapezoid(_e[0], -_e[1])
    doluluk = ADET * math.pi * R * R / alan
    assert doluluk > 0.74, doluluk
    assert son[:, 1].max() < Z_AGIZ + 3 * R
    assert all(seker(KARE, i) is None for i in range(ADET)), "fırlayan şeker döngü başında hâlâ görünüyor"
    assert 13.0 <= SURE <= 25.0, SURE
    assert 0.30 <= SURE - K_DORUK / FPS <= 0.65
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    print(f"[denetim] {ADET} şeker, doluluk {doluluk:.2f}, {KARE} kare, doruk {K_DORUK / FPS:.2f}/{SURE:.2f} sn,",
          f"ağızlar {BITTI.round(2)}, sessizlik {ara} kare, iç içe {en / R:.2f} R")


def olaylar():
    o, son = [{"kare": 0, "tur": "tik", "nota": 523.25, "guc": 0.8}], -9
    gam = [0, 2, 4, 7, 9]
    for n, k in enumerate(_K_DEG):
        k = int(k)
        if k - son < 2:
            continue
        son = k
        a = n * 12 // ADET
        o.append({"kare": k, "tur": "cam_tik" if n % 2 else "tik", "nota": 261.6 * 2 ** ((gam[(a + n) % 5] + 12 * ((a + n % 5) // 5)) / 12),
                  "guc": 1.3 if n < 15 else 0.8})
    for oran, nota in ((1 / 6, 523.25), (2 / 6, 587.33), (3 / 6, 659.25), (4 / 6, 783.99), (5 / 6, 880.0)):
        o.append({"kare": int(_K_DEG[int(oran * ADET)]), "tur": "cam", "nota": nota, "uzunluk": 0.5})
    o += [{"kare": K_DORUK - 4, "tur": "jole", "nota": 130.8}, {"kare": K_DORUK, "tur": "final"}, {"kare": K_DORUK, "tur": "bonk"},
          {"kare": K_DORUK, "tur": "firlat"}]
    return sorted(o, key=lambda a: a["kare"])


def atis(k):
    """Kalbin büyüklüğü: dolunca bir kez kasılır, fırlamada şişer ve söner."""
    d = k - K_DORUK
    if d < -5:
        return 1.0
    if d <= 0:
        return 1 - 0.035 * math.sin(math.pi * (d + 5) / 5)
    return 1 + 0.10 * math.sin(math.pi * min(1, d / (SON - 2))) * math.exp(-d / 9)


def sahne_kur(carpan, ornek):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.3
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.35, 0.60, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    sc.world = w

    def bagla(o):
        sc.collection.objects.link(o)
        return o

    # arka duvar: pembe, küçük kabartma kalpler
    duvar = malzeme("Duvar", (0.62, 0.035, 0.16), rough=0.75, coat=0.0)
    kabart = malzeme("Kabartma", (0.78, 0.07, 0.24), rough=0.5, coat=0.3)
    kutu("Arka", (16, 0.2, 24), (0, 1.35, 0), duvar)

    def levha(ad, olcek, der, mat, pah):
        p = [tuple(kalp(a) * olcek) for a in np.linspace(0, 2 * math.pi, 140, endpoint=False)]
        n = len(p)
        v = [(x, -der / 2, z) for x, z in p] + [(x, der / 2, z) for x, z in p]
        f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[k, k + n, (k + 1) % n + n, (k + 1) % n] for k in range(n)]
        m = bpy.data.meshes.new(ad)
        m.from_pydata(v, [], f)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(m)
        o = bagla(bpy.data.objects.new(ad, m))
        o.data.materials.append(mat)
        if pah:
            b = o.modifiers.new("Pah", "BEVEL")
            b.width, b.segments, b.limit_method, b.angle_limit = pah, 3, "ANGLE", math.radians(40)
        return o
    ilk = levha("Kucuk", 0.13, 0.16, kabart, 0.02)
    ilk.location = (0, 1.24, -90)
    for a in range(-5, 6):
        for b in range(-9, 10):
            o = bagla(ilk.copy())
            o.location = (a * 1.05 + (b % 2) * 0.525, 1.24, b * 0.80 + 0.2)

    # kalp: koyu iç, altın çerçeve; atış için tek taşıyıcıya bağlı
    tasiyici = bagla(bpy.data.objects.new("Tasiyici", None))
    ic = levha("Ic", 1.045, 0.1, malzeme("Ic", (0.035, 0.006, 0.055), rough=0.35, coat=0.5), 0)
    ic.location = (0, 0.42, 0)
    ic.parent = tasiyici
    altin = malzeme("Altin", (1.0, 0.86, 0.80), rough=0.18, coat=1.0)
    KAL = 0.115
    for sg in (1, -1):
        for ad, yol, der in (("IcYol", IC_YOL, 1), ("DisYol", DIS_YOL, 1)):
            c = bpy.data.curves.new(ad, "CURVE")
            c.dimensions = "3D"
            c.bevel_depth, c.bevel_resolution, c.use_fill_caps = KAL, 8, True
            s = c.splines.new("POLY")
            ad_ = np.unique(np.r_[0:yol.shape[1]:20, yol.shape[1] - 1])
            tg = np.gradient(yol, axis=1)
            nr = np.array([-tg[1], tg[0]]) / (np.hypot(*tg) + 1e-12)      # dışa doğru
            q = (yol + nr * KAL)[:, ad_]
            s.points.add(len(ad_) - 1)
            for p, x, z in zip(s.points, *q):
                p.co = (sg * x, 0, z, 1)
            o = bagla(bpy.data.objects.new(ad, c))
            o.scale = (1, 2.6, 1)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=KAL * 1.02, segments=32, ring_count=16)      # yuvarlak uçlar (çentik ve sivri uç)
            bpy.ops.object.shade_smooth()
            uc = bpy.context.active_object
            q0 = q[:, 0] if ad == "IcYol" else q[:, -1]
            uc.location, uc.scale = (sg * q0[0], 0, q0[1]), (1, 2.6, 1)
            uc.data.materials.append(altin)
            uc.parent = tasiyici
            c.materials.append(altin)
            o.parent = tasiyici
    for k in list(range(0, KARE + 1, 200)) + list(range(K_DORUK - 6, KARE + 1)):
        b = atis(k) if k < KARE else 1.0
        tasiyici.scale = (b,) * 3
        tasiyici.keyframe_insert("scale", frame=k + 1)
    sabitle(tasiyici, "LINEAR")

    # borular
    boru = malzeme("Boru", (0.02, 0.55, 0.78), rough=0.18, coat=1.0)
    for sg in (-1, 1):
        x = sg * (IC_YOL[0, -1] + DIS_YOL[0, 0]) / 2
        tup("Tup", AGIZ + 0.02, AGIZ + 0.12, 4.0, boru).location = (x, 0, Z_AGIZ + 0.12)
        tup("TupAgiz", AGIZ + 0.03, AGIZ + 0.20, 0.2, boru).location = (x, 0, Z_AGIZ + 0.04)

    # şekerler: bırakılma sırasına göre kat kat gökkuşağı
    renk = [(0.95, 0.02, 0.05), (1.0, 0.30, 0.0), (1.0, 0.72, 0.02), (0.08, 0.70, 0.08), (0.0, 0.42, 0.95), (0.36, 0.08, 0.90), (1.0, 0.12, 0.50)]
    mats = []
    for j, c in enumerate(renk):
        m = dokulu(f"Seker{j}", c, tuple(0.45 + 0.55 * q for q in c), 3.2, 0.10, 0.0, dalga=True)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Coat Weight"].default_value = 1.0
        for l in list(b.inputs["Normal"].links):
            m.node_tree.links.remove(l)
        r = next(n for n in m.node_tree.nodes if n.type == "VALTORGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.74, 0.82
        mats.append(m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=32, ring_count=16, location=(0, 0, -90))
    bpy.ops.object.shade_smooth()
    kure = bpy.context.active_object
    ag = []
    for m in mats:
        me = kure.data.copy()
        me.materials.append(m)
        ag.append(me)
    from mathutils import Euler, Quaternion, Vector
    rng = random.Random(5)
    for i in range(ADET):
        kare = [(k, seker(k, i)) for k in range(KARE + 1)]
        kare = [(k, p) for k, p in kare if p]
        o = bagla(bpy.data.objects.new(f"S{i}", ag[min(6, i * 7 // ADET)]))
        o.rotation_mode = "QUATERNION"
        kok = Euler((rng.uniform(0, 6), 0, rng.uniform(0, 6))).to_quaternion()
        for q, g in ((-60, kare[0][0] > 0), (kare[0][0] + 1, False), (kare[-1][0] + 2, True)):
            o.hide_render = g
            o.keyframe_insert("hide_render", frame=q)
        for k, (x, y, z, a) in kare:
            o.location = (x, y, z)
            o.rotation_quaternion = Quaternion((0, 1, 0), -a) @ kok
            o.keyframe_insert("location", frame=k + 1)
            o.keyframe_insert("rotation_quaternion", frame=k + 1)
        sabitle(o, "LINEAR")
        if i == 0:                                              # döngünün başı: ilk şeker yeniden düşer
            y = bagla(o.copy())
            y.animation_data_clear()
            for k in range(KARE - F0, KARE + 1):
                x, z, _ = B[F0 - (KARE - k), 0]
                y.location = (x, 0, z if z < 50 else TUP_Z + 0.3)
                y.rotation_quaternion = kok
                y.keyframe_insert("location", frame=k + 1)
            sabitle(y, "LINEAR")
            for q, g in ((-60, True), (KARE - F0 + 1, False)):
                y.hide_render = g
                y.keyframe_insert("hide_render", frame=q)

    # sayaç
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    sm = malzeme("Sayac", (1.0, 0.95, 0.90), rough=0.4, coat=0.0, emis=0.75)

    def yazi(n, k0, k1):
        c = bpy.data.curves.new(f"Y{n}", "FONT")
        c.body, c.font, c.size, c.extrude, c.bevel_depth = str(n), font, 1.55, 0.07, 0.01
        c.align_x, c.align_y = "CENTER", "CENTER"
        o = bagla(bpy.data.objects.new(f"Y{n}", c))
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (0, 0.7, SAYAC_Z)
        c.materials.append(sm)
        for f, g in ((-60, True), (k0 + 1, False), (k1 + 1, True)):
            o.hide_render = g
            o.keyframe_insert("hide_render", frame=f)
    k0, bas1 = 0, KARE - 4                                      # son karelerde sayaç yeni tura döner
    for k in range(1, bas1 + 1):
        if k == bas1 or sayac(k) != sayac(k0):
            yazi(sayac(k0), k0, k)
            k0 = k
    yazi(1, bas1, KARE + 5)

    # ışık ve kamera
    hedef = bagla(bpy.data.objects.new("Hedef", None))
    hedef.location = (0, 0, 0.35)

    def bak(o):
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    for ad, yer, enerji, boyut, r in (("Anahtar", (-4.5, -7, 6.5), 1250, 3.0, (1, 0.97, 0.92)), ("Dolgu", (5, -7, -2), 500, 4, (1.0, 0.85, 0.95))):
        l = bpy.data.lights.new(ad, "AREA")
        l.energy, l.size, l.color = enerji, boyut, r
        o = bagla(bpy.data.objects.new(ad, l))
        o.location = yer
        bak(o)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 54
    cam.clip_start = 0.05
    co = bagla(bpy.data.objects.new("Kamera", cam))
    co.location = KAM_YER
    bak(co)
    sc.camera = co
    return sc


SAYAC_Z = -2.95


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/kalp")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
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
    sc = sahne_kur(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    kareler = [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1)
    for k in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.render.use_motion_blur = k > K_DORUK - 1      # yavaş karelerde etkisi görünmez, süreyi ikiye katlar
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
