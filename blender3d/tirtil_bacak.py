"""
3D Shorts: "Kaç bacakla tırmanır?" (F1 şekil merdiveni) - aynı tırtıl her düşüşte daha çok bacak çıkarır (0, 2, 4, 8, 16)
ve gittikçe dikleşen peynir duvara yeniden saldırır. 8 bacakla kenara çok yaklaşıp kayar, 16 bacakla çileğe ulaşır (doruk).
Kaç bacağın nereye çıktığı tirtil_fizik.py benzetiminden gelir. Sonda kamera sahnenin başındaki kopyasına savrulur (döngü).

Kullanım:
    python3 blender3d/tirtil_bacak.py --cikti cikti/tirtil --onizleme --kareler 1,40,100
    PIXELDROP_CPU=1 python3 blender3d/tirtil_bacak.py --cikti cikti/tirtil --carpan 0.75 --ornek 16
    python3 blender3d/montaj.py cikti/tirtil --video videolar/3d-36-tirtil-bacak.mp4 --yazi-y 0.06 --yazi "HOW MANY LEGS\\nTO CLIMB IT?"
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
import tirtil_fizik as F  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from kac_kose import prizma  # noqa: E402
from tirtil_fizik import BACAK, FPS, NSEG, S0, SP, aci, nokta  # noqa: E402
from ziplama_yuzde import kutu, sabitle  # noqa: E402

P = 11.0                       # sahne kopyasının uzaklığı
RG, RB = 0.255, 0.36           # boğum ve baş yarıçapı
LIFT = 0.20                    # bacaklı gövdenin yerden yüksekliği
FILIZ = 11                     # bacakların çıkma süresi (kare)
SAV, KUTLA = 9, 6              # son savrulma ve öncesindeki kutlama (kare)
RENK = [(0.95, 0.02, 0.06), (1.0, 0.22, 0.0), (0.42, 0.05, 0.95), (0.0, 0.30, 0.95), (0.01, 0.50, 0.08)]

TUR, POZ, OLAY = [], [], []     # tur: (n, ilk kare, koşu başı, bitiş)


def _kur():
    k = 0
    sonlar = S0
    for i, n in enumerate(BACAK):
        bas = k
        if i:
            for q in range(FILIZ):                      # düştüğü yerde yeni bacaklar çıkar
                u = q / FILIZ
                s = sonlar + (S0 - sonlar) * u * u * (3 - 2 * u)
                POZ.append(dict(n=n, onceki=BACAK[i - 1], u=u, s=s, v=0.0, ayak=None, hal="filiz", t=q / FPS))
                k += 1
            OLAY.append((bas + 4, "filiz", i))
        kare, olay, neden, tepe, sonlar = F.tur(n, S0, F.V0.get(n, 1.0))
        birak = next((t for t, a, _ in olay if a == "birak"), 1e9)
        for q, (s, v, ayak) in enumerate(kare):
            hal = "kay" if q / FPS >= birak or v < -0.5 else "kos"
            POZ.append(dict(n=n, onceki=n, u=1.0, s=s, v=v, ayak=ayak, hal=hal, t=q / FPS))
        for t, a, b in olay:
            OLAY.append((k + round(t * FPS), a, (i, b)))
        TUR.append((n, bas, k, k + len(kare), neden, tepe))
        k += len(kare)
    doruk = k - 1
    for q in range(KUTLA + SAV):
        POZ.append(dict(POZ[doruk], hal="kutla", t=q / FPS))
    return doruk, len(POZ)


DORUK, KARE = _kur()
SURE = KARE / FPS


def poz(k):
    """k<0: ilk turun hamleye başlamadan önceki hali (sondaki kopya için)."""
    if k >= 0:
        return POZ[min(k, KARE - 1)]
    return dict(POZ[0], s=max(S0 - 0.22, S0 + F.V0[0] * k / FPS))


def kam_x(k):
    s = POZ[min(k, KARE - 1)]["s"]
    u = max(0.0, min(1.0, (s - 3.9) / 4.6))
    return 2.30 + 2.75 * u * u * (3 - 2 * u)


def _kamera():
    x, vx, yol = kam_x(0), 0.0, []
    for k in range(KARE):
        a = 60 * (kam_x(k) - x) - 15 * vx               # yumuşak izleme (kritik sönümlü yay)
        vx += a / FPS
        x += vx / FPS
        yol.append(x)
    b0 = yol[KARE - SAV]
    for q in range(SAV + 1):
        u = q / SAV
        yol[KARE - SAV + q:] = [b0 + (P + kam_x(0) - b0) * u * u * (3 - 2 * u)]
    return yol


KAM = _kamera()


def denetle():
    for n, a, b, c, neden, tepe in TUR:
        x, z = nokta(tepe)
        print(f"[denetim] {n} bacak: {a / FPS:.2f}-{c / FPS:.2f} sn, {neden}, tepe z={z:.2f}")
    zs = [nokta(t[5])[1] for t in TUR]
    assert all(b > a + 0.3 for a, b in zip(zs, zs[1:])), zs
    assert [t[4] for t in TUR] == ["dustu"] * 4 + ["tepe"]
    assert abs(KAM[-1] - P - KAM[0]) < 1e-6
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    print(f"[denetim] {KARE} kare {SURE:.2f} sn, doruk {DORUK / FPS:.2f}, en uzun sessizlik {ara} kare")
    assert ara <= FPS and 0.3 <= (KARE - DORUK) / FPS <= 0.65 and 14 <= SURE <= 25


def olaylar():
    taban = [0, 261.6, 329.6, 392.0, 523.25]
    dizi = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]
    o, son = [], -9
    for k, a, b in sorted(OLAY, key=lambda q: q[0]):
        if a == "adim":
            i = b[0]
            p = POZ[min(k, KARE - 1)]
            if p["hal"] == "kos" and k - son >= (3 if BACAK[i] < 8 else 2):
                y = min(10, int(max(0.0, nokta(p["s"])[1]) * 2.1))      # yükseldikçe nota yükselir
                o.append({"kare": k, "tur": "tik", "nota": taban[i] * 2 ** (dizi[y] / 12), "guc": 0.8})
                son = k
        elif a == "birak":
            o += [{"kare": k, "tur": "firlat"}, {"kare": k + 5, "tur": "sikis"}]
        elif a == "minder":
            o += [{"kare": k, "tur": "bonk"}, {"kare": k + 3, "tur": "jole", "nota": 196.0}]
        elif a == "filiz":
            for q in range(3):
                o.append({"kare": k + 2 * q, "tur": "cam", "nota": taban[b] * [1, 1.26, 1.5][q], "uzunluk": 0.3})
    o += [{"kare": 0, "tur": "sikis"}, {"kare": 14, "tur": "jole", "nota": 262.0}, {"kare": 30, "tur": "jole", "nota": 220.0}]
    o += [{"kare": DORUK, "tur": "final"}, {"kare": DORUK, "tur": "jole", "nota": 130.8}, {"kare": KARE - SAV, "tur": "firlat"}]
    return sorted((q for q in o if q["kare"] < KARE), key=lambda q: q["kare"])


def kure(ad, r, yer, mat, olcek=(1, 1, 1), ust=None, seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=yer)
    o = bpy.context.active_object
    o.name, o.scale = ad, olcek
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    o.parent = ust
    return o


def tirtil(m, kay, ilk, son):
    """Tırtılı kurar ve ilk..son karelerinde canlandırır. kay: poz(k - kay) kullanılır (kopya için KARE)."""
    bos = lambda ad, ust=None: _bos(ad, ust)  # noqa: E731
    dx = P if kay else 0.0
    bogum = []
    for i in range(NSEG):
        u = bos("Bogum")
        if i:
            kure("G", RG * (1.0 - 0.022 * abs(i - 3)), (0, 0, 0), m["yesil" if i % 2 else "yesil2"], ust=u, seg=48)
            kure("Benek", 0.065, (0, -RG * 0.93, 0.05), m["sari"], (1, 0.35, 1), u, 24)
        else:
            u.rotation_mode = "QUATERNION"
            kure("Bas", RB, (0, 0, 0), m["yesil2"], ust=u, seg=64)
            for sg in (-1, 1):
                kure("Goz", 0.120, (sg * 0.135, -0.285, 0.085), m["beyaz"], (1, 0.65, 1.15), u)
                kure("Bebek", 0.070, (sg * 0.128, -0.350, 0.095), m["siyah"], (1, 0.5, 1.15), u)
                kure("Isilti", 0.022, (sg * 0.128 + 0.026, -0.386, 0.130), m["isilti"], ust=u, seg=16)
                kure("Yanak", 0.058, (sg * 0.235, -0.255, -0.055), m["pembe"], (1, 0.4, 0.8), u, 24)
                bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.26, vertices=16, location=(sg * 0.13, 0, 0.43), rotation=(0, sg * 0.35, 0))
                a = bpy.context.active_object
                a.data.materials.append(m["yesil"])
                a.parent = u
                kure("Top", 0.055, (sg * 0.18, 0, 0.56), m["kirmizi"], ust=u, seg=24)
            agiz = kure("Agiz", 0.05, (0, -0.352, -0.085), m["siyah"], (1.3, 0.4, 0.6), u, 24)
        bogum.append(u)
    bacak = {}
    for b in range(NSEG):
        for y in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.040, depth=1.0, vertices=20)
            t = bpy.context.active_object
            t.data.materials.append(m["yesil2"])
            t.rotation_mode = "QUATERNION"
            c = bos("Cizme")
            c.rotation_mode = "XYZ"
            kure("Ayak", 0.075, (0.030, 0, 0.055), m["kirmizi"], (1.35, 0.95, 0.72), c, 28)
            kure("Konc", 0.052, (-0.005, 0, 0.105), m["kirmizi"], (1.0, 1.0, 0.8), c, 24)
            bacak[b, y] = (t, c)
    for k in range(ilk, son + 1):
        p = poz(k - kay)
        s, n, t = p["s"], p["n"], p["t"]
        yuk = LIFT * (0 if n == 0 else 1 if p["onceki"] else p["u"])
        merkez = []
        for i, u in enumerate(bogum):
            si = s - i * SP
            a = aci(si)
            x, z = nokta(si)
            dal = 0.0
            if p["hal"] == "kos":
                dal = 0.030 * math.sin(2 * math.pi * t / F.CEV - 0.9 * i) if n else 0.05 * max(0.0, math.sin(12 * t - 0.9 * i))
            elif p["hal"] == "kay":
                dal = 0.020 * math.sin(45 * t + 2.1 * i)
            elif p["hal"] == "filiz":
                dal = 0.07 * math.sin(math.pi * p["u"])
            h = (RB if i == 0 else RG) + yuk + dal + (0.06 if i == 0 else 0)
            c = Vector((x - math.sin(a) * h + dx, 0, z + math.cos(a) * h))
            merkez.append((c, a))
            u.location = c
            if i:
                u.rotation_euler = (0, -a, 0)
                u.keyframe_insert("rotation_euler", frame=k + 1)
            else:
                sal = 0.10 * math.sin(40 * t) if p["hal"] == "kay" else 0.04 * math.sin(2 * math.pi * t / F.CEV)
                u.rotation_quaternion = Matrix.Rotation(-0.55 * a + sal, 3, "Y").to_quaternion() @ Matrix.Rotation(math.radians(24), 3, "Z").to_quaternion()
                u.keyframe_insert("rotation_quaternion", frame=k + 1)
            u.keyframe_insert("location", frame=k + 1)
        o = 1.0 + (1.2 if p["hal"] == "kay" else 0.5 if p["hal"] == "kutla" else 0)
        agiz.scale = (1.3 * o ** 0.3, 0.4, 0.6 * o)
        agiz.keyframe_insert("scale", frame=k + 1)
        yer = {(q[0], q[1]): q for q in p["ayak"] or ()}
        for (b, y), (tup, ciz) in bacak.items():
            c, a = merkez[b]
            var = b in F.YER[n]
            eski = b in F.YER[p["onceki"]]
            q = 1.0 if var and eski else 0.0 if not var else p["u"]
            if 0 < q < 1:
                q = 1 + 2.7 * (q - 1) ** 3 + 1.7 * (q - 1) ** 2      # hafif aşarak yerine oturur
            if (b, y) in yer:
                _, _, sf, kalk, kay_ = yer[b, y]
                if p["hal"] == "kay":
                    kalk = 0.8 * abs(math.sin(38 * t + b * 1.7 + y))
            else:
                sf, kalk = s - b * SP, 0.0
            af = aci(sf)
            x, z = nokta(sf)
            nor = Vector((-math.sin(af), 0, math.cos(af)))
            ayak = Vector((x + dx, y * 0.24, z)) + nor * (0.13 * kalk + 0.01)
            kalca = c + Vector((0, y * 0.17, 0)) - Vector((-math.sin(a), 0, math.cos(a))) * 0.10
            ayak = kalca + (ayak - kalca) * q
            d = ayak + nor * 0.10 * q - kalca
            tup.location = kalca + d / 2
            tup.rotation_quaternion = d.to_track_quat("Z", "Y") if d.length > 1e-6 else (1, 0, 0, 0)
            tup.scale = (max(q, 0.001), max(q, 0.001), max(d.length, 0.001))
            ciz.location, ciz.rotation_euler, ciz.scale = ayak, (0, -af, 0), (max(q, 0.001),) * 3
            for nes, yollar in ((tup, ("location", "rotation_quaternion", "scale")), (ciz, ("location", "rotation_euler", "scale"))):
                for yo in yollar:
                    nes.keyframe_insert(yo, frame=k + 1)
    for u in bogum + [agiz] + [q for v in bacak.values() for q in v]:
        sabitle(u, "LINEAR")
    return bogum


def _bos(ad, ust=None):
    o = bpy.data.objects.new(ad, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = ust
    return o


def cilek(m):
    """Gözleme değer büyük çilek: aşağı doğru sivrilen damla, tohumlar, yapraklar."""
    kok = _bos("Cilek")
    v, f, N, H = [], [], 48, 24
    r = lambda u: 0.50 * math.sin(math.pi * u) ** 0.62 * (0.52 + 0.55 * u)  # noqa: E731
    for h in range(H + 1):
        u = h / H
        for q in range(N):
            a = 2 * math.pi * q / N
            v.append((r(u) * math.cos(a), r(u) * math.sin(a), 1.02 * u))
    f = [(h * N + q, h * N + (q + 1) % N, (h + 1) * N + (q + 1) % N, (h + 1) * N + q) for h in range(H) for q in range(N)]
    me = bpy.data.meshes.new("CilekAg")
    me.from_pydata(v, [], f)
    me.materials.append(m["cilek"])
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("CilekG", me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = kok
    for h in range(1, 7):
        u = 0.10 + h * 0.115
        for q in range(9):
            a = 2 * math.pi * (q + 0.5 * (h % 2)) / 9
            kure("Tohum", 0.026, (r(u) * math.cos(a), r(u) * math.sin(a), 1.02 * u), m["sari"], (1, 1, 1.5), kok, 12)
    for q in range(7):
        a = 2 * math.pi * q / 7
        y = kure("Yaprak", 0.17, (0.17 * math.cos(a), 0.17 * math.sin(a), 1.0), m["yaprak"], (1.25, 0.5, 0.16), kok, 24)
        y.rotation_euler = (0, 0.35, a)
    kure("Sap", 0.05, (0, 0, 1.10), m["yaprak"], (1, 1, 2.4), kok, 16)
    return kok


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
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.75, 0.95, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.42
    sc.world = w
    rng = random.Random(3)
    m = {k: malzeme(k, *a) for k, a in {
        "peynir": ((1.0, 0.52, 0.03), 0.42, 0.35), "delik": ((0.80, 0.30, 0.01), 0.6, 0.1),
        "yesil": ((0.16, 0.58, 0.02), 0.38, 0.6, 0.03), "yesil2": ((0.32, 0.78, 0.04), 0.38, 0.6, 0.03),
        "sari": ((1.0, 0.72, 0.05), 0.4, 0.5, 0.1), "kirmizi": ((0.95, 0.015, 0.03), 0.18, 1.0),
        "beyaz": ((0.95, 0.95, 0.95), 0.2, 1.0, 0.1), "siyah": ((0.004, 0.004, 0.006), 0.12, 1.0),
        "isilti": ((1, 1, 1), 0.3, 0.0, 2.0), "pembe": ((1.0, 0.20, 0.25), 0.6, 0.0),
        "cilek": ((0.95, 0.01, 0.03), 0.18, 1.0, 0.04), "yaprak": ((0.03, 0.42, 0.03), 0.5, 0.2),
        "minder": ((1.0, 0.45, 0.62), 0.7, 0.0), "duvar": ((0.02, 0.42, 0.50), 0.6, 0.2),
        "duvar2": ((0.03, 0.50, 0.57), 0.5, 0.3), "ortu": ((0.95, 0.93, 0.90), 0.8, 0.0), "ortu2": ((0.80, 0.02, 0.04), 0.8, 0.0)}.items()}

    # mutfak duvarı: fayanslar (1.1 aralık, P ile periyodik) ve kareli örtü
    kutu("Derz", (60, 0.1, 30), (8, 3.12, 4), m["duvar"], 0.01)
    fay = kutu("Fayans", (1.04, 0.10, 1.04), (0, 3.0, -4), m["duvar2"], 0.05)
    for a in range(-8, 24):
        for b in range(-2, 11):
            if (a + b) % 2:
                q = fay.copy()
                sc.collection.objects.link(q)
                q.location = (a * 1.1, 3.02, b * 1.1)
    zy = -0.62
    kutu("Ortu", (60, 14, 0.2), (8, -3.9, zy - 0.1), m["ortu"], 0.01)
    for a in range(-10, 28):
        kutu("SeritX", (0.55, 14, 0.006), (a * 1.1, -3.9, zy + 0.003), m["ortu2"], 0.001)
    for b in range(-8, 3):
        kutu("SeritY", (60, 0.55, 0.006), (8, b * 1.1, zy + 0.007), m["ortu2"], 0.001)

    # peynir: yan yüzü delikli dev dilim, üst yüzü tırtılın yolu
    p = [(-1.6, zy), (-1.6, 0.0)]
    q = -1.55
    ust = F.DUZ + F.KAVIS + F.DUVAR + F.RD * F.A2 + 1.55
    while q < ust:
        p.append(nokta(q))
        q += 0.45 if q < F.DUZ - 0.45 else 0.09
    xs, zs = nokta(ust)
    p += [(xs, zs), (xs, zy)]
    pey = prizma("Peynir", p[::-1], 1.7, m["peynir"], 0.05)
    kes = []
    for x, z, r in ((0.5, -0.36, 0.15), (1.9, -0.30, 0.20), (3.05, -0.05, 0.27), (4.15, 0.15, 0.40), (4.95, 1.25, 0.30), (5.75, 0.55, 0.50), (6.7, 1.45, 0.42),
                    (5.55, 2.25, 0.36), (6.35, 2.95, 0.48), (5.60, 3.55, 0.25), (6.95, 4.05, 0.34), (6.0, 4.25, 0.27), (7.2, 0.35, 0.36), (3.5, -0.42, 0.13), (7.2, 2.35, 0.27)):
        kes.append(kure("Kes", r, (x, -0.85 - 0.25 * r, z), m["delik"], seg=48))
    bpy.ops.object.select_all(action="DESELECT")
    for o in kes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kes[0]
    bpy.ops.object.join()
    pey.modifiers.remove(pey.modifiers["Normal"])
    pey.modifiers.new("Ucgen", "TRIANGULATE")           # içbükey yan yüz delinmeden önce bölünür
    b = pey.modifiers.new("Delik", "BOOLEAN")
    b.operation, b.object, b.solver = "DIFFERENCE", kes[0], "EXACT"
    b.material_mode = "TRANSFER"
    kes[0].hide_render = True
    bpy.context.view_layer.update()
    ag = bpy.data.meshes.new_from_object(pey.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for f in ag.polygons:                              # büyük yan yüz düz, gerisi yumuşak gölgelenir
        f.use_smooth = abs(f.normal.y) < 0.999
    pey.modifiers.clear()
    pey.data = ag
    set_ = [pey]
    mar = kutu("Lokum", (0.9, 1.3, 0.95), (-0.72, 0, 0.475), m["minder"], 0.22)
    set_.append(mar)
    for o in list(set_):
        k2 = o.copy()
        sc.collection.objects.link(k2)
        k2.location.x += P
    cx = nokta(F.HEDEF)[0] + 0.72
    for d in (0, P):
        c = cilek(m)
        for k in range(0, KARE + 1):
            a = max(0.0, (k - DORUK) / FPS) if d == 0 else 0.0
            e = 0.22 * math.exp(-7 * a) * math.sin(34 * a)
            c.location = (cx + d, 0, zs + 0.0)
            c.scale = (1 + e, 1 + e, 1 - e)
            c.rotation_euler = (0, 0.03 * math.sin(2 * math.pi * k * 8 / KARE), 0)
            for yo in ("location", "scale", "rotation_euler"):
                c.keyframe_insert(yo, frame=k + 1)
        sabitle(c, "LINEAR")

    tirtil(m, 0, 0, KARE)
    kop = tirtil(m, KARE, KARE - SAV - 2, KARE + 1)
    del kop

    # sayı: duvarda, sol üstteki boşlukta
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)

    def yazi(metin, boy, x, z, mat, kal, y, ad="Yazi"):
        c = bpy.data.curves.new(ad, "FONT")
        c.body, c.font, c.size, c.extrude, c.bevel_depth, c.bevel_resolution = metin, font, boy, 0.05, kal, 3
        c.align_x, c.align_y = "CENTER", "CENTER"
        c.materials.append(mat)
        o = bpy.data.objects.new(ad, c)
        sc.collection.objects.link(o)
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (x, y, z)
        return o
    for i, (n, bas, kos, bit, _ne, _t) in enumerate(TUR + [(0, KARE - SAV - 2, 0, KARE + 9, "", 0)]):
        son = i == len(TUR)
        mat = malzeme(f"Sayi{i}", RENK[i % 5], rough=0.45, coat=0.2, emis=0.05)
        for metin, boy, dz in ((str(n), 2.1, 0), ("LEGS", 0.62, -1.28)):
            for kal, mt, y in ((0.055 if boy > 1 else 0.035, m["beyaz"], 2.62), (0.008, mat, 2.50)):
                o = yazi(metin, boy, 1.75 + (P if son else 0), 4.75 + dz, mt, kal, y)
                if not son:
                    for k in range(KARE + 1):              # sayı kamerayı geriden izler, kadrajda kalır
                        o.location.x = 1.75 + 0.47 * (KAM[min(k, KARE - SAV)] - KAM[0])
                        o.keyframe_insert("location", index=0, frame=k + 1)
                    b_ = bas + 1 if i else -99
                    e_ = TUR[i + 1][1] + 1 if i + 1 < len(TUR) else KARE + 9
                    for kk, g in ((-100, True), (b_, False), (e_, True)):
                        o.hide_render = g
                        o.keyframe_insert("hide_render", frame=kk)
                    if i:
                        for dk, qq in ((0, 1.35), (6, 1.0)):
                            o.scale = (qq,) * 3
                            o.keyframe_insert("scale", frame=bas + 1 + dk)

    # konfeti
    km = [malzeme(f"Kn{j}", c, rough=0.3, emis=0.4) for j, c in enumerate(RENK + [(1.0, 0.75, 0.05)])]
    for q in range(80):
        o = kutu("Konfeti", (0.08, 0.08, 0.02), (0, 0, -50), km[q % 6], 0.005)
        a, h = rng.uniform(0, 6.283), rng.uniform(1.2, 4.2)
        don = [rng.uniform(-11, 11) for _ in range(3)]
        for k in range(DORUK - 1, KARE + 1):
            d = max(0.0, (k - DORUK) / FPS)
            o.location = (cx - 0.3 + h * math.cos(a) * d, -0.6 + 0.5 * math.sin(a), zs + 0.8 + h * (0.6 + 0.8 * abs(math.sin(a))) * d - 4 * d * d)
            o.rotation_euler = [z * d for z in don]
            o.scale = (0.001 if d <= 0 else 1.0,) * 3
            for yo in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(yo, frame=k + 1)
        sabitle(o, "LINEAR")

    kok = _bos("KamKok")
    for k in range(-1, KARE + 1):
        kok.location = (KAM[k] if k >= 0 else KAM[0], 0, 2.55)
        kok.keyframe_insert("location", frame=k + 1)
    sabitle(kok, "LINEAR")
    hedef = _bos("Hedef", kok)

    def bak(o):
        o.parent = kok
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    for yer, enerji, boyut, renk in (((-4.0, -6.0, 7.0), 900, 2.6, (1, 0.95, 0.88)), ((5, -7, 1), 230, 4, (0.8, 0.88, 1))):
        l = bpy.data.lights.new("Isik", "AREA")
        l.energy, l.size, l.color = enerji, boyut, renk
        o = bpy.data.objects.new("Isik", l)
        sc.collection.objects.link(o)
        o.location = yer
        bak(o)
    gu = bpy.data.lights.new("Gunes", "SUN")
    gu.energy, gu.angle = 1.0, 0.15
    go = bpy.data.objects.new("Gunes", gu)
    go.rotation_euler = (math.radians(50), 0, math.radians(-25))
    sc.collection.objects.link(go)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 70
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    co.location = (0, -18.4, 2.2)
    bak(co)
    sc.camera = co
    return sc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/tirtil")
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
    sc = sahne_kur(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    for k in [int(q) for q in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
