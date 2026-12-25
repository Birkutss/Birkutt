"""
3D Shorts #22: "Son Küp" (Sığacak mı? #5, soğuk açılış / E3) - 5x5x5 metal çerçeveli kutu ağzına kadar
125 parlak şeker küple dolu açılır (ilk kare = en yoğun kare). Küpler havaya savrulur, kutunun üstünde
girdap gibi döner, sonra alttan üste kat kat "tık tık" yerlerine oturur. En üst katta tek boşluk kalır.
Altın son küp 45 derece yamuk iner, komşularının üstüne çarpıp seker (ıska), havada döner, hizalanır
ve milimetrik boşluğa oturur (doruk 7,65 sn, KALITE §11). İlk kare = son kare.

Zamanlama (8 sn):
  0,00-0,15 kutu dolu       0,15-1,30 patlama, küpler girdaba
  1,30-2,10 girdap          2,10-6,15 124 küp alttan üste oturur (yükselen notalar)
  6,30 altın küp yamuk iner; 6,95 komşulara çarpar, seker; 7,05-7,35 döner; 7,65 oturur

Kullanım:
    python3 blender3d/son_kup.py --cikti cikti/son_kup --onizleme --kareler 1,20,50,120,195,209,222,232
    python3 blender3d/son_kup.py --cikti cikti/son_kup --carpan 0.75 --ornek 20     (CPU)
    python3 blender3d/montaj.py cikti/son_kup --video videolar/3d-22-son-kup.mp4 --yazi "WILL THE LAST\\nCUBE FIT?"
"""
import argparse
import json
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from seker_kure import doldur, geri_cik, seker, yumusak, zamanlar  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

M = 5                     # kutu M x M x M
N = M ** 3                # 125 küp; son indeks (en üst kat ortası) altın küp
A = 0.36                  # küp kenarı
P = 0.40                  # yuva aralığı (boşluk 0,04: "milimetrik")
Z0 = -1.0                 # alt katın merkez yüksekliği

T_PATLA0 = 0.15
T_OTUR0, T_OTUR1 = 2.10, 6.15
GECIS = 0.65
T_SON0 = 6.30             # altın küp girdaptan ayrılır
T_UST = 6.72              # yamuk halde yuvanın üstünde
T_CARP = 6.95             # komşuların üstüne çarpar
T_TEPE = 7.25             # sekmenin tepesi
T_DON0, T_DON1 = 7.02, 7.38
T_TAMAM = 7.65

RENKLER = [  # alttan üste kat renkleri
    (1.0, 0.05, 0.25),
    (1.0, 0.42, 0.02),
    (0.15, 0.85, 0.25),
    (0.05, 0.5, 1.0),
    (0.6, 0.15, 1.0),
]
ALTIN = (1.0, 0.62, 0.05)
NOTALAR = [261.63, 293.66, 329.63, 392.0, 440.0]   # katlara pentatonik


# ----------------------------------------------------------------- yerleşim
def yuvalar():
    """Kat kat; her katta dıştan içe spiral sıra. Son yuva = en üst katın ortası."""
    spiral = []
    lo, hi = 0, M - 1
    while lo <= hi:
        for x in range(lo, hi + 1):
            spiral.append((x, lo))
        for y in range(lo + 1, hi + 1):
            spiral.append((hi, y))
        if lo < hi:
            for x in range(hi - 1, lo - 1, -1):
                spiral.append((x, hi))
            for y in range(hi - 1, lo, -1):
                spiral.append((lo, y))
        lo, hi = lo + 1, hi - 1
    out = []
    for k in range(M):
        for x, y in spiral:
            out.append(((x - (M - 1) / 2) * P, (y - (M - 1) / 2) * P, Z0 + k * P))
    return out


YUVA = yuvalar()
SON = N - 1
assert abs(YUVA[SON][0]) < 1e-9 and abs(YUVA[SON][1]) < 1e-9
Z_SON = YUVA[SON][2]

RNG = random.Random(22)
GH = [1.0 + 2.2 * (j + 0.5) / N for j in range(N)]
RNG.shuffle(GH)
GFAZ = [RNG.uniform(0, 2 * math.pi) for _ in range(N)]
TAKLA = [(RNG.uniform(-5, 5), RNG.uniform(-5, 5), RNG.uniform(-3, 3)) for _ in range(N)]


def kat(i):
    return int(round((YUVA[i][2] - Z0) / P))


def oturus(i):
    if i == SON:
        return T_TAMAM
    return T_OTUR0 + (T_OTUR1 - T_OTUR0) * i / (N - 2)


