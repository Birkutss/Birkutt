"""
3D Shorts: "Balın ne kadarı akmalı?" (F3 akışkanlık, %0 -> %100) - gözlü pankek kulelerine sırayla daha akışkan bal dökülür.

%0 kalıp gibi dikilir, %25 ve %50 tepede yığılır, %75 yarı yolda kalır, %100 bütün katları kaplayıp tabağa iner (doruk).
Balın nereye kadar aktığı bal_fizik.py benzetiminden gelir; denetle() merdiveni doğrular. Sonda kamera ilk kulenin kopyasına savrulur.

Kullanım:
    python3 blender3d/bal_pankek.py --cikti cikti/bal --onizleme --kareler 1,40,100
    PIXELDROP_CPU=1 python3 blender3d/bal_pankek.py --cikti cikti/bal --carpan 0.75 --ornek 16
    python3 blender3d/montaj.py cikti/bal --video videolar/3d-37-bal-pankek.mp4 --yazi-y 0.05 --yazi "HOW RUNNY TO\\nCOVER THEM ALL?"
"""
import argparse
import hashlib
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bal_fizik as F  # noqa: E402
import gpu_ayar  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from ziplama_yuzde import kutu, sabitle  # noqa: E402

FPS = 30
P = 5.4
ON = 4                          # tur başında bal bu kadar karedir akıyor (ilk karede görünür)
SAV = 9
YUZDE = [0, 25, 50, 75, 100]
UZ = [62, 62, 64, 78, None]
RENK = [(0.95, 0.03, 0.08), (1.0, 0.25, 0.01), (0.02, 0.45, 0.10), (0.01, 0.30, 0.95), (0.50, 0.04, 0.85)]
PRI = F.PAN


def _sim():
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cikti", "bal_sim")
    os.makedirs(d, exist_ok=True)
    iz = hashlib.md5(open(F.__file__, "rb").read()).hexdigest()[:10]
    out = []
    for y, u in zip(YUZDE, UZ):
        f = os.path.join(d, f"{iz}_{y}.npz")
        if not os.path.exists(f):
            ks, _ = F.benzet(y, ((u or 110) + ON + 14) / FPS)
            np.savez_compressed(f, *ks)
        z = np.load(f)
        out.append([z[f"arr_{q}"] for q in range(len(z.files))])
    return out


SIM = _sim()


def tabak(Q):
    """Balın tabağa indiği yönlerin oranı."""
    s = Q[(Q[:, 2] < 0.13) & (np.hypot(Q[:, 0], Q[:, 1]) > 1.12)]
    return len(set(((np.arctan2(s[:, 1], s[:, 0]) / math.pi + 1) * 18).astype(int))) / 36 if len(s) else 0.0


INIS = next((q for q, Q in enumerate(SIM[-1]) if tabak(Q) >= 0.9), len(SIM[-1]) - 1)
KAP = [[next((q for q, Q in enumerate(s) if len(Q) and F.kaplama(Q)[4 - j] >= 0.6), None) for j in range(5)] for s in SIM]
DEGME = next(q for q, Q in enumerate(SIM[0]) if len(Q) and Q[:, 2].min() < F.UST + 0.08)
UZUN = UZ[:-1] + [INIS - ON + 17]
BAS = [sum(UZUN[:i]) for i in range(6)]
KARE = BAS[-1]
SURE = KARE / FPS
DORUK = BAS[4] + INIS - ON


def kam_x(k):
    i = max(q for q in range(5) if BAS[q] <= min(k, KARE - 1))
    u = (k - (BAS[i + 1] - SAV)) / SAV
    return (i + (u * u * (3 - 2 * u) if u > 0 else 0)) * P


def denetle():
    n = [sum(q is not None and q <= u + ON for q in k) for k, u in zip(KAP, UZUN)]
    print("[denetim] kaplanan kat:", dict(zip(YUZDE, n)), "tabak:", [round(tabak(s[min(len(s) - 1, u + ON)]), 2) for s, u in zip(SIM, UZUN)])
    print("[denetim] kaplanma kareleri", KAP, "değme", DEGME)
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    print(f"[denetim] {KARE} kare {SURE:.2f} sn, doruk {DORUK / FPS:.2f}, en uzun sessizlik {ara} kare")
    assert n[0] == 0 and all(b >= a for a, b in zip(n, n[1:])) and n[3] < 5 and n[4] == 5, n
    assert ara <= FPS and 0.3 <= (KARE - DORUK) / FPS <= 0.65


