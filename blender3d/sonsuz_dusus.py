"""
3D Shorts #26: "Sonsuz Düşüş" (şarkıyı bil) - parlayan top, duvardaki eğik metal çubuklardan sekerek sonsuza dek düşer.

Her çubuk bir nota çalar. Çubukların yeri ve açısı fizikten çıkar: top iki nota arasında yalnızca serbest
düşüştedir (G), her temasta hızının normal bileşeni E katsayısıyla geri döner (teğet bileşen korunur).
ACI listesi, topun her çubuğa TAM notanın karesinde varacağı ve bir periyot sonunda aynı x ve aynı hızla
(yalnızca D kadar aşağıda) olacağı biçimde aranarak bulundu; denetle() baştan benzetip doğrular.
Dünya D ile periyodiktir ve kamera topu izler: sıfırlama anı yoktur, son kare ilk kareye akar.

Melodi: "Happy Birthday to You" ezgisi ("Good Morning to All", Mildred ve Patty Hill, 1893; kamu malı),
do majör, 150 BPM. Son nota (altın çubuk) 8,80 sn'de, döngü 9,40 sn.

Kullanım:
    python3 blender3d/sonsuz_dusus.py --cikti cikti/dusus --onizleme --kareler 1,60,150,265,275
    python3 blender3d/sonsuz_dusus.py --cikti cikti/dusus --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/dusus --video videolar/3d-26-sonsuz-dusus.mp4 --yazi-y 0.06 --yazi "CAN YOU NAME\\nTHIS SONG?"
"""
import argparse
import colorsys
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from zigzag_yaris import fc_doldur, kutu, malzeme  # noqa: E402

FPS = 30
SEKIZLIK = 6                 # kare (0,2 sn): vuruş 0,4 sn = 150 BPM
G, E, R = 13.0, 0.55, 0.15   # yerçekimi, geri sıçrama, top yarıçapı
KAL = 0.12                   # çubuk kalınlığı