def kalkis(i):
    """Patlama üst kattan başlar."""
    return T_PATLA0 + 0.35 * (M - 1 - kat(i)) / (M - 1) + 0.04 * (i % 7) / 6


def girdap(i, t):
    h = GH[i]
    rho = 0.95 + 0.3 * math.sin(1.3 * h + GFAZ[i]) + 0.2 * (h - 1.0) / 2.2
    w = 2.6 / (0.6 + 0.35 * h)
    a = GFAZ[i] + w * t
    return (rho * math.cos(a), rho * math.sin(a), h + 0.08 * math.sin(2.1 * t + GFAZ[i]))


def silindirik(p):
    return math.hypot(p[0], p[1]), math.atan2(p[1], p[0]), p[2]


def karis(p, g, u):
    r1, a1, z1 = silindirik(p)
    r2, a2, z2 = silindirik(g)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    r = r1 + (r2 - r1) * u + 0.45 * math.sin(math.pi * min(1.0, max(0.0, u)))
    a = a1 + da * u
    z = z1 + (z2 - z1) * u + 0.6 * math.sin(math.pi * min(1.0, max(0.0, u)))
    return (r * math.cos(a), r * math.sin(a), z)


def karisim(i, t):
    """0 = yuvada, 1 = girdapta."""
    t0 = kalkis(i)
    t2 = oturus(i)
    t1 = t2 - GECIS
    if t < t0 or t >= t2:
        return 0.0
    if t < t0 + 1.0:
        return yumusak((t - t0) / 1.0)
    if t < t1:
        return 1.0
    return 1.0 - geri_cik((t - t1) / GECIS, 1.2)


def son_kup(t):
    """Altın küp: (konum, z dönüşü). t < T_SON0'da normal karışım kullanılır."""
    yx, yy, _ = YUVA[SON]
    z_ust = Z_SON + 1.25
    z_carp = Z_SON + A            # yamuk küp komşuların üstüne yaslanır
    z_tepe = Z_SON + A + 0.42
    if t < T_UST:
        u = yumusak((t - T_SON0) / (T_UST - T_SON0))
        g = girdap(SON, t)
        p = (g[0] + (yx - g[0]) * u, g[1] + (yy - g[1]) * u, g[2] + (z_ust - g[2]) * u)
        return p, math.radians(45) * u
    if t < T_CARP:                # serbest düşüş benzeri hızlanma
        s = (t - T_UST) / (T_CARP - T_UST)
        return (yx, yy, z_ust + (z_carp - z_ust) * s * s), math.radians(45)
    if t < T_TEPE:                # sekme (yavaşlayarak yükselir)
        s = (t - T_CARP) / (T_TEPE - T_CARP)
        z = z_carp + (z_tepe - z_carp) * (1 - (1 - s) ** 2)
    else:                         # yuvaya düşüş
        s = min(1.0, (t - T_TEPE) / (T_TAMAM - T_TEPE))
        z = z_tepe + (Z_SON - z_tepe) * s * s
    don = math.radians(45) * (1 - yumusak((t - T_DON0) / (T_DON1 - T_DON0)))
    return (yx, yy, z), don


def poz_don(i, t):
    """(konum, euler) - t, [0, SURE] içinde."""
    if i == SON and T_SON0 <= t < T_TAMAM:
        p, rz = son_kup(t)
        tk = TAKLA[i]
        w = 1.0 - yumusak((t - T_SON0) / (T_UST - T_SON0))   # taklayı bırakıp düzleşir
        return p, (tk[0] * T_SON0 * w, tk[1] * T_SON0 * w, rz + tk[2] * T_SON0 * w)
    u = karisim(i, t)
    y = YUVA[i]
    if u == 0.0:
        return y, (0.0, 0.0, 0.0)
    p = karis(y, girdap(i, t), u)
    tk = TAKLA[i]
    return p, (tk[0] * t * u, tk[1] * t * u, tk[2] * t * u)


def son_karisim_ok(t):
    """Altın küp girdapta kalmalı (T_SON0'a kadar karisim = 1)."""
    return karisim(SON, t)


def parilti(i, t):
    p = 1.7 if i == SON else 1.0     # altın küp hafif ışıldar: gözün takip ettiği nesne
    for d in (t - oturus(i), t + SURE - oturus(i)):
        if 0 <= d < 1.5:
            p += 1.8 * math.exp(-d / 0.16)
    for d in (t - T_TAMAM, t + SURE - T_TAMAM):
        if 0 <= d < 1.5:
            p += 1.2 * math.exp(-d / 0.22)
    return p