def olaylar():
    o = []
    nota = [523.25, 587.33, 659.25, 783.99, 880.0]
    for i, b in enumerate(BAS[:5]):
        o.append({"kare": b, "tur": "sikis"})
        d = b + DEGME - ON
        if i == 0:
            o += [{"kare": d, "tur": "bonk"}, {"kare": d + 1, "tur": "cam", "nota": 392.0}, {"kare": d + 24, "tur": "ahsap", "nota": 330.0}]
        else:
            o += [{"kare": d, "tur": "jole", "nota": 330.0 - 40 * i}, {"kare": d + 13, "tur": "jole", "nota": 294.0 - 34 * i, "guc": 0.7}]
        for j, q in enumerate(KAP[i]):
            if q is not None and q - ON < UZUN[i] - SAV:
                o += [{"kare": b + q - ON, "tur": "cam", "nota": nota[j]}, {"kare": b + q - ON + 2, "tur": "tik", "nota": nota[j] * 1.5}]
        if i < 4:
            o += [{"kare": b + 40, "tur": "nota", "nota": 392.0 - 45 * (3 - i)}, {"kare": BAS[i + 1] - SAV, "tur": "firlat"}]
    o += [{"kare": DORUK, "tur": "final"}, {"kare": DORUK, "tur": "jole", "nota": 130.8}, {"kare": KARE - SAV, "tur": "firlat"}]
    return sorted((q for q in o if 0 <= q["kare"] < KARE), key=lambda q: q["kare"])


