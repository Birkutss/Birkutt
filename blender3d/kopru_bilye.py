"""
3D Shorts: "Köprüyü Kaç Bilye Çökertir?" (E4: dolma + tırmanan yük) - halat köprüye bilye yağar, sayaç artar.

Bilyeler biriktikçe köprü sarkar, tahtalar gerildikçe kırmızıya döner. En gergin bağ dayanımını aşınca kopar ve
hepsi aşağı boşalır (doruk). Kopma karesi ve bilye sayısı elle yazılmadı: bağdaki gerilimden okunuyor.

Fizik (x-z düzlemi, tek sıra bilye): köprü = esnek bağlı düğüm zinciri; bilye-bilye, bilye-tahta, bilye-kule
temasları. Yay-sönümleyici temaslı ayrık eleman yöntemi (DEM), Coulomb sürtünmesi ve dönme; gerilim bağ kuvvetidir, 60 ms süzülür.

Kullanım:
    python3 blender3d/kopru_bilye.py --cikti cikti/kopru --onizleme --kareler 1,40,100
    python3 blender3d/kopru_bilye.py --cikti cikti/kopru --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/kopru --video videolar/3d-29-kopru-bilye.mp4 --yazi-y 0.06 --yazi "HOW MANY MARBLES\\nBREAK THE BRIDGE?"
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
from kac_kose import prizma  # noqa: E402
from ziplama_yuzde import kutu, sabitle, tup  # noqa: E402

FPS = 30
G = 24.0
R = 0.205                    # bilye yarıçapı
W = 2.30                     # kulelerin iç yüzü (köprünün yarı açıklığı)
NT = 14                      # tahta sayısı
KALIN = 0.07                 # tahtanın yarı kalınlığı
UZAMA = 1.035                # halat boyu / açıklık
MT = 1.6                     # düğüm kütlesi (bilye = 1)
KH = 2.6e4                   # bağ sertliği (kuvvet / uzama)
KN = 1.2e5                   # temas sertliği
MU = 0.25                    # sürtünme
DAYANIM = 2200.0             # kopma gerilimi (bilye kütlesi x birim/sn²)
TUP_X, TUP_Z = 1.25, 5.3     # bilye tüpünün ağzı
DT = 1 / 12000
MAX_N = 160
SURE_MAX = 17.0
F0 = 10                      # videonun ilk karesi = benzetimin 10. karesi (ilk bilye havada)
KAT = 11.8                   # sahne düşeyde bu aralıkla tekrarlar: kamera bir üst kata çıkınca döngü kapanır


def birakma():
    """Bilyelerin bırakılma anları: tek tek başlar, giderek sıklaşır."""
    t, liste = 0.0, []
    while len(liste) < MAX_N:
        liste.append(t)
        t += max(0.080, 0.48 * 0.93 ** len(liste))
    return np.array(liste)


@njit(cache=False)
def benzet(birak, sapma, dayanim, sure):
    n = len(birak)
    nd = NT + 1
    L0 = 2 * W * UZAMA / NT
    kx = np.linspace(-W, W, nd)
    kz = -0.45 * (1 - (kx / W) ** 2)
    kvx, kvz = np.zeros(nd), np.zeros(nd)
    bx, bz = np.zeros(n), np.full(n, 99.0)
    bvx, bvz, bw, ba = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    durum = np.zeros(n)                     # 0: tüpte, 1: serbest
    degme = np.full(n, -1.0)                # köprüye/yığına ilk değme anı
    ger = np.zeros(NT)
    kopuk, t_kop = -1, -1.0
    on = int(4 / DT)                        # köprü boşken dengeye oturur
    adim = int(round(sure / DT))
    her = int(round(1 / FPS / DT))
    B = np.full((adim // her + 1, n, 3), 99.0)
    K = np.zeros((adim // her + 1, nd, 2))
    GE = np.zeros((adim // her + 1, NT))
    say = np.zeros(adim // her + 1)
    cb = 2 * 0.35 * math.sqrt(KN * 0.5)
    ck = 2 * 0.10 * math.sqrt(KH * MT)
    for q in range(-on, adim + 1):
        t = q * DT
        if q >= 0:
            if q % her == 0:
                f = q // her
                B[f, :, 0], B[f, :, 1], B[f, :, 2] = bx, bz, ba
                K[f, :, 0], K[f, :, 1] = kx, kz
                GE[f] = ger
                say[f] = (degme >= 0).sum()
            for i in range(n):
                if durum[i] == 0 and birak[i] <= t and (kopuk < 0 or birak[i] < t_kop):
                    durum[i] = 1
                    bx[i], bz[i] = TUP_X + sapma[i] * 0.05, TUP_Z
                    bvx[i], bvz[i] = sapma[i] * 1.6 - 1.1, -6.0
        fx, fz, mo = np.zeros(n), np.full(n, -G), np.zeros(n)
        gx, gz = np.zeros(nd), np.full(nd, -G * MT)
        sur = 3.0 if q < 0 else 0.25
        for j in range(nd):
            gx[j] -= sur * MT * kvx[j]
            gz[j] -= sur * MT * kvz[j]
        # halat bağları: yalnızca çekme
        for j in range(NT):
            if j == kopuk:
                ger[j] = 0
                continue
            dx, dz = kx[j + 1] - kx[j], kz[j + 1] - kz[j]
            L = math.sqrt(dx * dx + dz * dz)
            dx, dz = dx / L, dz / L
            F = 0.0
            if L > L0:
                F = max(0.0, KH * (L - L0) + ck * ((kvx[j + 1] - kvx[j]) * dx + (kvz[j + 1] - kvz[j]) * dz))
                gx[j] += F * dx
                gz[j] += F * dz
                gx[j + 1] -= F * dx
                gz[j + 1] -= F * dz
            ger[j] += (F - ger[j]) * DT / 0.06
        for i in range(n):
            if not durum[i]:
                continue
            # bilye - tahta
            for j in range(NT):
                x0, z0 = kx[j], kz[j]
                if abs(bx[i] - x0) > 0.9 or abs(bz[i] - z0) > 0.9:
                    continue
                ex, ez = kx[j + 1] - x0, kz[j + 1] - z0
                u = min(1.0, max(0.0, ((bx[i] - x0) * ex + (bz[i] - z0) * ez) / (ex * ex + ez * ez)))
                dx, dz = bx[i] - x0 - u * ex, bz[i] - z0 - u * ez
                d = math.sqrt(dx * dx + dz * dz)
                if d < R + KALIN and d > 1e-9:
                    dx, dz = dx / d, dz / d
                    vx = bvx[i] - (1 - u) * kvx[j] - u * kvx[j + 1]
                    vz = bvz[i] - (1 - u) * kvz[j] - u * kvz[j + 1]
                    Fn = max(0.0, KN * (R + KALIN - d) - cb * (vx * dx + vz * dz))
                    vt = vx * dz - vz * dx + bw[i] * R
                    Ft = -max(-MU * Fn, min(MU * Fn, 12.0 * vt))
                    px, pz = Fn * dx + Ft * dz, Fn * dz - Ft * dx
                    fx[i] += px
                    fz[i] += pz
                    mo[i] += Ft * R
                    gx[j] -= (1 - u) * px
                    gz[j] -= (1 - u) * pz
                    gx[j + 1] -= u * px
                    gz[j + 1] -= u * pz
                    if degme[i] < 0:
                        degme[i] = t
            # kuleler
            d = abs(bx[i]) - (W - R)
            if d > 0:
                sg = 1.0 if bx[i] > 0 else -1.0
                Fn = max(0.0, KN * d + cb * bvx[i] * sg)
                fx[i] -= Fn * sg
                fz[i] -= max(-0.1 * Fn, min(0.1 * Fn, 12.0 * bvz[i]))
            # bilye - bilye
            for k in range(i):
                if not durum[k]:
                    continue
                dx = bx[i] - bx[k]
                if abs(dx) >= 2 * R:
                    continue
                dz = bz[i] - bz[k]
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
                if degme[i] < 0 and degme[k] >= 0:
                    degme[i] = t
        for j in range(1, nd - 1):
            kvx[j] += gx[j] / MT * DT
            kvz[j] += gz[j] / MT * DT
            kx[j] += kvx[j] * DT
            kz[j] += kvz[j] * DT
        for i in range(n):
            if durum[i]:
                bvx[i] += fx[i] * DT
                bvz[i] += fz[i] * DT
                bw[i] += mo[i] / (0.4 * R * R) * DT - (0.6 * bw[i] * DT if degme[i] >= 0 else 0.0)
                bx[i] += bvx[i] * DT
                bz[i] += bvz[i] * DT
                ba[i] += bw[i] * DT
        if q >= 0 and kopuk < 0 and ger.max() > dayanim:
            kopuk, t_kop = int(np.argmax(ger)), t
    return B, K, GE, say, degme, kopuk, t_kop


_r = random.Random(29)
SIM = benzet(birakma(), np.array([_r.uniform(-1, 1) for _ in range(MAX_N)]), DAYANIM, SURE_MAX)
B, K, GE, SAY, DEGME, KOPUK, T_KOP = SIM
K_KOP = math.ceil(T_KOP * FPS) - F0       # kopma karesi (video)
KARE = K_KOP + 19
SURE = KARE / FPS
ADET = int((( DEGME >= 0) & (DEGME <= T_KOP)).sum())


def sayac(k):
    return min(ADET, int(SAY[k + F0]))


def kamera(k):
    """Kopmadan 9 kare sonra kamera bir üst kata (yeni köprüye) çıkar."""
    u = min(1.0, max(0.0, (k - K_KOP - 9) / (KARE - 1 - K_KOP - 9)))
    return KAT * u * u * (3 - 2 * u)


def denetle():
    assert KOPUK >= 0, "köprü kopmadı"
    en = 0.0
    for k in range(0, K_KOP - 1):
        f = k + F0
        i = np.where((DEGME >= 0) & (DEGME <= f / FPS))[0]
        p = B[f, i, :2]
        if len(i) > 1:
            d = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) + 9 * np.eye(len(i))
            en = max(en, 2 * R - d.min())
        zemin = np.interp(p[:, 0], K[f, :, 0], K[f, :, 1])
        assert (p[:, 1] > zemin + 0.5 * R).all(), f"kare {k}: bilye köprüden geçti"
        assert (np.abs(p[:, 0]) < W - R + 0.03).all(), (k, np.abs(p[:, 0]).max())
    assert en < 0.16 * R, f"iç içe geçme {en:.3f}"
    assert GE[:K_KOP + F0 - 1].max() <= DAYANIM
    tepe = max(B[K_KOP + F0 - 1, i, 1].max() for i in [np.where((DEGME >= 0) & (DEGME < T_KOP - 0.5))[0]])
    assert tepe + R < 4.7, tepe
    cikan = B[:K_KOP + F0, :, 1]
    assert cikan[cikan < 50].max() < TUP_Z + 0.02, "bilye tüpün üstüne fırladı"
    assert 15.0 <= SURE <= 25.0, SURE
    assert 0.30 <= SURE - K_KOP / FPS <= 0.65
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    print(f"[denetim] {ADET} bilyede koptu (bağ {KOPUK}), {KARE} kare, doruk {K_KOP / FPS:.2f}/{SURE:.2f} sn,",
          f"sessizlik {ara} kare, iç içe {en:.4f}, yığın tepesi {tepe:.2f}")


def olaylar():
    o, son = [{"kare": 0, "tur": "tik", "nota": 523.25, "guc": 0.8}], -9
    gam = [0, 2, 4, 7, 9]
    for n, t in enumerate(sorted(DEGME[(DEGME >= 0) & (DEGME <= T_KOP)])):
        k = min(KARE - 1, max(0, round(t * FPS) - F0))
        if k - son < 2:
            continue
        son = k
        a = n * 14 // ADET
        o.append({"kare": k, "tur": "cam_tik" if n % 3 == 2 else "tik", "nota": 261.6 * 2 ** ((gam[(a + n) % 5] + 12 * ((a + n % 5) // 5)) / 12),
                  "guc": 1.3 if n < 12 else 0.8})
    for n, nota in ((10, 523.25), (25, 587.33), (50, 659.25), (75, 783.99), (100, 880.0)):
        o.append({"kare": next(k for k in range(KARE) if sayac(k) >= n), "tur": "cam", "nota": nota, "uzunluk": 0.5})
    for oran in (0.62, 0.80, 0.95):         # halat gıcırtısı
        o.append({"kare": max(0, next(f for f in range(len(GE)) if GE[f].max() > oran * DAYANIM) - F0), "tur": "sikis"})
    o += [{"kare": K_KOP, "tur": "final"}, {"kare": K_KOP, "tur": "bonk"}, {"kare": K_KOP + 8, "tur": "firlat"}]
    return sorted(o, key=lambda a: a["kare"])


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
    sc.render.motion_blur_shutter = 0.35
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.10, 0.35, 0.30, 1)
    bg.inputs[1].default_value = 0.4
    sc.world = w

    def bagla(o):
        sc.collection.objects.link(o)
        return o

    # arka duvar: koyu yeşil baklava kabartma (KAT aralığıyla tekrarlar)
    duvar = [malzeme(f"Duvar{j}", c, rough=0.9, coat=0.0) for j, c in enumerate([(0.004, 0.055, 0.050), (0.006, 0.075, 0.065)])]
    kutu("Arka", (14, 0.2, 44), (0, 1.75, 6), duvar[0])
    h = KAT / 10
    ilk = [prizma(f"Baklava{j}", [(0, -0.47 * h), (0.47 * h, 0), (0, 0.47 * h), (-0.47 * h, 0)], 0.22, m, 0.05)
           for j, m in enumerate(duvar)]
    for o in ilk:
        o.location = (0, 0, -90)
    for a in range(-9, 10):
        for b in range(-10, 45):
            if (a + b) % 2 == 0:
                o = bagla(ilk[(b % 4) // 2].copy())
                o.location = (a * h / 2, 1.62, b * h / 2)

    # kuleler ve bantları
    kule = malzeme("Kule", (0.30, 0.10, 0.55), rough=0.4, coat=0.5)
    bant = malzeme("Bant", (1.0, 0.55, 0.05), rough=0.3, coat=0.8)
    for sg in (-1, 1):
        kutu("Kule", (2.0, 1.3, 44), (sg * (W + 1.0), 0, 6), kule, 0.06)
        ornek_b = kutu("Bant", (2.0, 1.42, 0.22), (sg * (W + 1.02), 0, -90), bant, 0.05)
        for b in range(-3, 10):
            bagla(ornek_b.copy()).location = (sg * (W + 1.02), 0, b * KAT / 5 - 1.75)

    # bilye tüpü (her katta)
    boru = malzeme("Boru", (0.0, 0.45, 0.80), rough=0.2, coat=1.0)
    for kat in (0, 1):
        tup(f"Tup{kat}", R + 0.09, R + 0.18, 3.1, boru).location = (TUP_X + 0.09, 0, TUP_Z + kat * KAT - 0.05)
        tup(f"TupAgiz{kat}", R + 0.12, R + 0.26, 0.2, boru).location = (TUP_X + 0.09, 0, TUP_Z + kat * KAT - 0.12)

    def anahtar(o, k, yer, don=None):
        o.location = yer
        o.keyframe_insert("location", frame=k + 1)
        if don is not None:
            o.rotation_euler = don
            o.keyframe_insert("rotation_euler", frame=k + 1)

    # köprü: tahtalar + ön/arka halat; gerildikçe kırmızı
    L0 = 2 * W * UZAMA / NT
    halat = malzeme("Halat", (0.95, 0.80, 0.50), rough=0.8, coat=0.0)
    for j in range(NT):
        m = malzeme(f"Tahta{j}", (0.85, 0.36, 0.07), rough=0.45, coat=0.4, emis=0.1)
        d = m.node_tree.nodes["Principled BSDF"].inputs
        u = max(0.0, (GE[F0, j] / DAYANIM - 0.25) / 0.75)       # üst kattaki yeni köprünün sabit rengi
        yeni = malzeme(f"TahtaYeni{j}", (0.85 + 0.15 * u, 0.36 * (1 - u), 0.07 * (1 - u)), rough=0.45, coat=0.4, emis=0.1 + 0.8 * u * u)
        parcalar = []
        for kat in (0, 1):
            t = kutu(f"T{kat}_{j}", (L0 * 0.86, 1.02, 2 * KALIN), (0, 0, 0), yeni if kat else m, 0.03)
            hs = []
            for y in (-0.44, 0.44):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=L0 * 1.06, vertices=16, location=(0, y, 0.06), rotation=(0, math.pi / 2, 0))
                c = bpy.context.active_object
                c.data.materials.append(halat)
                c.parent = t
                hs.append(c)
            parcalar.append(t)
        for k in range(KARE + 1):
            f = k + F0
            for kat, t in enumerate(parcalar):
                g = f if kat == 0 else max(0, F0 - (KARE - k))
                (x0, z0), (x1, z1) = K[g, j], K[g, j + 1]
                a = -math.atan2(z1 - z0, x1 - x0)
                xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
                if j == KOPUK and kat == 0 and k >= K_KOP:      # kopan tahta serbest uçta asılı kalır
                    ic = j if j > NT / 2 else j + 1
                    kom = j - 1 if j > NT / 2 else j + 1
                    dx, dz = K[g, kom + 1] - K[g, kom]
                    b = math.hypot(dx, dz)
                    sg = 1 if j > NT / 2 else -1
                    xm, zm = K[g, ic, 0] + sg * dx / b * L0 / 2, K[g, ic, 1] + sg * dz / b * L0 / 2
                    a = -math.atan2(dz, dx)
                if k and abs(a - t.rotation_euler.y) > math.pi:
                    a += 2 * math.pi * round((t.rotation_euler.y - a) / (2 * math.pi))
                anahtar(t, k, (xm, 0, zm + kat * KAT), (0, a, 0))
            if k % 3 == 0 or k >= K_KOP - 1:
                u = min(1.0, GE[min(f, K_KOP + F0 - 1), j] / DAYANIM)
                u = max(0.0, (u - 0.25) / 0.75)
                d["Base Color"].default_value = (0.85 + 0.15 * u, 0.36 * (1 - u), 0.07 * (1 - u), 1)
                d["Emission Color"].default_value = (1, 0.36 * (1 - u), 0.07 * (1 - u), 1)
                d["Emission Strength"].default_value = 0.1 + 0.8 * u * u
                for ad in ("Base Color", "Emission Color", "Emission Strength"):
                    d[ad].keyframe_insert("default_value", frame=k + 1)
        for t in parcalar:
            sabitle(t, "LINEAR")

    # bilyeler
    renk = [(1.0, 0.02, 0.08), (1.0, 0.50, 0.0), (0.05, 0.75, 0.12), (0.0, 0.30, 1.0), (1.0, 0.10, 0.55), (0.95, 0.95, 1.0)]
    mats = []
    for j, c in enumerate(renk):
        m = dokulu(f"Bilye{j}", c, tuple(0.35 + 0.65 * q for q in c), 2.2, 0.12, 0.0, dalga=True)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Coat Weight"].default_value = 1.0
        for l in list(b.inputs["Normal"].links):
            m.node_tree.links.remove(l)
        r = next(n for n in m.node_tree.nodes if n.type == "VALTORGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.72, 0.80
        mats.append(m)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=40, ring_count=20, location=(0, 0, -90))
    bpy.ops.object.shade_smooth()
    kure = bpy.context.active_object
    ag = []
    for m in mats:
        me = kure.data.copy()
        me.materials.append(m)
        ag.append(me)
    rng = random.Random(5)
    yon = [(rng.uniform(0, 6), rng.uniform(0, 6)) for _ in range(MAX_N)]
    from mathutils import Euler, Quaternion
    kok = [Euler((a, 0, b)).to_quaternion() for a, b in yon]
    for i in range(MAX_N):
        gor = [k for k in range(KARE + 1) if B[k + F0, i, 1] < 50]
        if not gor:
            continue
        o = bagla(bpy.data.objects.new(f"B{i}", ag[(i * 5 + i // 6) % 6]))
        o.rotation_mode = "QUATERNION"
        for q, g in ((-60, gor[0] > 0), (gor[0] + 1, False)):
            o.hide_render = g
            o.keyframe_insert("hide_render", frame=q)
        for k in gor:
            x, z, a = B[k + F0, i]
            o.location = (x, 0, max(z, -30))
            o.rotation_quaternion = Quaternion((0, 1, 0), -a) @ kok[i]
            o.keyframe_insert("location", frame=k + 1)
            o.keyframe_insert("rotation_quaternion", frame=k + 1)
        sabitle(o, "LINEAR")
    o = bagla(bpy.data.objects.new("B0ust", ag[0]))             # üst katın ilk bilyesi: döngünün başı
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = kok[0]
    for k in range(KARE - F0, KARE + 1):
        x, z, _ = B[F0 - (KARE - k), 0]
        anahtar(o, k, (x, 0, min(z, TUP_Z + 0.5) + KAT))
    sabitle(o, "LINEAR")

    # sayaç
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    sm = malzeme("Sayac", (1.0, 0.66, 0.03), rough=0.4, coat=0.0, emis=0.7)

    def yazi(n, kat, k0, k1):
        c = bpy.data.curves.new(f"S{n}_{kat}", "FONT")
        c.body, c.font, c.size, c.extrude, c.bevel_depth = str(n), font, 1.9, 0.08, 0.012
        c.align_x, c.align_y = "CENTER", "CENTER"
        o = bagla(bpy.data.objects.new(f"S{n}_{kat}", c))
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (-0.72, 1.3, 5.45 + kat * KAT)
        c.materials.append(sm)
        for f, g in ((-60, True), (k0 + 1, False), (k1 + 1, True)):
            o.hide_render = g
            o.keyframe_insert("hide_render", frame=f)
    k0 = 0
    for k in range(1, KARE + 1):
        if k == KARE or sayac(k) != sayac(k0):
            yazi(sayac(k0), 0, k0, k + 5 * (k == KARE))
            k0 = k
    yazi(sayac(0), 1, 0, KARE + 5)

    # kopma: kıymıklar
    kx, kz = K[K_KOP + F0 - 1, KOPUK:KOPUK + 2].mean(axis=0)
    kiymik = malzeme("Kiymik", (1.0, 0.55, 0.15), rough=0.5, coat=0.0, emis=0.6)
    for n in range(40):
        o = kutu(f"Ki{n}", (rng.uniform(0.08, 0.22), 0.05, 0.04), (0, 0, -90), kiymik, 0.008)
        vx, vy, vz = rng.gauss(0, 3.2), rng.uniform(-5, 0), rng.uniform(0, 8)
        don = [rng.uniform(-14, 14) for _ in range(3)]
        for k in range(K_KOP - 1, KARE + 1):
            d = max(0.0, (k - K_KOP + 1) / FPS)
            o.scale = (0.001 if d <= 0 else 1,) * 3
            o.keyframe_insert("scale", frame=k + 1)
            anahtar(o, k, (kx + vx * d, vy * d - 0.3, kz + vz * d - G / 2 * d * d), [q * d for q in don])
        sabitle(o, "LINEAR")

    # kamera ve ışıklar birlikte yükselir
    tasiyici = bagla(bpy.data.objects.new("Tasiyici", None))
    for k in range(KARE + 1):
        anahtar(tasiyici, k, (0, 0, kamera(min(k, KARE - 1))))
    sabitle(tasiyici, "LINEAR")
    hedef = bagla(bpy.data.objects.new("Hedef", None))
    hedef.location = (0, 0, 2.0)
    hedef.parent = tasiyici

    def bak(o):
        o.parent = tasiyici
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"

    for ad, yer, enerji, boyut, r in (("Anahtar", (-4, -7, 8.5), 1750, 3.5, (1, 0.96, 0.9)), ("Dolgu", (4, -7, 0), 650, 4, (0.8, 0.95, 1))):
        l = bpy.data.lights.new(ad, "AREA")
        l.energy, l.size, l.color = enerji, boyut, r
        o = bagla(bpy.data.objects.new(ad, l))
        o.location = yer
        bak(o)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 50
    co = bagla(bpy.data.objects.new("Kamera", cam))
    co.location = (0, -14.4, 2.9)
    bak(co)
    sc.camera = co
    return sc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/kopru")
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
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