# ----------------------------------------------------------------- Blender
def kup_mesh():
    bpy.ops.mesh.primitive_cube_add(size=A, location=(0, 0, -100))
    o = bpy.context.active_object
    bv = o.modifiers.new("Pah", "BEVEL")
    bv.width = 0.035
    bv.segments = 3
    bpy.ops.object.modifier_apply(modifier="Pah")
    bpy.ops.object.shade_smooth()
    me = o.data
    bpy.data.objects.remove(o)
    return me


def metal(ad, renk, puruz=0.22):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = puruz
    return m


def cubuk(ad, a, b, r, mat, sc):
    ax, ay, az = a
    bx, by, bz = b
    L = math.dist(a, b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, vertices=16,
                                        location=((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2))
    o = bpy.context.active_object
    o.name = ad
    d = (bx - ax, by - ay, bz - az)
    if abs(d[0]) > 1e-9:
        o.rotation_euler = (0, math.radians(90), 0)
    elif abs(d[1]) > 1e-9:
        o.rotation_euler = (math.radians(90), 0, 0)
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()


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
    sc.cycles.max_bounces = 4
    sc.cycles.glossy_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.transmission_bounces = 1
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.025, 0.02, 0.05, 1)
    sc.world = w

    zemin_z = Z0 - A / 2 - 0.08
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, zemin_z - 0.06))
    zemin = bpy.context.active_object
    zm = bpy.data.materials.new("Zemin")
    zm.use_nodes = True
    zb = zm.node_tree.nodes["Principled BSDF"]
    zb.inputs["Base Color"].default_value = (0.03, 0.025, 0.055, 1)
    zb.inputs["Roughness"].default_value = 0.15
    zemin.data.materials.append(zm)

    # kutu: koyu taban plakası + parlak metal kenar çerçevesi
    yar = M * P / 2 + 0.03
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, zemin_z - 0.02))
    taban = bpy.context.active_object
    taban.scale = (2 * yar + 0.12, 2 * yar + 0.12, 0.08)
    tm = bpy.data.materials.new("Taban")
    tm.use_nodes = True
    tb = tm.node_tree.nodes["Principled BSDF"]
    tb.inputs["Base Color"].default_value = (0.06, 0.055, 0.09, 1)
    tb.inputs["Roughness"].default_value = 0.2
    tb.inputs["Coat Weight"].default_value = 1.0
    taban.data.materials.append(tm)

    km = metal("Cerceve", (0.95, 0.85, 0.7), 0.18)
    z_alt, z_ust = zemin_z + 0.02, Z0 + (M - 1) * P + A / 2 + 0.02
    r = 0.025
    kose = [(-yar, -yar), (yar, -yar), (yar, yar), (-yar, yar)]
    for j, (x, y) in enumerate(kose):
        cubuk(f"Dikme{j}", (x, y, z_alt), (x, y, z_ust), r, km, sc)
        x2, y2 = kose[(j + 1) % 4]
        cubuk(f"AltKenar{j}", (x, y, z_alt), (x2, y2, z_alt), r, km, sc)
        cubuk(f"UstKenar{j}", (x, y, z_ust), (x2, y2, z_ust), r, km, sc)

    mats = [seker(f"Seker{k}", c) for k, c in enumerate(RENKLER)]
    altin = seker("Altin", ALTIN)
    ab = altin.node_tree.nodes["Principled BSDF"]
    ab.inputs["Base Color"].default_value = (1.0, 0.72, 0.18, 1)
    ab.inputs["Metallic"].default_value = 0.55
    ab.inputs["Roughness"].default_value = 0.1
    me = kup_mesh()

    TT = zamanlar()
    for i in range(N):
        o = bpy.data.objects.new(f"Kup{i}", me)
        sc.collection.objects.link(o)
        if not o.data.materials:
            o.data.materials.append(None)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = altin if i == SON else mats[kat(i)]
        o.color = (1, 1, 1, 1)
        o.keyframe_insert("location", frame=1)
        o.keyframe_insert("rotation_euler", frame=1)
        o.keyframe_insert("color", frame=1)
        pd = [poz_don(i, min(SURE, max(0.0, t)) if 0 <= t <= SURE else t % SURE) for t in TT]
        for j in range(3):
            doldur(o, "location", j, [x[0][j] for x in pd])
            doldur(o, "rotation_euler", j, [x[1][j] for x in pd])
        doldur(o, "color", 3, [parilti(i, t % SURE) for t in TT])

    for ad, en, boy, konum, rot, renk in [
        ("Anahtar", 900, 4.0, (-4.5, -6.0, 6.0), (55, 0, -35), (1.0, 0.94, 0.88)),
        ("Dolgu", 350, 5.0, (5.5, -4.0, 2.0), (75, 0, 55), (0.85, 0.9, 1.0)),
        ("Arka", 700, 3.0, (0.0, 6.0, 5.0), (-50, 0, 180), (0.8, 0.75, 1.0)),
        ("Ust", 350, 3.0, (0.0, 0.0, 8.0), (0, 0, 0), (1.0, 1.0, 1.0)),
    ]:
        li = bpy.data.lights.new(ad, "AREA")
        li.energy, li.size, li.color = en, boy, renk
        lo = bpy.data.objects.new(ad, li)
        lo.location = konum
        lo.rotation_euler = tuple(math.radians(v) for v in rot)
        lo.visible_camera = False
        sc.collection.objects.link(lo)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 58
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = (0.0, 0.0, 1.1)
    co.location = (0.0, -8.6, 4.4)
    d = [hedef[k] - co.location[k] for k in range(3)]
    co.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, 0)
    return sc