def yuzey(Q, dx=0.045, esik=0.20):
    """Parçacıklardan yüzey ağı (naif surface nets): köşeler ve dörtgenler."""
    lo = Q.min(0) - 5 * dx
    n = np.ceil((Q.max(0) + 5 * dx - lo) / dx).astype(int) + 1
    g = (Q - lo) / dx
    i = g.astype(int)
    f = g - i
    A = np.zeros(n)
    for a in range(8):
        o = np.array([a & 1, a >> 1 & 1, a >> 2])
        w = np.prod(np.where(o, f, 1 - f), axis=1)
        q = i + o
        A += np.bincount(np.ravel_multi_index(q.T, n), w, minlength=A.size).reshape(n)
    A = gaussian_filter(A, 1.4) / (dx / (F.DX * 0.44)) ** 3 - esik
    ic = A > 0
    kose = [ic[a:n[0] - 1 + a, b:n[1] - 1 + b, c:n[2] - 1 + c] for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    top = sum(k.astype(int) for k in kose)
    akt = (top > 0) & (top < 8)
    I = np.argwhere(akt)
    no = -np.ones(akt.shape, int)
    no[akt] = np.arange(len(I))
    P_, say = np.zeros((len(I), 3)), np.zeros(len(I))
    for e in range(3):
        for b in (0, 1):
            for c in (0, 1):
                o0 = np.insert([b, c], e, 0)
                o1 = np.insert([b, c], e, 1)
                a0, a1 = A[tuple((I + o0).T)], A[tuple((I + o1).T)]
                m = (a0 > 0) != (a1 > 0)
                t = np.where(m, a0 / np.where(a0 == a1, 1, a0 - a1), 0)
                P_ += np.where(m[:, None], o0 + t[:, None] * (o1 - o0), 0)
                say += m
    V = lo + (I + P_ / say[:, None]) * dx
    yuz = []
    for e in range(3):
        b, c = (e + 1) % 3, (e + 2) % 3
        s0 = [slice(1, m - 1) for m in n]
        s1 = list(s0)
        s1[e] = slice(2, n[e])
        a0, a1 = ic[tuple(s0)], ic[tuple(s1)]
        for yon, m in ((0, a0 & ~a1), (1, ~a0 & a1)):
            q = np.argwhere(m) + 1
            eb, ec = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[c]
            d = np.stack([no[tuple((q - x).T)] for x in (eb + ec, ec, 0 * eb, eb)], 1)
            yuz.append(d[:, ::-1] if yon else d)
    return V, np.concatenate(yuz)


def bal_agi(Q, mat):
    V, Y = yuzey(Q)
    me = bpy.data.meshes.new("Bal")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(Y.size)
    me.loops.foreach_set("vertex_index", Y.ravel().astype(np.int32))
    me.polygons.add(len(Y))
    me.polygons.foreach_set("loop_start", np.arange(0, Y.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(Y), bool))
    me.materials.append(mat)
    return me


def kure(ad, r, yer, mat, olcek=(1, 1, 1), ust=None, seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=yer)
    o = bpy.context.active_object
    o.name, o.scale = ad, olcek
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    o.parent = ust
    return o


def torna(ad, prof, mats, sec=None, N=96, ust=None):
    """(r, z) çizgisini z ekseninde döndürür."""
    v = [(r * math.cos(2 * math.pi * q / N), r * math.sin(2 * math.pi * q / N), z) for r, z in prof for q in range(N)]
    f = [(h * N + q, h * N + (q + 1) % N, (h + 1) * N + (q + 1) % N, (h + 1) * N + q) for h in range(len(prof) - 1) for q in range(N)]
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    for i, p in enumerate(me.polygons):
        p.use_smooth = True
        p.material_index = sec(i // N) if sec else 0
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = ust
    return o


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
    sc.render.resolution_x, sc.render.resolution_y = int(1080 * carpan), int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.90, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    sc.world = w
    m = {k: malzeme(k, *a) for k, a in {
        "bal": ((1.0, 0.27, 0.0), 0.07, 1.0, 0.03), "yan": ((0.98, 0.62, 0.26), 0.6, 0.05), "ust": ((0.58, 0.20, 0.035), 0.5, 0.15),
        "tabak": ((0.92, 0.95, 1.0), 0.12, 1.0), "kapak": ((0.95, 0.03, 0.06), 0.2, 1.0), "sise": ((1.0, 0.40, 0.0), 0.12, 1.0, 0.03),
        "beyaz": ((0.95, 0.95, 0.95), 0.2, 1.0, 0.1), "siyah": ((0.004, 0.004, 0.006), 0.12, 1.0), "isilti": ((1, 1, 1), 0.3, 0.0, 2.0),
        "pembe": ((1.0, 0.18, 0.20), 0.6, 0.0), "duvar": ((0.17, 0.07, 0.52), 0.7, 0.0), "nokta": ((0.27, 0.13, 0.68), 0.7, 0.0),
        "masa": ((0.95, 0.80, 0.62), 0.35, 0.5)}.items()}
    b = m["bal"].node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.25
    b.inputs["Subsurface Radius"].default_value = (0.30, 0.12, 0.02)

    kutu("Duvar", (80, 0.2, 30), (2.5 * P, 4.6, 4), m["duvar"], 0.01)
    n0 = kure("Nokta", 0.42, (0, 4.5, -50), m["nokta"], (1, 0.12, 1), seg=32)
    ad = P / 4
    for a in range(-8, 32):
        for c in range(-3, 10):
            q = n0.copy()
            sc.collection.objects.link(q)
            q.location = ((a + 0.5 * (c % 2)) * ad, 4.5, c * 1.05 - 0.2)
    kutu("Masa", (80, 7.0, 0.30), (2.5 * P, 1.1, -0.27), m["masa"], 0.08)
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)

    bal, goz = [], []
    for i in range(6):
        t = i % 5
        kay = KARE if i == 5 else 0
        kok = bpy.data.objects.new("Kule", None)
        sc.collection.objects.link(kok)
        kok.location = (i * P, 0, 0)
        torna("Tabak", [(0.001, -0.10), (1.0, -0.10), (1.55, -0.06), (2.05, 0.10), (2.09, 0.14), (2.05, 0.155), (1.72, 0.03), (1.55, 0.0), (0.001, 0.0)][::-1], [m["tabak"]], ust=kok)
        for cx, cy, r, z0, h in PRI:
            pr = [(0.001, z0)] + [(r - h / 2 + h / 2 * math.sin(a), z0 + h / 2 - h / 2 * math.cos(a)) for a in np.linspace(0, math.pi, 17)] + [(0.001, z0 + h)]
            torna("Pankek", pr, [m["yan"], m["ust"]], lambda q: int(q < 5 or q > 12), ust=kok).location = (cx, cy, 0)
        # yüz: kulenin önünde, 3. ve 4. katta
        yuz = bpy.data.objects.new("Yuz", None)
        sc.collection.objects.link(yuz)
        yuz.parent = kok
        kpk, beb = [], []
        for sg in (-1, 1):
            kure("Goz", 0.235, (sg * 0.36, -1.05, 0.90), m["beyaz"], (1, 0.75, 1.12), yuz)
            q = kure("Bebek", 0.130, (sg * 0.345, -1.195, 0.90), m["siyah"], (1, 0.5, 1.1), yuz)
            s = kure("Isilti", 0.040, (sg * 0.345 + 0.045, -1.262, 0.96), m["isilti"], ust=yuz, seg=16)
            beb += [q, s]
            kpk.append(kure("Kapak", 0.246, (sg * 0.36, -1.05, 0.90), m["bal"], (1, 0.76, 1.12), yuz))
            kure("Yanak", 0.10, (sg * 0.66, -0.98, 0.56), m["pembe"], (1, 0.35, 0.75), yuz, 24)
        agiz = kure("Agiz", 0.085, (0, -1.14, 0.50), m["siyah"], (1.2, 0.4, 0.8), yuz, 24)
        oncu = KAP[t][1]                                  # bal gözlere ulaşınca gözler kapanır, dorukta açılır
        for k in range(-1, KARE + 1):
            f = k - BAS[t] - kay + ON
            kapali = oncu is not None and oncu + 1 <= f < (INIS if t == 4 else 999)
            u = max(0.0, 1 - min(1.0, max(0.0, (f - 26) / 6)))        # önce yukarı, sonra kameraya bakar
            for o in kpk:
                o.scale = (1, 0.76, 1.12) if kapali else (0.001,) * 3
                o.keyframe_insert("scale", frame=k + 1)
            for j, o in enumerate(beb):
                bz = 0.90 if j % 2 == 0 else 0.96
                o.location.z = bz + 0.085 * u
                o.keyframe_insert("location", index=2, frame=k + 1)
                o.hide_render = kapali
                o.keyframe_insert("hide_render", frame=k + 1)
            sev = 1.7 if t == 4 and f >= INIS else 1.0 + 0.5 * u
            agiz.scale = (1.2 if sev < 1.6 else 1.9, 0.4, 0.8 * sev)
            agiz.keyframe_insert("scale", frame=k + 1)
        for o in kpk + beb + [agiz]:
            sabitle(o, "CONSTANT" if o in kpk else "LINEAR")
        goz.append(yuz)
        # bal şişesi: ağzı aşağıda, döker ve yukarı kaçar
        sise = bpy.data.objects.new("Sise", None)
        sc.collection.objects.link(sise)
        sise.parent = kok
        z = F.ZA
        torna("Kapak", [(0.36, z + 0.02), (0.47, z), (0.52, z + 0.05), (0.60, z + 0.42), (0.80, z + 0.50), (0.84, z + 0.55), (0.84, z + 0.82), (0.80, z + 0.86)], [m["kapak"]], ust=sise)
        gv = torna("Govde", [(0.78, z + 0.84), (0.98, z + 0.98), (1.06, z + 1.2), (1.02, z + 1.55), (1.06, z + 1.95), (1.04, z + 2.6), (0.8, z + 2.9), (0.001, z + 3.0)], [m["sise"]], ust=sise)
        dk = F.SA * FPS
        for k in range(-1, KARE + 1):
            f = k - BAS[t] - kay + ON
            u = max(0.0, (f - dk - 2) / 9)
            sise.location = (F.PAN[-1, 0], 0, 5.0 * u * u if f > 0 else 0)
            q = 0.10 * math.sin(math.pi * min(1.0, max(0.0, f / dk)))
            gv.scale = (1 - q, 1 - q, 1)
            sise.keyframe_insert("location", frame=k + 1)
            gv.keyframe_insert("scale", frame=k + 1)
        sabitle(sise, "LINEAR")
        sabitle(gv, "LINEAR")
        # yüzde: masanın ön yüzündeki renkli levha
        r = malzeme(f"Renk{i}", RENK[t], rough=0.35, coat=0.6, emis=0.06)
        kutu("Levha", (P - 0.35, 0.25, 1.75), (i * P, -2.42, -1.18), r, 0.12)
        c = bpy.data.curves.new("Yuzde", "FONT")
        c.body, c.font, c.size, c.extrude, c.bevel_depth, c.bevel_resolution = f"{YUZDE[t]}%", font, 1.62, 0.06, 0.03, 3
        c.align_x, c.align_y = "CENTER", "CENTER"
        c.materials.append(m["beyaz"])
        o = bpy.data.objects.new("Yuzde", c)
        sc.collection.objects.link(o)
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (i * P, -2.62, -1.18)
        o = bpy.data.objects.new("Bal", bpy.data.meshes.new("Bos"))
        sc.collection.objects.link(o)
        o.location = (i * P, 0, 0)
        bal.append(o)
    kutu("MasaAlt", (80, 0.3, 3), (2.5 * P, -2.2, -1.9), m["masa"], 0.02)

    # doruk: konfeti
    rng = random.Random(4)
    km = [malzeme(f"Kn{j}", c, rough=0.3, emis=0.4) for j, c in enumerate(RENK + [(1.0, 0.75, 0.05)])]
    for q in range(90):
        o = kutu("Konfeti", (0.085, 0.085, 0.02), (0, 0, -50), km[q % 6], 0.005)
        a, h = rng.uniform(0, 6.283), rng.uniform(1.5, 4.5)
        don = [rng.uniform(-11, 11) for _ in range(3)]
        for k in range(DORUK - 1, KARE + 1):
            d = max(0.0, (k - DORUK) / FPS)
            o.location = (4 * P + (0.5 + h * d) * math.cos(a), -0.4 + 0.6 * math.sin(a), 1.7 + h * (0.6 + abs(math.sin(a))) * d - 4 * d * d)
            o.rotation_euler = [z * d for z in don]
            o.scale = (0.001 if d <= 0 else 1.0,) * 3
            for yo in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(yo, frame=k + 1)
        sabitle(o, "LINEAR")

    kok = bpy.data.objects.new("KamKok", None)
    sc.collection.objects.link(kok)
    for k in range(-1, KARE + 1):
        kok.location = (kam_x(max(k, 0)), 0, 0.62)
        kok.keyframe_insert("location", frame=k + 1)
    sabitle(kok, "LINEAR")

    def bak(o):
        o.parent = kok
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = kok, "TRACK_NEGATIVE_Z", "UP_Y"
    for yer, enerji, boyut, renk in (((-4.0, -6.0, 6.5), 760, 2.4, (1, 0.95, 0.88)), ((5, -7, 1), 260, 4, (0.85, 0.85, 1)), ((3.0, 3.4, 5.0), 110, 2, (1, 0.7, 0.5))):
        l = bpy.data.lights.new("Isik", "AREA")
        l.energy, l.size, l.color = enerji, boyut, renk
        o = bpy.data.objects.new("Isik", l)
        sc.collection.objects.link(o)
        o.location = yer
        bak(o)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 66
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    co.location = (0, -17.0, 2.6)
    bak(co)
    sc.camera = co
    return sc, bal, m["bal"]


def bal_guncelle(bal, mat, k):
    """k (0 tabanlı) karesinde görünen kulelerin balını kurar."""
    x = kam_x(k) / P
    for i, o in enumerate(bal):
        t, f = i % 5, k - BAS[i % 5] - (KARE if i == 5 else 0) + ON
        Q = SIM[t][min(max(f, 0), len(SIM[t]) - 1)]
        o.hide_render = f < 1 or abs(i - x) > 1.3 or not len(Q)
        if not o.hide_render:
            eski = o.data
            o.data = bal_agi(Q, mat)
            bpy.data.meshes.remove(eski)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/bal")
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
    sc, bal, mat = sahne_kur(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    for k in [int(q) for q in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.frame_set(k)
        bal_guncelle(bal, mat, k - 1)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
