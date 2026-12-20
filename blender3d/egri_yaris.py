"""
3D Shorts #13: "Eğri Rampa Yarışı" (Which one wins? #4) - aynı başlangıç ve aynı bitiş noktası
arasında dört farklı rampa: DÜZ (en kısa yol), HAFİF YAY, SİKLOİD ve DERİN ÇUKUR. Hangisi kazanır?

Fizik (brakistokron): yuvarlanan dolu küre için v = sqrt(10/7 * g * düşüş). Süre = ∫ ds / v.
Derin çukur hızlı başlar ve ilk %38'de öndedir; sikloid onu geçip kazanır (en hızlı iniş eğrisi);
düz rampa, en kısa yol olmasına rağmen açık ara son kalır (izleyicinin çoğu onu seçer: kanca).

Döngü: kazanandan sonra toplar küçülerek kaybolur, yenileri başlangıçta belirir; kare 1 = kare 241.

Kullanım:
    python3 blender3d/egri_yaris.py --cikti cikti/egri --onizleme --kareler 1,60,120,190,236
    python3 blender3d/egri_yaris.py --cikti cikti/egri
    python3 blender3d/montaj.py cikti/egri --video videolar/3d-13-egri-yaris.mp4 --yazi "WHICH RAMP\\nWINS?"
"""
import argparse
import bisect
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zigzag_yaris import fc_doldur, kutu, malzeme, malzeme_top, yumusak  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

L = 2.8           # yatay açıklık
H = 0.6           # başlangıç-bitiş yükseklik farkı
X0 = -1.4         # başlangıç x
RT = 0.13         # top yarıçapı
RAY = 0.04       # ray kalınlığı (yarıçap)
T_KAPI = 0.45
T_KAZANAN = 6.5   # sikloid bu anda bitirir (döngünün %81i); g buna göre ölçeklenir
T_KAYBOL = (7.25, 7.5)
T_BELIR = (7.55, 7.95)

# (ad, renk, eğri tipi, şerit tepe z)  - yukarıdan aşağı
SERITLER = [
    ("Kirmizi", (1.0, 0.12, 0.15), "derin", 5.4),
    ("Sari", (1.0, 0.75, 0.05), "duz", 3.95),
    ("Mavi", (0.1, 0.45, 1.0), "sikloid", 3.0),
    ("Yesil", (0.15, 0.85, 0.3), "yay", 1.55),
]


def _sikloid():
    lo, hi = 0.1, 2 * math.pi - 1e-3
    for _ in range(100):
        m = (lo + hi) / 2
        if (m - math.sin(m)) / (1 - math.cos(m)) > L / H:
            hi = m
        else:
            lo = m
    th = (lo + hi) / 2
    return th, H / (1 - math.cos(th))


TH, RS = _sikloid()


def egri(tip, u):
    """u in [0,1] -> (x, z) şeridin tepesine göre."""
    if tip == "duz":
        return u * L, -u * H
    if tip == "yay":
        return u * L, -u * H - 0.42 * math.sin(math.pi * u)
    if tip == "derin":
        return u * L, -u * H - 0.8 * math.sin(math.pi * u)
    th = u * TH
    return RS * (th - math.sin(th)), -RS * (1 - math.cos(th))


N = 4000


def noktalar(tip):
    return [egri(tip, i / N) for i in range(N + 1)]


def simule(tip, g):
    """[(t, s)] ve toplam yol: rayın üst yüzünde yuvarlanan top."""
    p = noktalar(tip)
    t, s = 0.0, 0.0
    out = [(0.0, 0.0)]
    for i in range(N):
        (x0, z0), (x1, z1) = p[i], p[i + 1]
        ds = math.hypot(x1 - x0, z1 - z0)
        v = math.sqrt(max(1e-12, 10 / 7 * g * (-(z0 + z1) / 2)))
        t += ds / v
        s += ds
        out.append((t, s))
    return out, s


def g_bul():
    """Sikloid tam (T_KAZANAN - T_KAPI) sn'de bitsin: t ∝ 1/sqrt(g)."""
    o, _ = simule("sikloid", 9.8)
    return 9.8 * (o[-1][0] / (T_KAZANAN - T_KAPI)) ** 2


G = None


def konum(tip, z_tepe, s, p, kum):
    """Yol s'deki top merkezi (x, z): rayın normaline göre ötelenmiş."""
    i = min(max(bisect.bisect(kum, s) - 1, 0), N - 1)
    (x0, z0), (x1, z1) = p[i], p[i + 1]
    seg = max(1e-12, kum[i + 1] - kum[i])
    u = min(1.0, max(0.0, (s - kum[i]) / seg))
    x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u
    dx, dz = (x1 - x0) / seg, (z1 - z0) / seg
    nx, nz = -dz, dx
    if nz < 0:
        nx, nz = -nx, -nz
    return X0 + x + nx * (RT + RAY), z_tepe + z + nz * (RT + RAY)