# ----------------------------------------------------------------- ses
def olaylar():
    k = lambda t: round((t % SURE) * FPS) % KARE  # noqa: E731
    out = []
    for i in range(N - 1):
        if i % 2 == 0 or i % 25 == 24:
            out.append({"kare": k(oturus(i)), "tur": "tik", "nota": NOTALAR[kat(i)] * 4, "guc": 0.9})
    out.append({"kare": k(T_PATLA0 + 0.05), "tur": "firlat"})
    for j, t in enumerate([1.0 + 0.45 * n for n in range(3)]):
        out.append({"kare": k(t), "tur": "tik", "nota": NOTALAR[(j * 2) % 5] * 2, "guc": 0.8})
    out.append({"kare": k(6.45), "tur": "tik", "nota": 1568.0, "guc": 0.7})
    out.append({"kare": k(T_CARP), "tur": "bonk"})
    out.append({"kare": k(T_DON0 + 0.12), "tur": "tik", "nota": 1318.5, "guc": 0.6})
    out.append({"kare": k(T_TAMAM), "tur": "final"})
    return sorted(out, key=lambda o: o["kare"])


# ----------------------------------------------------------------- denetim
def denetle():
    for i in range(N):
        a, b = poz_don(i, 0.0), poz_don(i, SURE)
        for x, y in zip(a[0] + a[1], b[0] + b[1]):
            assert abs(x - y) < 1e-6, (i, a, b)
        assert abs(parilti(i, 0.0) - parilti(i, SURE)) < 0.05
    assert 0.3 <= SURE - T_TAMAM <= 0.6
    # altın küp girdaptan ayrılırken karışımı 1 olmalı (sıçrama yok)
    assert son_karisim_ok(T_SON0 - 1e-6) == 1.0
    p0, _ = poz_don(SON, T_SON0 - 1e-4)
    p1, _ = poz_don(SON, T_SON0 + 1e-4)
    assert math.dist(p0, p1) < 0.01, (p0, p1)
    p2, _ = poz_don(SON, T_TAMAM - 1e-4)
    assert math.dist(p2, YUVA[SON]) < 0.01
    # yamuk küp çapraz genişliği yuvaya sığmaz (ıska inandırıcı), düz küp sığar
    assert A * math.sqrt(2) > P and A < P
    # kadraj (kabaca): |x|,|y| < 2.1 ve z < 4.2
    for t in [1.5, 2.0, 4.0, 6.0]:
        for i in range(N):
            (x, y, z), _ = poz_don(i, t)
            assert abs(x) < 2.1 and abs(y) < 2.3 and z < 4.2, (i, t, x, y, z)
    # yuvaya inen küp: kendi katının üstündeki katlar boş (yoldaki çarpışma yok, sırayla oturur)
    for i in range(N - 1):
        assert oturus(i) <= oturus(i + 1)
    ola = olaylar()
    kl = sorted({o["kare"] for o in ola})
    araliklar = [b - a for a, b in zip(kl, kl[1:])] + [kl[0] + KARE - kl[-1]]
    assert max(araliklar) <= FPS, araliklar
    print(f"  küp {N}, olay {len(ola)}, en uzun sessizlik {max(araliklar)} kare, son yuva z={Z_SON:.2f}")
    return ola


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/son_kup")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=128)
    p.add_argument("--carpan", type=float, default=1.0)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    ola = denetle()
    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": ola}, f)
    kareler = range(1, KARE + 1)
    if a.kareler:
        kareler = [int(x) for x in a.kareler.split(",")]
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