FREK = {"G4": 392.0, "A4": 440.0, "B4": 493.88, "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99}
SIRA = list(FREK)
MELODI = [("G4", 1), ("G4", 1), ("A4", 2), ("G4", 2), ("C5", 2), ("B4", 4),
          ("G4", 1), ("G4", 1), ("A4", 2), ("G4", 2), ("D5", 2), ("C5", 4),
          ("G4", 1), ("G4", 1), ("G5", 2), ("E5", 2), ("C5", 2), ("B4", 2), ("A4", 2),
          ("F5", 1), ("F5", 1), ("E5", 2), ("C5", 2), ("D5", 2), ("C5", 3)]
N = len(MELODI)
BAS = [SEKIZLIK * sum(u for _, u in MELODI[:k]) for k in range(N + 1)]   # nota kareleri
KARE = BAS[-1]
SURE = KARE / FPS

# çubuk normalinin dikeyle açısı (radyan) ve topun başlangıç durumu (vx, vz, x)
ACI = [1.0365753963867774, 0.4934165388221834, -1.0656654824654213, 0.9497499897748474, -1.0912023872618395,
       0.41082240968336553, -0.9017003422717806, 1.0985161485518309, -0.11716816398132873, -0.9984594405088512,
       -0.8215308123079622, 0.5023594237014737, -1.0059869477533603, -0.49047906285689696, 1.039797428436266,
       -0.8916703838236564, 0.9788616585603849, -0.9275839651399898, 0.9495559102324604, -1.1022158192909295,
       -0.4744026986818278, 0.9617391809146554, -1.0596547649579733, 0.8504114369133398, -0.7403076537600782]
V0 = (-2.4374658027788088, -5.652413834019313)
X0 = -0.8062910994037245


def boy(k):
    return 1.15 if k == N - 1 else 0.92 - 0.05 * SIRA.index(MELODI[k][0])


def benzet():
    """Notadan notaya: temas noktaları (top merkezi) ve çıkış hızları."""
    x, z, vx, vz = X0, 0.0, *V0
    P, V = [], []
    for k in range(N):
        nx, nz = math.sin(ACI[k]), math.cos(ACI[k])
        vn = vx * nx + vz * nz
        assert vn < -0.8, (k, vn)
        vx, vz = vx - (1 + E) * vn * nx, vz - (1 + E) * vn * nz
        P.append((x, z))
        V.append((vx, vz))
        dt = MELODI[k][1] * SEKIZLIK / FPS
        x, z = x + vx * dt, z + vz * dt - G / 2 * dt * dt
        vz -= G * dt
    return P, V, (x, z, vx, vz)


P, V, SON = benzet()
D = -SON[1]


def top(T):
    """Topun T anındaki yeri (periyodik: her turda D kadar aşağı)."""
    tur = math.floor(T / SURE + 1e-9)
    t = max(0.0, T - tur * SURE)
    k = max(i for i in range(N) if BAS[i] / FPS <= t + 1e-9)
    d = t - BAS[k] / FPS
    return P[k][0] + V[k][0] * d, P[k][1] + V[k][1] * d - G / 2 * d * d - tur * D


def cubuk(k, tur=0):
    """Çubuğun merkezi, teğeti, yarı boyu."""
    nx, nz = math.sin(ACI[k]), math.cos(ACI[k])
    q = R + KAL / 2
    return P[k][0] - nx * q, P[k][1] - nz * q - tur * D, nz, -nx, boy(k) / 2


def uzaklik(x, z, c):
    s = max(-c[4], min(c[4], (x - c[0]) * c[2] + (z - c[1]) * c[3]))
    return math.hypot(x - c[0] - s * c[2], z - c[1] - s * c[3])


def _kamera_z():
    """Topun dikey konumunun periyodik Gauss yumuşatması."""
    art = [top(k / FPS)[1] + D * k / KARE for k in range(KARE)]
    s = 0.42 * FPS
    ag = [math.exp(-0.5 * (j / s) ** 2) for j in range(-45, 46)]
    top_ag = sum(ag)
    return [sum(a * art[(k + j) % KARE] for a, j in zip(ag, range(-45, 46))) / top_ag for k in range(KARE)]


KAM = _kamera_z()


def kamera_z(k):
    return KAM[k % KARE] - D * k / KARE - 0.45


def olaylar():
    o = []
    for k, (ad, u) in enumerate(MELODI):
        if k == N - 1:
            o.append({"kare": BAS[k], "tur": "final"})
        o.append({"kare": BAS[k], "tur": "nota", "nota": FREK[ad], "uzunluk": 0.2 * u})
        o.append({"kare": BAS[k], "tur": "cam_tik", "nota": FREK[ad] * 4, "guc": 0.6})
    return o


def denetle():
    assert max(abs(SON[0] - X0), abs(SON[2] - V0[0]), abs(SON[3] - V0[1])) < 1e-9, "döngü kapanmıyor"
    cub = [(k, t, cubuk(k, t)) for t in (-1, 0, 1) for k in range(N)]
    enk = 9.0
    for i in range(int(SURE * 600)):
        x, z = top(i / 600)
        enk = min(enk, min(uzaklik(x, z, c) for _, _, c in cub))
    assert enk > R + KAL / 2 - 1e-6, f"top çubuğa giriyor: {enk}"
    for i, (_, _, a) in enumerate(cub):
        for _, _, b in cub[:i]:
            if abs(a[1] - b[1]) < 2.5:
                m = min(uzaklik(a[0] + s / 10 * a[4] * a[2], a[1] + s / 10 * a[4] * a[3], b) for s in range(-10, 11))
                assert m > KAL + 0.03, "çubuklar iç içe"
    kay = [top(k / FPS)[1] - kamera_z(k) for k in range(KARE)]
    assert -1.9 < min(kay) and max(kay) < 1.9, (min(kay), max(kay))
    kalan = SURE - BAS[N - 1] / FPS
    assert 0.3 <= kalan <= 0.65, kalan
    ks = [o["kare"] for o in olaylar()] + [KARE]
    ara = max(b - a for a, b in zip(ks, ks[1:]))
    assert ara <= 30, ara
    print(f"[denetim] {KARE} kare, D={D:.2f}, son nota {BAS[N-1]/FPS:.2f}/{SURE:.2f} sn, "
          f"en yakın {enk-R-KAL/2:+.4f}, kadrajda top {min(kay):.2f}..{max(kay):.2f}, sessizlik {ara} kare")


def renk(k):
    if k == N - 1:
        return (1.0, 0.55, 0.05)
    return colorsys.hsv_to_rgb(0.97 * SIRA.index(MELODI[k][0]) / 8.5 + 0.0, 0.96, 1.0)


def vuruslar(T, sure):
    """T anına kadar son `sure` saniyedeki vuruşlar: (yaş, nota no, x, z)."""
    out = []
    for tur in (-1, 0, 1):
        for k in range(N):
            d = T - (BAS[k] / FPS + tur * SURE)
            if 0 <= d < sure:
                out.append((d, k, P[k][0], P[k][1] - tur * D))
    return out


KARO_X = 0.5
SATIR = round(D / 0.5)
KARO_Z = D / SATIR           # duvar deseni D ile periyodik
IZ_N, IZ_SURE = 44, 0.75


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
    sc.render.motion_blur_shutter = 0.4
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.22, 0.20, 0.45, 1)
    bg.inputs[1].default_value = 0.35
    sc.world = w
    kareler = list(range(-1, KARE + 2))           # kare = k + 1; hareket bulanıklığı için uçlar taşar

    # duvar karoları (vuruşta renkli dalga geçer)
    kutu("Arka", (0, 1.0, -D / 2), (7, 0.1, D + 16), malzeme("Arka", (0.01, 0.007, 0.035), rough=0.9, coat=0.0), pah=0)
    km = [malzeme(f"Karo{j}", c, rough=0.85, coat=0.0, alfa_emis=True, carpan=1.1)
          for j, c in enumerate([(0.020, 0.010, 0.085), (0.030, 0.013, 0.115), (0.014, 0.009, 0.062)])]
    asil = [kutu(f"K{j}", (0, 0.88, 60), (KARO_X - 0.04, 0.2, KARO_Z - 0.04), m, pah=0.05) for j, m in enumerate(km)]
    karolar = []
    for b in range(-SATIR - 11, 12):
        for a in range(-5, 6):
            bb = b % SATIR
            o = asil[(a * 7 + bb * 5 + a * bb) % 3].copy()
            o.location = (a * KARO_X, 0.88, b * KARO_Z)
            o.color = (0, 0, 0, 1)
            sc.collection.objects.link(o)
            karolar.append(o)

    # çubuklar + duvara bağlayan pimler
    pim_m = malzeme("Pim", (0.75, 0.75, 0.85), rough=0.2, coat=0.5)
    for k in range(N):
        r_ = renk(k)
        m = malzeme(f"Cubuk{k}", tuple(0.85 * c for c in r_), rough=0.2, coat=1.0, alfa_emis=True, carpan=1.1)
        for tur in (-1, 0, 1):
            cx, cz, tx, tz, h = cubuk(k, tur)
            if not -D - 6 < cz < 6:
                continue
            o = kutu(f"C{k}_{tur}", (cx, 0.0, cz), (2 * h, 0.62, KAL), m, rot_y=-math.atan2(tz, tx), pah=0.03)
            bpy.ops.object.shade_smooth()
            o.color = (*r_, 0.1)
            for yol in ("location", "color"):
                o.keyframe_insert(yol, frame=1)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.55, vertices=20, location=(cx, 0.55, cz),
                                                rotation=(math.pi / 2, 0, 0))
            bpy.context.active_object.data.materials.append(pim_m)
            nx, nz = math.sin(ACI[k]), math.cos(ACI[k])
            gx, gz, pr = [], [], []
            for kk in kareler:
                s, p = 0.0, 0.10
                for tt in (tur - 1, tur, tur + 1):       # yalnız kendi turunun vuruşu
                    if tt != tur:
                        continue
                    d = kk / FPS - (BAS[k] / FPS + tur * SURE)
                    if d >= 0:
                        s = 0.07 * math.sin(d * 34) * math.exp(-d / 0.09)
                        p += (1.5 if k == N - 1 else 1.0) * math.exp(-d / 0.4)
                gx.append(cx - nx * s)
                gz.append(cz - nz * s)
                pr.append(p)
            doldur(o, "location", 0, kareler, gx)
            doldur(o, "location", 2, kareler, gz)
            doldur(o, "color", 3, kareler, pr)

    # top ve ışığı
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=64, ring_count=32)
    t = bpy.context.active_object
    t.name = "Top"
    bpy.ops.object.shade_smooth()
    t.data.materials.append(malzeme("Top", (1.0, 0.93, 0.80), rough=0.1, coat=1.0, emis=1.6))
    l = bpy.data.lights.new("TopIsik", "POINT")
    l.energy, l.shadow_soft_size, l.color = 28, 0.15, (1.0, 0.88, 0.7)
    lo = bpy.data.objects.new("TopIsik", l)
    lo.parent = t
    lo.location = (0, -0.35, 0)
    sc.collection.objects.link(lo)
    t.keyframe_insert("location", frame=1)
    yer = [top(k / FPS) for k in kareler]
    doldur(t, "location", 0, kareler, [p[0] for p in yer])
    doldur(t, "location", 2, kareler, [p[1] for p in yer])

    # iz: yörüngede ışıklı boncuklar (kare başına elle konur, bulanıklığı yok)
    izm = malzeme("Iz", (0.02, 0.02, 0.02), rough=0.4, coat=0.0, alfa_emis=True, carpan=1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, segments=20, ring_count=12, location=(0, 0, 60))
    ilk = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    ilk.data.materials.append(izm)
    izler = [ilk]
    for _ in range(IZ_N - 1):
        o = ilk.copy()
        sc.collection.objects.link(o)
        izler.append(o)

    # kamera + ışıklar aynı taşıyıcıda: aydınlatma tur boyunca aynı kalır
    tas = bpy.data.objects.new("Tasiyici", None)
    sc.collection.objects.link(tas)
    tas.keyframe_insert("location", frame=1)
    doldur(tas, "location", 2, kareler, [kamera_z(k) for k in kareler])
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 50
    co = bpy.data.objects.new("Kamera", cam)
    co.parent = tas
    co.location = (0, -9.4, 0.9)
    co.rotation_euler = (math.pi / 2 - math.atan2(0.9, 9.4), 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    for ad, yer_, en, byt, rk in [("Anahtar", (-3.2, -4.5, 5.0), 520, 3.0, (1, 0.95, 0.9)),
                                  ("Dolgu", (3.6, -4.0, -1.5), 230, 3.0, (0.6, 0.7, 1.0))]:
        a = bpy.data.lights.new(ad, "AREA")
        a.energy, a.size, a.color = en, byt, rk
        o = bpy.data.objects.new(ad, a)
        o.parent = tas
        o.location = yer_
        sc.collection.objects.link(o)
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = tas, "TRACK_NEGATIVE_Z", "UP_Y"
    return sc, karolar, izler


def doldur(o, yol, indeks, kareler, deger):
    """Doğrusal keyframe'ler (kare = k + 1)."""
    fc_doldur(o, yol, indeks, deger)
    fc = [f for f in fcurveler(o) if f.data_path == yol and f.array_index == indeks][0]
    v = []
    for k, d in zip(kareler, deger):
        v += [k + 1, d]
    fc.keyframe_points.foreach_set("co", v)
    fc.update()


def fcurveler(o):
    from dalga_topu import _fcurveler
    return _fcurveler(o)


def kare_ayarla(k, karolar, izler):
    """k. karenin duvar dalgası ve top izi (T'nin periyodik fonksiyonu)."""
    T = k / FPS
    vur = vuruslar(T, 1.1)
    kz = kamera_z(k)
    for o in karolar:
        x, _, z = o.location
        if abs(z - kz) > 5:
            continue
        c = [0.0, 0.0, 0.0]
        for d, n, vx, vz in vur:
            son = n == N - 1
            m = math.hypot(x - vx, z - vz)
            g = math.exp(-((m - 6.0 * d) / 0.38) ** 2) * math.exp(-d / (0.45 if son else 0.22)) * (1.5 if son else 0.5)
            r_ = colorsys.hsv_to_rgb((m * 0.22) % 1.0, 0.85, 1.0) if son else renk(n)
            for j in range(3):
                c[j] += g * r_[j]
        o.color = (*c, 1)
    for i, o in enumerate(izler):
        adim = IZ_SURE / IZ_N                      # kareye tam bölünsün: boncuklar dünyada sabit
        yas = (i + 1) * adim
        x, z = top(T - yas + SURE)
        o.location = (x, 0, z + D)
        o.scale = (max(0.02, (1 - yas / IZ_SURE) ** 0.8),) * 3
        son = min(vuruslar(T - yas, 1.0), default=None)
        o.color = (*(renk(son[1]) if son else (1, 1, 1)), 1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/dusus")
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
    sc, karolar, izler = sahne_kur(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    kareler = [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1)
    for k in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.frame_set(k)
        kare_ayarla(k - 1, karolar, izler)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