def hesapla():
    global G
    G = g_bul()
    sonuc = {}
    for ad, _, tip, zt in SERITLER:
        o, toplam = simule(tip, G)
        p = noktalar(tip)
        kum = [0.0]
        for i in range(N):
            kum.append(kum[-1] + math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]))
        ts = [a for a, _ in o]
        bitis = T_KAPI + o[-1][0]
        xb, zb = konum(tip, zt, toplam, p, kum)
        kareler, aci, onceki = [], 0.0, None
        for k in range(KARE + 1):
            T = k / FPS
            olc = 1.0
            if T < T_KAPI:
                x, z = konum(tip, zt, 0.0, p, kum)
            elif T < bitis:
                tt = T - T_KAPI
                j = min(bisect.bisect(ts, tt), len(o) - 1)
                (ta, sa), (tb, sb) = o[j - 1], o[j]
                s = sa + (sb - sa) * (tt - ta) / max(1e-12, tb - ta)
                x, z = konum(tip, zt, s, p, kum)
            else:
                # bitiş platformunda yavaşlayarak durur
                d = T - bitis
                x, z = xb + 0.32 * (1 - math.exp(-d / 0.18)), zb
            if T >= T_BELIR[0]:
                x, z = konum(tip, zt, 0.0, p, kum)
                olc = yumusak((T - T_BELIR[0]) / (T_BELIR[1] - T_BELIR[0]))
            elif T >= T_KAYBOL[0]:
                olc = 1 - yumusak((T - T_KAYBOL[0]) / (T_KAYBOL[1] - T_KAYBOL[0]))
            if onceki is not None and T < T_KAYBOL[0]:
                aci += math.hypot(x - onceki[0], z - onceki[1]) / RT
            onceki = (x, z)
            kareler.append((x, z, 0.0 if T >= T_BELIR[0] else aci, olc))
        sonuc[ad] = (kareler, bitis, o, p, kum)
    return sonuc


def ray(ad, tip, zt, mat):
    p = noktalar(tip)[::40] + [egri(tip, 1.0)]
    cu = bpy.data.curves.new(ad, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = RAY
    cu.bevel_resolution = 4
    sp = cu.splines.new("POLY")
    sp.points.add(len(p) - 1)
    for i, (x, z) in enumerate(p):
        sp.points[i].co = (X0 + x, 0.0, zt + z, 1)
    o = bpy.data.objects.new(ad, cu)
    o.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o)
    return o


