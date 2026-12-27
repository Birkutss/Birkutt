"""
3D Shorts: "Fili Kaç Balon Kaldırır?" (E4: tırmanan sayaç) - fil hortumuyla balon şişirir, her balon hortumun ucuna bağlı kalır.

Balonlar çoğaldıkça önce filin ön ayakları yerden kesilir, sonra fil tamamen havalanır (doruk). Ön ayakların kalktığı an,
havalanma karesi ve balon sayısı elle yazılmadı: ip gerilimlerinin toplamı file uygulanıyor, sonuç benzetimden okunuyor.

Fizik: balonlar 3B ayrık eleman (kaldırma kuvveti, sürükleme, balon-balon teması, yalnızca çeken ip); fil düzlemde katı
cisim (ağırlık, hortum ucundaki ip kuvveti, iki ayakta zemin teması).

Kullanım:
    python3 blender3d/balon_fil.py --cikti cikti/balon --onizleme --kareler 1,40,100
    python3 blender3d/balon_fil.py --cikti cikti/balon --carpan 0.75 --ornek 16
    python3 blender3d/montaj.py cikti/balon --video videolar/3d-32-balon-fil.mp4 --yazi-y 0.06 --yazi "HOW MANY BALLOONS?"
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
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
import hayvanlar  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from ziplama_yuzde import kutu, sabitle  # noqa: E402

FPS = 30
G = 24.0
R = 0.245                    # şişmiş balon yarıçapı
SISME = 0.30                 # şişme süresi
KALDIRMA = 8.0               # bir balonun net kaldırma kuvveti
AGIRLIK = 74.5 * KALDIRMA    # filin ağırlığı
SAKIZ_H = 0.42               # arka ayakların altındaki sakız bu kadar uzayınca kopar
SAKIZ_K = 0.36 * AGIRLIK / SAKIZ_H
UC = (0.75, 2.10)            # hortum ucu (fil yerel x, z)
ARKA, ON = -0.42, 0.44       # ayakların x'i
MERKEZ = (0.10, 0.85)        # ağırlık merkezi
DT = 1 / 6000
MAX_N = 150
SURE_MAX = 19.0
F0 = 7                       # videonun ilk karesi = benzetimin 7. karesi
KAT = 12.0                   # sahne düşeyde tekrarlar: kamera bir alt kata iner, orada yeni fil bekler
KUYRUK = 19


def birakma():
    t, liste = 0.0, []
    while len(liste) < MAX_N:
        liste.append(t)
        t += max(0.085, 0.56 * 0.957 ** len(liste))
    return np.array(liste)


@njit(cache=False)
def benzet(birak, boy, sap, agirlik, sure):
    n = len(birak)
    p = np.zeros((n, 3))
    v = np.zeros((n, 3))
    r = np.zeros(n)
    f = np.zeros((n, 3))
    M = agirlik / G
    I = M * 0.36
    x, z, a = MERKEZ[0], MERKEZ[1], 0.0
    vx, vz, w = 0.0, 0.0, 0.0
    adim = int(round(sure / DT))
    her = int(round(1 / FPS / DT))
    nk = adim // her + 1
    P = np.zeros((nk, n, 4))
    E = np.zeros((nk, 3))
    T = np.zeros(nk)
    A = np.zeros((nk, 2))                   # arka/ön ayak yüksekliği
    aktif = 0
    t_kop = -1.0
    for q in range(adim + 1):
        t = q * DT
        c, s = math.cos(a), math.sin(a)
        dx, dz = UC[0] - MERKEZ[0], UC[1] - MERKEZ[1]
        ux, uz = x + dx * c - dz * s, z + dx * s + dz * c
        uvx, uvz = vx - w * (uz - z), vz + w * (ux - x)
        while aktif < n and birak[aktif] <= t:
            p[aktif, 0], p[aktif, 1], p[aktif, 2] = ux + 0.03 * sap[aktif, 0], 0.03 * sap[aktif, 1], uz + 0.05
            v[aktif, 0], v[aktif, 2] = uvx, uvz + 1.0
            aktif += 1
        fx, fz, mo = 0.0, -agirlik, 0.0
        top = 0.0
        for i in range(aktif):
            y = min(1.0, (t - birak[i]) / SISME)
            r[i] = R * (0.12 + 0.88 * y * (2 - y))
            kal = KALDIRMA * (r[i] / R) ** 3
            f[i, 0] = -3.0 * (v[i, 0] - uvx) - 0.5 * p[i, 0]
            f[i, 1] = -3.0 * v[i, 1]
            f[i, 2] = kal - 3.0 * (v[i, 2] - uvz)
            ex, ey, ez = p[i, 0] - ux, p[i, 1], p[i, 2] - uz
            d = math.sqrt(ex * ex + ey * ey + ez * ez) + 1e-9
            L = min(boy[i], 0.10 + 3.2 * (t - birak[i]))
            if d > L:
                F = 900.0 * (d - L)
                ex, ey, ez = ex / d, ey / d, ez / d
                f[i, 0] -= F * ex
                f[i, 1] -= F * ey
                f[i, 2] -= F * ez
                fx += F * ex
                fz += F * ez
                mo += (ux - x) * F * ez - (uz - z) * F * ex
                top += F * ez
            # filin gövdesi ve başı balonları iter
            for b in range(2):
                bx, bz, br = (0.0, 0.0, 0.55) if b == 0 else (0.78, 0.36, 0.45)
                gx, gz = p[i, 0] - (x + bx * c - bz * s), p[i, 2] - (z + bx * s + bz * c)
                dd = math.sqrt(gx * gx + p[i, 1] ** 2 + gz * gz)
                if dd < br + r[i]:
                    F = 3000.0 * (br + r[i] - dd)
                    f[i, 0] += F * gx / dd
                    f[i, 1] += F * p[i, 1] / dd
                    f[i, 2] += F * gz / dd
        for i in range(aktif):
            for j in range(i):
                ex = p[i, 0] - p[j, 0]
                rr = r[i] + r[j]
                if abs(ex) >= rr:
                    continue
                ez = p[i, 2] - p[j, 2]
                if abs(ez) >= rr:
                    continue
                ey = p[i, 1] - p[j, 1]
                d2 = ex * ex + ey * ey + ez * ez
                if d2 >= rr * rr or d2 < 1e-12:
                    continue
                d = math.sqrt(d2)
                F = 3000.0 * (rr - d) / d
                f[i, 0] += F * ex
                f[i, 1] += F * ey
                f[i, 2] += F * ez
                f[j, 0] -= F * ex
                f[j, 1] -= F * ey
                f[j, 2] -= F * ez
        # ayaklar
        yuk = np.zeros(2)
        for b in range(2):
            ax, az = (ARKA if b == 0 else ON) - MERKEZ[0], -MERKEZ[1]
            gx, gz = x + ax * c - az * s, z + ax * s + az * c
            yuk[b] = gz
            if b == 0 and gz > 0 and t_kop < 0:           # sakız: yay gibi çeker, uzayınca kopar
                hvx, hvz = vx - w * (gz - z), vz + w * (gx - x)
                H, N = -SAKIZ_K * (gx - ARKA) - 40.0 * hvx, -SAKIZ_K * gz - 40.0 * hvz
                fx += H
                fz += N
                mo += (gx - x) * N - (gz - z) * H
                if gz > SAKIZ_H:
                    t_kop = t
            if gz < 0:
                hvx, hvz = vx - w * (gz - z), vz + w * (gx - x)
                N = max(0.0, -1.5e5 * gz - 1500.0 * hvz)
                H = max(-0.9 * N, min(0.9 * N, -1500.0 * hvx))
                fx += H
                fz += N
                mo += (gx - x) * N - (gz - z) * H
        if q % her == 0:
            k = q // her
            P[k, :, :3] = p
            P[k, :, 3] = r
            E[k, 0], E[k, 1], E[k, 2] = x, z, a
            T[k] = top
            A[k] = yuk
        vx += fx / M * DT
        vz += fz / M * DT
        w += (mo - 3.0 * I * w) / I * DT
        x += vx * DT
        z += vz * DT
        a += w * DT
        for i in range(aktif):
            for e in range(3):
                v[i, e] += f[i, e] / 0.12 * DT
                p[i, e] += v[i, e] * DT
    return P, E, T, A, t_kop


_r = random.Random(32)
BIRAK = birakma()
BOY = np.array([_r.uniform(1.45, 2.30) for _ in range(MAX_N)])
P, E, T, AYAK, T_KOP = benzet(BIRAK, BOY, np.array([[_r.uniform(-1, 1), _r.uniform(-1, 1)] for _ in range(MAX_N)]), AGIRLIK, SURE_MAX)
KALK = math.ceil(T_KOP * FPS)                         # sakız koptu, fil havada (benzetim karesi)
ONKALK = int(np.argmax(AYAK[:, 1] > 0.03))
K_KALK = KALK - F0
KARE = K_KALK + KUYRUK
SURE = KARE / FPS


def sayac(k):
    return int((BIRAK <= min(k + F0, KALK) / FPS + 1e-9).sum())


ADET = sayac(K_KALK)


def kamera(k):
    u = min(1.0, max(0.0, (k - K_KALK - 9) / (KARE - 1 - K_KALK - 9)))
    return -KAT * u * u * (3 - 2 * u)


def olaylar():
    o = [{"kare": 0, "tur": "tik", "nota": 523.25, "guc": 0.8}]
    gam, son = [0, 2, 4, 7, 9], -9
    for n, t in enumerate(BIRAK[1:ADET], 2):
        k = round((t + SISME * 0.6) * FPS) - F0
        if k - son < 2 or k > K_KALK - 2:
            continue
        son = k
        a = n * 14 // ADET
        o.append({"kare": k, "tur": "cam_tik" if n % 4 == 0 else "tik",
                  "nota": 261.6 * 2 ** ((gam[(a + n) % 5] + 12 * ((a + n % 5) // 5)) / 12), "guc": 1.3 if n < 12 else 0.8})
    for n, nota in ((10, 523.25), (25, 587.33), (50, 659.25), (75, 783.99)):
        if n < ADET:
            o.append({"kare": next(k for k in range(KARE) if sayac(k) >= n), "tur": "cam", "nota": nota, "uzunluk": 0.5})
    o += [{"kare": ONKALK - F0, "tur": "sikis"}, {"kare": ONKALK - F0 + 3, "tur": "jole", "nota": 196.0}]
    o += [{"kare": K_KALK, "tur": "final"}, {"kare": K_KALK + 8, "tur": "firlat"}]
    return sorted(o, key=lambda a: a["kare"])


def denetle():
    assert KALK > 0 and ONKALK > 0
    i = np.where(BIRAK * FPS < KALK - 10)[0]
    en = 0.0
    for f in range(30, KALK, 5):
        q = i[BIRAK[i] * FPS < f - 10]
        c = P[f][q, :3]
        d = np.sqrt(((c[:, None] - c[None]) ** 2).sum(-1)) + 9 * np.eye(len(q))
        en = max(en, 2 * R - d.min())
    ust = P[KALK, i, 2].max() + R
    yan = np.abs(P[KALK, i, 0]).max() + R
    alt = P[KALK, i, 2].min() - R
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    print(f"[denetim] {ADET} balonda havalandı, ön ayak {sayac(ONKALK - F0)}. balonda ({(ONKALK - F0) / FPS:.1f} sn); {KARE} kare, "
          f"doruk {K_KALK / FPS:.2f}/{SURE:.2f} sn, sessizlik {ara} kare, iç içe {en / R:.2f}R, küme z {alt:.2f}..{ust:.2f} yan {yan:.2f}, "
          f"eğim {math.degrees(E[KALK, 2]):.0f}°, ayak {AYAK[KALK, 0]:.2f} -> 9 karede {AYAK[KALK + 9, 0]:.2f} -> {AYAK[KALK + KUYRUK, 0]:.2f}")
    assert 15.0 <= SURE <= 25.0, SURE
    assert 0.30 <= SURE - K_KALK / FPS <= 0.65
    assert ara <= FPS, ara
    assert en < 0.45 * R, en
    assert ust < 5.9 and yan < 2.1


def balon_agi(mat):
    """Alt ucunda düğümü olan balon; yarıçap 1, merkez orijinde, düğüm -z'de."""
    prof = []
    for j in range(25):
        a = math.pi * j / 24
        z, r = math.cos(a), math.sin(a)
        if z < 0:
            z, r = z * 1.18, r * (1 - 0.10 * z * z)
        prof.append((r, z))
    prof[-1] = (0.035, -1.17)
    prof += [(0.05, -1.21), (0.11, -1.29), (0.0, -1.27)]
    n, v, f = 36, [], []
    for r, z in prof:
        v += [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    for j in range(len(prof) - 1):
        f += [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new("Balon")
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    for q in me.polygons:
        q.use_smooth = True
    return me


def govde_mat(f, kat):
    """Filin kök dönüşümü: ağırlık merkezi ve eğimden."""
    x, z, a = E[f]
    return Matrix.Translation((x, 0, z + kat)) @ Matrix.Rotation(-a, 4, "Y") @ Matrix.Translation((-MERKEZ[0], 0, -MERKEZ[1]))


def sahne_kur(carpan, ornek):
    """Sahneyi kurar; (sc, yerlestir) döner. yerlestir(k) balon, ip ve sakızı o kareye taşır."""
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
    sc.render.motion_blur_shutter = 0.35
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Very High Contrast"
    sc.view_settings.exposure = -0.85
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1.0, 0.85, 0.65, 1)
    bg.inputs[1].default_value = 0.55
    sc.world = w

    def bagla(o):
        sc.collection.objects.link(o)
        return o

    # sirk çadırı: düşey şeritler (kamera inerken de aynı görünür)
    serit = [malzeme(f"Serit{j}", c, rough=0.9, coat=0.0) for j, c in enumerate([(1.0, 0.42, 0.03), (1.0, 0.64, 0.12)])]
    for a in range(-9, 10):
        kutu(f"Serit{a}", (0.90, 0.5, 60), (a * 0.90, 2.9 + 0.08 * (a % 2), -4), serit[a % 2], 0.10)

    kirmizi = malzeme("Tambur", (0.85, 0.02, 0.05), rough=0.3, coat=0.8)
    altin = malzeme("Altin", (1.0, 0.55, 0.05), rough=0.25, coat=0.8)
    krem = malzeme("Krem", (0.95, 0.88, 0.72), rough=0.4, coat=0.4)
    pembe = malzeme("Sakiz", (1.0, 0.10, 0.40), rough=0.15, coat=1.0, emis=0.1)

    def silindir(r, h, z, mat):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=128, location=(0.1, 0, z))
        o = bpy.context.active_object
        b = o.modifiers.new("Pah", "BEVEL")
        b.width, b.segments, b.limit_method = 0.04, 3, "ANGLE"
        bpy.ops.object.shade_smooth()
        o.data.materials.append(mat)
        return o

    for kat in (0, -KAT):
        silindir(1.42, 0.12, kat - 0.06, altin)
        silindir(1.34, 0.62, kat - 0.42, kirmizi)
        silindir(1.42, 0.12, kat - 0.78, altin)
        for j in range(16):                     # tamburun üçgen süsleri
            a = 2 * math.pi * j / 16
            bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.20, depth=0.03, location=(0.1 + 1.345 * math.sin(a), -1.345 * math.cos(a), kat - 0.40))
            o = bpy.context.active_object
            o.rotation_euler = (math.radians(90), 0, a)
            o.data.materials.append(krem)

    # filler: bu kattaki ve alt kattaki (döngünün başı)
    filler = []
    kok, kulak = hayvanlar.fil()
    filler.append((kok, kulak))
    kok2 = bagla(kok.copy())
    kulak2 = []
    for c in list(kok.children):
        d = bagla(c.copy())
        d.parent = kok2
        if c in kulak:
            kulak2.append(d)
            for g in c.children:
                bagla(g.copy()).parent = d
    filler.append((kok2, kulak2))
    for n, (kk, kul) in enumerate(filler):
        kk.rotation_mode = "XYZ"
        for k in range(KARE + 2):
            f = min(len(E) - 1, k + F0) if n == 0 else max(0, F0 - (KARE - k))
            m = govde_mat(f, 0 if n == 0 else -KAT)
            kk.location, kk.rotation_euler = m.to_translation(), m.to_euler()
            kk.keyframe_insert("location", frame=k + 1)
            kk.keyframe_insert("rotation_euler", frame=k + 1)
            havada = min(1.0, max(0.0, (f - ONKALK) / 20))
            for sg, e in zip((-1, 1), kul):
                e.rotation_euler = (0, 0, sg * (-0.38 - 0.20 * math.sin(2 * math.pi * f / 45) - 0.35 * havada * (0.5 + 0.5 * math.sin(2 * math.pi * f / 11))))
                e.keyframe_insert("rotation_euler", frame=k + 1)
        for o in [kk] + kul:
            sabitle(o, "LINEAR")

    # balonlar ve ipler
    renk = [(0.95, 0.01, 0.04), (0.0, 0.22, 0.95), (0.02, 0.62, 0.12), (0.45, 0.04, 0.85), (1.0, 0.08, 0.42), (0.0, 0.62, 0.72)]
    ag = [balon_agi(malzeme(f"Balon{j}", c, rough=0.12, coat=1.0, emis=0.08)) for j, c in enumerate(renk)]
    ipm = malzeme("Ip", (0.95, 0.95, 0.95), rough=0.6, coat=0.0, emis=0.2)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.007, depth=1, vertices=6, location=(0, 0, 0))
    ip0 = bpy.context.active_object
    ip0.data.materials.append(ipm)
    ip0.hide_render = True
    n_top = int((BIRAK * FPS < KALK + KUYRUK + 1).sum())
    balon = [bagla(bpy.data.objects.new(f"B{i}", ag[(i * 5 + i // 6) % 6])) for i in range(n_top)] + [bagla(bpy.data.objects.new("Balt", ag[0]))]
    ip = [bagla(bpy.data.objects.new(f"I{i}", ip0.data)) for i in range(n_top + 1)]

    # sakız: ayak ile tambur arasında incelen boyun + yerdeki leke
    prof = [(0.5 + 0.5 * abs(2 * j / 16 - 1) ** 2.2, j / 16) for j in range(17)]
    v = [(r * math.cos(a * math.pi / 14), r * math.sin(a * math.pi / 14), z) for r, z in prof for a in range(28)]
    fc = [(j * 28 + i, j * 28 + (i + 1) % 28, (j + 1) * 28 + (i + 1) % 28, (j + 1) * 28 + i) for j in range(16) for i in range(28)]
    me = bpy.data.meshes.new("Sakiz")
    me.from_pydata(v, [], fc)
    me.materials.append(pembe)
    for q in me.polygons:
        q.use_smooth = True
    boyun = [bagla(bpy.data.objects.new("Sakiz", me)) for _ in range(2)]
    for kat in (0, -KAT):
        for y in (-0.27, 0.27):
            for dx, dy, r in ((0, 0, 0.27), (0.17, -0.12, 0.13), (-0.2, -0.08, 0.12)):
                hayvanlar.boya(hayvanlar.elips((ARKA + dx, y + dy, kat), (r, r, 0.045)), pembe)

    def yerlestir(k):
        f = k + F0
        for i in range(n_top + 1):
            b, l = balon[i], ip[i]
            j, g, kat = (i, f, 0) if i < n_top else (0, F0 - (KARE - k), -KAT)
            gor = g >= 0 and BIRAK[j] * FPS <= g
            b.hide_render = l.hide_render = not gor
            if not gor:
                continue
            uc = (govde_mat(g, 0) @ Vector((UC[0], 0, UC[1])))
            q, r = Vector(P[g, j, :3]), P[g, j, 3]
            y = q - uc
            d = max(1e-4, y.length)
            don = y.to_track_quat("Z", "Y").to_matrix().to_4x4()
            b.matrix_world = Matrix.Translation(q + Vector((0, 0, kat))) @ don @ Matrix.Scale(r, 4)
            boy = max(0.001, d - 1.2 * r)
            l.matrix_world = Matrix.Translation(uc + y / d * boy / 2 + Vector((0, 0, kat))) @ don @ Matrix.Scale(boy, 4, (0, 0, 1))
        for o, y in zip(boyun, (-0.27, 0.27)):
            ayak = govde_mat(min(f, KALK - 1), 0) @ Vector((ARKA, y, 0))
            h = max(0.02, ayak.z)
            if f >= KALK:
                h *= max(0.12, 1 - 0.35 * (f - KALK + 1)) 
            r = 0.21 * (1 - 0.72 * min(1, ayak.z / SAKIZ_H)) if f < KALK else 0.16
            o.location = (ARKA, y, 0)
            o.scale = (r, r, h)
        for o in patlak:
            d = (k - K_KALK + 1) / FPS
            o.hide_render = d <= 0
            if d > 0:
                o.location = [a + b * d - (12 * d * d if j == 2 else 0) for j, (a, b) in enumerate(zip(o["p"], o["v"]))]

    rng = random.Random(7)
    patlak = []
    for n in range(26):                          # kopunca sıçrayan sakız damlaları
        o = hayvanlar.boya(hayvanlar.elips((0, 0, 0), (rng.uniform(0.025, 0.06),) * 3), pembe)
        o["p"] = [ARKA, (-0.27, 0.27)[n % 2], 0.22]
        o["v"] = [rng.gauss(0, 2.2), rng.uniform(-3, 0.5), rng.uniform(1, 5)]
        patlak.append(o)

    # sayaç
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    sm = malzeme("Sayac", (0.01, 0.02, 0.30), rough=0.4, coat=0.3, emis=0.0)

    def yazi(n, kat, k0, k1):
        c = bpy.data.curves.new(f"S{n}_{kat}", "FONT")
        c.body, c.font, c.size, c.extrude, c.bevel_depth = str(n), font, 1.55, 0.08, 0.012
        c.align_x, c.align_y = "CENTER", "CENTER"
        o = bagla(bpy.data.objects.new(f"S{n}_{kat}", c))
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (0.1, -0.9, -1.62 + kat)
        c.materials.append(sm)
        for f, g in ((-60, True), (k0 + 1, False), (k1 + 1, True)):
            o.hide_render = g
            o.keyframe_insert("hide_render", frame=f)
    k0 = 0
    for k in range(1, KARE + 1):
        if k == KARE or sayac(k) != sayac(k0):
            yazi(sayac(k0), 0, k0, k + 5 * (k == KARE))
            k0 = k
    yazi(sayac(0), -KAT, 0, KARE + 5)

    # kamera ve ışıklar birlikte iner
    tasiyici = bagla(bpy.data.objects.new("Tasiyici", None))
    for k in range(KARE + 1):
        tasiyici.location = (0, 0, kamera(min(k, KARE)))
        tasiyici.keyframe_insert("location", frame=k + 1)
    sabitle(tasiyici, "LINEAR")
    hedef = bagla(bpy.data.objects.new("Hedef", None))
    hedef.location = (0.1, 0, 1.55)
    hedef.parent = tasiyici

    def bak(o):
        o.parent = tasiyici
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"

    for ad, yer, enerji, boyut, r in (("Anahtar", (-4.5, -8, 8.5), 1900, 3.0, (1, 0.96, 0.9)), ("Dolgu", (5, -8, 1), 600, 4, (0.85, 0.92, 1))):
        l = bpy.data.lights.new(ad, "AREA")
        l.energy, l.size, l.color = enerji, boyut, r
        o = bagla(bpy.data.objects.new(ad, l))
        o.location = yer
        bak(o)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 64
    co = bagla(bpy.data.objects.new("Kamera", cam))
    co.location = (3.0, -15.6, 2.6)
    bak(co)
    sc.camera = co
    return sc, yerlestir


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/balon")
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
    sc, yerlestir = sahne_kur(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    kareler = [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1)
    for k in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.render.use_motion_blur = k > K_KALK
        sc.frame_set(k)
        yerlestir(k - 1)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