def sahne_kur(carpan, ornek_sayi, veri):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek_sayi
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 3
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
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.02, 0.04, 0.08, 1)
    bg.inputs[1].default_value = 0.5
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]
    kazanan = min(veri, key=lambda a: veri[a][1])
    t_kaz = veri[kazanan][1]

    kutu("Duvar", (0, 0.4, 3.2), (4.6, 0.1, 7.6), malzeme("Duvar", (0.025, 0.03, 0.08), rough=0.6, coat=0.0),
         pah=0.0)
    beyaz = malzeme("Beyaz", (0.8, 0.84, 0.92), rough=0.2, coat=0.6)
    for ad, renk, tip, zt in SERITLER:
        rm = malzeme(f"Ray_{ad}", renk, rough=0.25, coat=0.8, emis=2.5)
        ray(f"Ray_{ad}", tip, zt, rm)
        # şeridin arka paneli (rengin koyu tonu) - şeritleri ayırır
        pm = malzeme(f"Panel_{ad}", tuple(0.025 * c + 0.008 for c in renk), rough=0.85, coat=0.0)
        alt = min(z for _, z in noktalar(tip)[::50])
        kutu(f"Panel_{ad}", (0, 0.25, zt + (alt + 0.35) / 2), (3.9, 0.05, 0.35 - alt + 0.25), pm, pah=0.02)
        # başlangıç platformu ve kapı
        kutu(f"Baslangic_{ad}", (X0 - 0.22, 0.0, zt - 0.04), (0.42, 0.22, 0.06), beyaz)
        kapi = kutu(f"Kapi_{ad}", (X0 + RT + 0.06, 0.0, zt + RT + 0.05), (0.035, 0.24, 0.3), beyaz)
        kapi.keyframe_insert("location", frame=1)
        kz = []
        for T in zamanlar:
            if T < T_KAPI:
                u = 0.0
            elif T < T_KAYBOL[0]:
                u = yumusak((T - T_KAPI) / 0.15)
            else:
                u = 1 - yumusak((T - T_KAYBOL[0]) / 0.5)
            kz.append(zt + RT + 0.05 + 0.42 * u)
        fc_doldur(kapi, "location", 2, kz)
        # bitiş platformu + parlayan bitiş çizgisi
        xb, zb = X0 + L, zt - H
        kutu(f"Bitis_{ad}", (xb + 0.25, 0.0, zb - 0.04), (0.5, 0.22, 0.06), beyaz)
        bm = malzeme(f"Cizgi_{ad}", renk, rough=0.2, coat=0.5, alfa_emis=True, carpan=10.0)
        cizgi = kutu(f"Cizgi_{ad}", (xb + 0.52, 0.0, zb + 0.15), (0.05, 0.24, 0.36), bm, pah=0.01)
        cizgi.color = (*renk, 0.08)
        cizgi.keyframe_insert("color", frame=1)
        par = []
        for T in zamanlar:
            p_ = 0.08
            if ad == kazanan and t_kaz <= T < T_KAYBOL[1]:
                p_ = (1.0 + 1.5 * math.exp(-(T - t_kaz) / 0.25))
                if T >= T_KAYBOL[0]:
                    p_ *= 1 - yumusak((T - T_KAYBOL[0]) / (T_KAYBOL[1] - T_KAYBOL[0]))
                p_ = max(p_, 0.08)
            par.append(p_)
        fc_doldur(cizgi, "color", 3, par)

        bpy.ops.mesh.primitive_uv_sphere_add(radius=RT, segments=40, ring_count=20)
        top = bpy.context.active_object
        top.name = f"Top_{ad}"
        bpy.ops.object.shade_smooth()
        top.data.materials.append(malzeme_top(f"Top_{ad}", renk))
        kareler = veri[ad][0]
        top.keyframe_insert("location", frame=1)
        top.keyframe_insert("rotation_euler", frame=1)
        top.keyframe_insert("scale", frame=1)
        fc_doldur(top, "location", 0, [q[0] for q in kareler])
        fc_doldur(top, "location", 1, [0.0] * len(kareler))
        fc_doldur(top, "location", 2, [q[1] for q in kareler])
        fc_doldur(top, "rotation_euler", 1, [q[2] for q in kareler])
        for j in range(3):
            fc_doldur(top, "scale", j, [q[3] for q in kareler])

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 50
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -10.8, 3.5)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.0, 3.4)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    for ad_, en, boy, konum_, rot in [
        ("Anahtar", 2200, 7, (-3.5, -7.0, 7.5), (50, 0, -25)),
        ("Dolgu", 700, 7, (4.5, -6.0, 1.5), (75, 0, 35)),
    ]:
        isik = bpy.data.lights.new(ad_, "AREA")
        isik.energy = en
        isik.size = boy
        io = bpy.data.objects.new(ad_, isik)
        io.location = konum_
        io.rotation_euler = tuple(math.radians(v) for v in rot)
        sc.collection.objects.link(io)
    return sc


def olaylar(veri):
    o = [{"kare": round(T_KAPI * FPS), "tur": "firlat"}]
    perde = {"Kirmizi": 523.25, "Sari": 783.99, "Mavi": 659.25, "Yesil": 587.33}
    for ad, _, tip, _ in SERITLER:
        # en dip noktadan geçiş: kısa nota (çukurun "vuuş" anı)
        _, _, oo, p, kum = veri[ad]
        i_dip = min(range(N + 1), key=lambda i: p[i][1])
        if 0 < i_dip < N:
            s_dip = kum[i_dip]
            t = next(tt for tt, s in oo if s >= s_dip)
            o.append({"kare": round((T_KAPI + t) * FPS), "tur": "nota", "nota": perde[ad], "uzunluk": 0.1})
    sirali = sorted(veri, key=lambda a: veri[a][1])
    for i, ad in enumerate(sirali):
        if veri[ad][1] >= T_KAYBOL[0]:
            continue
        k = round(veri[ad][1] * FPS)
        o.append({"kare": k, "tur": "final"} if i == 0 else
                 {"kare": k, "tur": "nota", "nota": [0, 880.0, 783.99, 659.25][i], "uzunluk": 0.3})
    o.append({"kare": round(T_BELIR[0] * FPS), "tur": "zip", "nota": 523.25})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/egri")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    veri = hesapla()
    print(f"  g = {G:.3f}")
    for ad in sorted(veri, key=lambda a: veri[a][1]):
        print(f"  {ad}: bitiş {veri[ad][1]:.3f} sn")
    for ad, v in veri.items():
        a0, a1 = v[0][0], v[0][KARE]
        assert max(abs(a0[i] - a1[i]) for i in (0, 1, 3)) < 1e-6, ad   # döngü kontrolü
    kaz = min(veri, key=lambda a: veri[a][1])
    assert kaz == "Mavi" and 0.8 <= veri[kaz][1] / SURE <= 0.95

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek, veri)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar(veri)}, f)
    if a.render_yok:
        return
    kareler = range(1, KARE + 1)
    if a.kareler:
        kareler = [int(k) for k in a.kareler.split(",")]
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
