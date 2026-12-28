"""
3D Shorts: "Kaç köşe civcivi kurtarır?" (F1 şekil merdiveni) - köşeli tekerlekli arabada top civciv.

Araba sabit hızla gider, tekerlekler yol rengi değiştikçe 3 → 4 → 6 → 8 → 12 köşeye geçer. Sarsıntı azaldıkça civciv
daha uzun dayanır; 12'de kalır. Sürpriz: sonda yine 4 yazar ama yol ters zincir eğrisi tümseklidir, kare tekerlek
pürüzsüz gider. Son civciv videonun başındaki 3 köşede fırlayan civcivdir (kesintisiz döngü).

Kullanım:
    python3 blender3d/civciv_araba.py --cikti cikti/civciv --onizleme --kareler 1,40,100
    python3 blender3d/civciv_araba.py --cikti cikti/civciv --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/civciv --video videolar/3d-35-civciv-araba.mp4 --yazi-y 0.06 --yazi "HOW MANY CORNERS\\nSAVE THE CHICK?"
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
from civciv_fizik import (BOLGE, BOMBE, D, DINGIL, FPS, KARE, R, RC, RK, SURE, TABLA, TP, UZ, V, XB, YARI,  # noqa: E402
                          adim, dingil, govde, turlar)
from halka_atma import malzeme  # noqa: E402
from kac_kose import prizma  # noqa: E402
from ziplama_yuzde import kutu, sabitle  # noqa: E402

RENK = [(1.0, 0.02, 0.05), (1.0, 0.20, 0.0), (1.0, 0.55, 0.0), (0.02, 0.60, 0.08), (0.0, 0.38, 0.95), (0.42, 0.05, 1.0)]
YOL_Y = 0.80                 # yol yarı genişliği
TEK_Y = 0.46                 # tekerleğin y konumu
DORUK = SURE - 0.50          # bitiş bayrağının arabanın arkasından geçtiği an
TUR = turlar()


def cikis(yol):
    return next(k for k, p in enumerate(yol) if abs(p[0]) > YARI + 0.05)


def yanal(k):
    """Tabladan çıkan civciv kameraya doğru yuvarlanır (arabanın önünden geçer). k: çıkıştan beri kare."""
    return 0.0 if k <= 0 else -2.4 * (1 - math.exp(-2.4 * k / FPS))


def denetle():
    dus = {}
    for i, k0, yol, olay, dustu in TUR:
        t = (k0 + cikis(yol)) / FPS
        dus[i % 4 if i == 4 else i] = t - SURE if i == 4 else t
    for i in range(4):
        bas, son = XB[i] / V, XB[i + 1] / V
        assert bas + 0.4 < dus[i] < son - 0.45, (i, dus[i], bas, son)
        print(f"  {BOLGE[i][0]} köşe: {dus[i] - bas:.2f} sn dayandı")
    sureler = [dus[i] - XB[i] / V for i in range(4)]
    assert sureler == sorted(sureler), sureler
    # yol sürekliliği: dingil yüksekliği bölge sınırında sıçramaz; tekerlek yola girmez
    for j in range(20000):
        a, b = dingil(D * j / 20000)[0], dingil(D * (j + 1) / 20000)[0]
        assert abs(a - b) < 0.006, (j, a, b)
    y = [govde(XB[5] / V + 0.4 + q * 0.01) for q in range(180)]
    assert max(a[0] for a in y) - min(a[0] for a in y) < 1e-6, "kare tekerlek tümsekte sarsılıyor"
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    assert 0.30 <= SURE - DORUK <= 0.65
    print(f"[denetim] {KARE} kare {SURE:.2f} sn, doruk {DORUK:.2f}, en uzun sessizlik {ara} kare")


def olaylar():
    o = []
    taban = [196.0, 220.0, 261.6, 329.6, 392.0, 523.25]
    dizi = [0, 4, 7, 12, 7, 4]
    for i, (n, m) in enumerate(BOLGE):
        for j in range(m):
            t = (XB[i] + (j + 0.5) * adim(n) - DINGIL / 2) / V       # ön tekerleğin yüzü yola çarpar
            k = round(t * FPS) % KARE
            if n in (3, 4):
                o.append({"kare": k, "tur": "bonk"})
            elif n == -4:
                o.append({"kare": k, "tur": "tik", "nota": taban[i] * 2 ** ([0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 28][j] / 12), "guc": 1.5})
            else:
                o.append({"kare": k, "tur": "tik", "nota": taban[i] * 2 * 2 ** (dizi[j % 6] / 12), "guc": {6: 1.5, 8: 1.1, 12: 0.7}[n]})
        o.append({"kare": round(XB[i] / V * FPS) % KARE, "tur": "cam", "nota": taban[i] * 2, "uzunluk": 0.4})
    for i, k0, yol, olay, dustu in TUR:
        o.append({"kare": (k0 + cikis(yol)) % KARE, "tur": "firlat"})
        o.append({"kare": round(dustu * FPS) % KARE, "tur": "jole", "nota": 330.0})
        ilk = next(t for t, tur, g in olay if tur == "tabla")
        o.append({"kare": round(ilk * FPS) % KARE, "tur": "jole", "nota": 523.25})
        for t, tur, g in olay:
            if tur == "tabla" and g > 1.5 and t > ilk + 0.1:
                o.append({"kare": round(t * FPS) % KARE, "tur": "ahsap", "nota": 440.0, "guc": min(1.0, g / 4)})
    o.append({"kare": round(DORUK * FPS), "tur": "final"})
    return sorted(o, key=lambda a: a["kare"])


def dikensiz(o, kal):
    """Yazı eğrisini ağa çevirir; 8'in belinde pahın taştığı sivri uçları çevreye geri çeker."""
    from mathutils import Vector
    c = o.data
    ex, c.extrude, c.bevel_depth = c.extrude, 0.0, 0.0
    bpy.context.view_layer.update()
    duz = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    say = {}
    for f in duz.polygons:
        for e in f.edge_keys:
            say[e] = say.get(e, 0) + 1
    kenar = [(duz.vertices[i].co.xy, duz.vertices[j].co.xy) for (i, j), q in say.items() if q == 1]
    c.extrude, c.bevel_depth = ex, kal
    bpy.context.view_layer.update()
    ag = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    duzelen = 0
    for v in ag.vertices:
        p, en = v.co.xy, None
        for a, b in kenar:
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
            h = a + ab * t
            if en is None or (p - h).length < (p - en).length:
                en = h
        u = (p - en).length
        if u > kal * 1.15:
            y = en + (p - en) * (kal / u)
            v.co = Vector((y.x, y.y, v.co.z))
            duzelen += 1
    print("8 dikeni: düzeltilen köşe", duzelen, "/", len(ag.vertices), "kenar", len(kenar))
    yeni = bpy.data.objects.new("Dis8", ag)
    bpy.context.scene.collection.objects.link(yeni)
    bpy.data.objects.remove(o)
    return yeni


def cokgen(n):
    n = abs(n)
    return [(-R * math.sin(2 * math.pi * k / n), -R * math.cos(2 * math.pi * k / n)) for k in range(n)][::-1]


def kure(ad, r, yer, mat, olcek=(1, 1, 1), ust=None, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=yer)
    o = bpy.context.active_object
    o.name, o.scale = ad, olcek
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    o.parent = ust
    return o


def civciv(ad, m):
    """Top civciv: yüzü kameraya (-y) dönük. Üst nesneyi döndürür."""
    u = bpy.data.objects.new(ad, None)
    bpy.context.scene.collection.objects.link(u)
    kure("Govde", RC, (0, 0, 0), m["sari"], ust=u, seg=64)
    for sg in (-1, 1):
        kure("Goz", 0.105, (0.05 + sg * 0.135, -0.335, 0.10), m["beyaz"], (1, 0.6, 1.1), u)
        kure("Bebek", 0.058, (0.062 + sg * 0.130, -0.392, 0.095), m["siyah"], (1, 0.5, 1.1), u)
        kure("Isilti", 0.018, (0.085 + sg * 0.130, -0.422, 0.125), m["isilti"], ust=u, seg=16)
        kure("Kanat", 0.15, (sg * 0.375, -0.06, -0.06), m["sari2"], (0.42, 0.8, 1.0), u)
        kure("Yanak", 0.05, (0.05 + sg * 0.225, -0.325, -0.035), m["pembe"], (1, 0.35, 0.8), u, 24)
        kure("Ayak", 0.07, (sg * 0.13, -0.10, -0.385), m["gaga"], (1, 1.5, 0.45), u, 24)
    bpy.ops.mesh.primitive_cone_add(radius1=0.075, depth=0.15, vertices=32, location=(0.055, -0.44, -0.005), rotation=(math.radians(90), 0, 0))
    g = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    g.data.materials.append(m["gaga"])
    g.parent = u
    for a, b in ((-0.35, 0.10), (0.0, 0.14), (0.35, 0.10)):
        t = kure("Tuy", 0.035, (math.sin(a) * 0.44, 0, math.cos(a) * 0.44), m["sari2"], (0.8, 0.8, b / 0.035), u, 16)
        t.rotation_euler = (0, a, 0)
    return u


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
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.50, 0.95, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    sc.world = w
    # gökyüzü kameraya parlak görünür, aydınlatmayı değiştirmez
    nt = w.node_tree
    gok = nt.nodes.new("ShaderNodeBackground")
    gok.inputs[0].default_value, gok.inputs[1].default_value = (0.03, 0.33, 0.95, 1), 1.0
    isin, kar = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(isin.outputs["Is Camera Ray"], kar.inputs[0])
    nt.links.new(nt.nodes["Background"].outputs[0], kar.inputs[1])
    nt.links.new(gok.outputs[0], kar.inputs[2])
    nt.links.new(kar.outputs[0], nt.nodes["World Output"].inputs[0])
    rng = random.Random(5)

    m = {k: malzeme(k, *a) for k, a in {
        "sari": ((1.0, 0.60, 0.01), 0.55, 0.25, 0.06), "sari2": ((1.0, 0.45, 0.005), 0.55, 0.25, 0.04),
        "gaga": ((1.0, 0.18, 0.0), 0.35, 0.6), "beyaz": ((0.95, 0.95, 0.95), 0.2, 1.0, 0.1),
        "siyah": ((0.004, 0.004, 0.006), 0.12, 1.0), "isilti": ((1, 1, 1), 0.3, 0.0, 2.0),
        "pembe": ((1.0, 0.16, 0.12), 0.7, 0.0), "cimen": ((0.05, 0.36, 0.03), 0.8, 0.0),
        "tepe": ((0.03, 0.26, 0.05), 0.85, 0.0), "tepe2": ((0.02, 0.17, 0.07), 0.85, 0.0),
        "krem": ((0.90, 0.78, 0.60), 0.45, 0.4), "ahsap": ((0.62, 0.27, 0.08), 0.4, 0.6),
        "govde": ((0.02, 0.62, 0.62), 0.22, 1.0), "minder": ((0.95, 0.10, 0.30), 0.35, 0.6),
        "celik": ((0.6, 0.64, 0.7), 0.25, 0.6), "bulut": ((0.95, 0.97, 1.0), 0.9, 0.0, 0.25)}.items()}

    # --- hareketli dünya: araba yerinde durur, yol sola akar ---
    dunya = bpy.data.objects.new("DunyaKok", None)
    sc.collection.objects.link(dunya)
    for k in (0, KARE):
        dunya.location = (-D * k / KARE, 0, 0)
        dunya.keyframe_insert("location", frame=k + 1)
    sabitle(dunya, "LINEAR")
    for fc in __import__("ziplama_yuzde")._fcurveler(dunya):
        fc.extrapolation = "LINEAR"

    def kopya(o, x):
        """Nesneyi yol konumu x'e ve döngü kopyalarına koyar."""
        ilk = True
        for kay in (-D, 0, D):
            if not -9 < x + kay < D + 9:
                continue
            q = o if ilk else o.copy()
            if not ilk:
                sc.collection.objects.link(q)
            ilk = False
            q.location.x = x + kay
            q.parent = dunya
            for c in o.children if q is not o else ():
                cc = c.copy()
                sc.collection.objects.link(cc)
                cc.parent = q

    # yol: her bölge kendi renginde, kremle dönüşümlü plakalar
    for i, (n, say) in enumerate(BOLGE):
        mat = malzeme(f"Yol{i}", RENK[i], rough=0.32, coat=0.6)
        if n > 0:
            kare = max(2, round(UZ[i] / 0.62 / 2) * 2)
            b = UZ[i] / kare
            for j in range(kare):
                p = kutu("Plaka", (b - 0.012, 2 * YOL_Y, 0.24), (0, 0, -0.12), mat if j % 2 == 0 else m["krem"], 0.025)
                kopya(p, XB[i] + (j + 0.5) * b)
        else:
            for j in range(say):                    # ters zincir eğrisi tümsek
                N = 24
                p = [(-TP / 2 + TP * q / N, R - RK * math.cosh((abs(-TP / 2 + TP * q / N) - TP / 2) / RK)) for q in range(N + 1)]
                p = [(TP / 2, -0.24)] + [(x, z) for x, z in p[::-1]] + [(-TP / 2, -0.24)]
                o = prizma("Tumsek", p[::-1], 2 * YOL_Y, mat if j % 2 == 0 else m["krem"], 0.008)
                kopya(o, XB[i] + (j + 0.5) * TP)
    kutu("Kenar", (60, 0.10, 0.34), (0, -YOL_Y - 0.06, -0.15), m["ahsap"], 0.03)
    kutu("Cimen", (70, 14, 1), (0, 0, -0.78), m["cimen"], 0.02)

    # tepeler, ağaçlar, bulutlar (dünya ile akar; döngü boyu D)
    for j in range(16):
        x = D * j / 16 + rng.uniform(-0.5, 0.5)
        r = rng.uniform(1.8, 3.0)
        t = kure("Tepe", r, (0, rng.uniform(5.5, 7.5), -1.2), m["tepe" if j % 2 else "tepe2"], (1.25, 0.6, rng.uniform(0.8, 1.05)), seg=64)
        kopya(t, x)
    seker = [malzeme(f"Seker{j}", c, rough=0.3, coat=0.8) for j, c in enumerate([RENK[0], RENK[2], RENK[4], RENK[5], (1.0, 0.12, 0.35)])]
    for j in range(20):
        x = D * (j + 0.5) / 20 + rng.uniform(-0.35, 0.35)
        boy = rng.uniform(0.9, 1.7)
        y = rng.uniform(2.0, 3.6)
        g = kutu("Cubuk", (0.09, 0.09, boy + 0.4), (0, y, boy / 2 - 0.4), m["krem"], 0.03)
        c = kure("Lolipop", 0.42, (0, 0, boy / 2 + 0.45), seker[j % 5], (1, 0.55, 1), g)
        kopya(g, x)
    for j in range(9):
        x = D * (j + 0.4) / 9
        z = rng.uniform(3.6, 5.6)
        b = bpy.data.objects.new("Bulut", None)
        sc.collection.objects.link(b)
        b.location = (0, 8.8, z)
        for dx, dz, r in ((-0.75, -0.05, 0.42), (0, 0.12, 0.62), (0.75, 0, 0.46), (0.3, -0.12, 0.5)):
            kure("B", r, (dx, 0, dz), m["bulut"], (1, 0.6, 0.8), b, 32)
        kopya(b, x)

    # çimende papatyalar
    for j in range(70):
        g = kure("Papatya", 0.10, (0, rng.uniform(-3.6, -1.25), -0.26), m["beyaz" if j % 3 else "pembe"], (1, 1, 0.35), seg=16)
        kure("Orta", 0.045, (0, 0, 0.09), m["sari2"], (1, 1, 0.8), g, 12)
        kopya(g, D * (j + rng.random()) / 70)

    # bitiş bayrağı (yolun arkasında, kameraya dönük): doruk anında arabanın arkasından geçer
    kapi = bpy.data.objects.new("Bitis", None)
    sc.collection.objects.link(kapi)
    kutu("Direk", (0.10, 0.10, 3.2), (0, 1.65, 1.3), m["krem"], 0.03).parent = kapi
    for a in range(6):
        for b in range(4):
            kutu("Dama", (0.22, 0.05, 0.22), (0.16 + a * 0.22, 1.65, 2.12 + b * 0.22), m["siyah" if (a + b) % 2 else "beyaz"], 0.008).parent = kapi
    kopya(kapi, V * DORUK)

    # --- araba ---
    araba = bpy.data.objects.new("Araba", None)
    sc.collection.objects.link(araba)

    def ekle(o):
        o.parent = araba
        return o
    ekle(kutu("Sasi", (DINGIL + 0.42, 0.56, 0.20), (0, 0, 0.13), m["govde"], 0.08))
    ekle(kutu("Ust", (1.02, 0.50, 0.30), (0, 0, 0.36), m["govde"], 0.10))
    for sg in (-1, 1):
        ekle(kutu("Tampon", (0.12, 0.62, 0.12), (sg * (DINGIL / 2 + 0.24), 0, 0.08), m["celik"], 0.04))
        ekle(kure("Far", 0.085, (DINGIL / 2 + 0.17, sg * 0.18, 0.22), m["beyaz"], (0.6, 1, 1), seg=24))
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2 * TEK_Y, vertices=24, rotation=(math.radians(90), 0, 0), location=(sg * DINGIL / 2, 0, 0))
        mil = bpy.context.active_object
        mil.data.materials.append(m["celik"])
        ekle(mil)
    # bombeli minder: kürenin üst dilimi (fizikteki tabla)
    N, H = 64, 12
    v = [(0, 0, TABLA)]
    f = []
    for h in range(1, H + 1):
        r = YARI * h / H
        v += [(r * math.cos(2 * math.pi * q / N), r * 0.62 * math.sin(2 * math.pi * q / N), TABLA - r * r / (2 * BOMBE)) for q in range(N)]
    v += [((YARI - 0.05) * math.cos(2 * math.pi * q / N), (YARI - 0.05) * 0.62 * math.sin(2 * math.pi * q / N), TABLA - 0.24) for q in range(N)]
    f += [(0, 1 + q, 1 + (q + 1) % N) for q in range(N)]
    for h in range(H):
        a, b = 1 + h * N, 1 + (h + 1) * N
        f += [(a + q, b + q, b + (q + 1) % N, a + (q + 1) % N) for q in range(N)]
    me = bpy.data.meshes.new("Minder")
    me.from_pydata(v, [], f)
    me.materials.append(m["minder"])
    for p in me.polygons:
        p.use_smooth = True
    mi = bpy.data.objects.new("Minder", me)
    sc.collection.objects.link(mi)
    ekle(mi)

    for k in range(KARE + 1):
        h, p = govde(k / FPS)
        araba.location = (0, 0, h)
        araba.rotation_euler = (0, -p, 0)
        araba.keyframe_insert("location", frame=k + 1)
        araba.keyframe_insert("rotation_euler", frame=k + 1)
    sabitle(araba, "LINEAR")

    # tekerlekler: her bölge için ayrı, bölgesinde görünür
    for sg in (-1, 1):
        kareler = [dingil(V * k / FPS + sg * DINGIL / 2) for k in range(KARE + 1)]
        for i, (n, _) in enumerate(BOLGE):
            mat = malzeme(f"Teker{i}{sg}", RENK[i], rough=0.22, coat=0.9, emis=0.05)
            for y in (-TEK_Y, TEK_Y):
                g = prizma("Teker", cokgen(n), 0.20, mat, 0.03)
                a = abs(n)
                parca = [g]
                for q in range(a):
                    bpy.ops.mesh.primitive_cylinder_add(radius=0.045 if a < 8 else 0.030, depth=0.03, vertices=24, rotation=(math.radians(90), 0, 0),
                                                        location=(0.72 * R * math.sin(2 * math.pi * q / a), -0.105, -0.72 * R * math.cos(2 * math.pi * q / a)))
                    d = bpy.context.active_object
                    d.data.materials.append(m["beyaz"])
                    d.parent = g
                    parca.append(d)
                gobek = kure("Gobek", 0.09, (0, -0.10, 0), m["celik"], (1, 0.5, 1), g, 24)
                parca.append(gobek)
                don = 0
                for k, (h, th, b) in enumerate(kareler):
                    gor = b == i
                    if gor:
                        g.location = (sg * DINGIL / 2, y, h)
                        g.rotation_euler = (0, th, 0)
                        g.keyframe_insert("location", frame=k + 1)
                        g.keyframe_insert("rotation_euler", frame=k + 1)
                    if k == 0 or gor != don:
                        for o in parca:
                            o.hide_render = not gor
                            o.keyframe_insert("hide_render", frame=k + 1)
                    don = gor
                for o in parca:
                    sabitle(o, "LINEAR")

    # civcivler
    for i, k0, yol, olay, dustu in TUR:
        c = civciv(f"Civciv{i}", m)
        parca = list(c.children)
        ck = cikis(yol)
        for o in parca:
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=-99)
        for kay in ((-KARE, 0) if k0 + len(yol) > KARE else (0,)):
            a = max(0, -(k0 + kay) - 2)
            for q in range(a, len(yol)):
                kk = k0 + kay + q
                if kk > KARE + 1:
                    break
                x, z, th = yol[q]
                c.location = (x, yanal(q - ck), z)
                c.rotation_euler = (0, th, 0)
                c.keyframe_insert("location", frame=kk + 1)
                c.keyframe_insert("rotation_euler", frame=kk + 1)
            for o in parca:
                for kk, g in ((k0 + kay + a, False), (k0 + kay + len(yol) - 1, True)):
                    if kk <= KARE + 1:
                        o.hide_render = g
                        o.keyframe_insert("hide_render", frame=kk + 1)
        sabitle(c, "LINEAR")

    # köşe sayısı (gökyüzünde)
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    for i, (n, _) in enumerate(BOLGE):
        for ad, kal, mat, y in (("Dis", 0.045, m["beyaz"], 1.35), ("Ic", 0.012, malzeme(f"Sayi{i}", RENK[i], rough=0.5, coat=0.0, emis=0.25), 1.20)):
            c = bpy.data.curves.new(ad, "FONT")
            c.bevel_resolution = 3
            c.body, c.font, c.size, c.extrude, c.bevel_depth = str(abs(n)), font, 1.6, 0.05, kal
            c.align_x, c.align_y = "CENTER", "CENTER"
            c.materials.append(mat)
            o = bpy.data.objects.new(ad, c)
            sc.collection.objects.link(o)
            if ad == "Dis" and n == 8:
                o = dikensiz(o, kal)
            o.rotation_euler = (math.radians(90), 0, 0)
            o.location = (0, y, 3.12)
            b, s = round(XB[i] / V * FPS), round(XB[i + 1] / V * FPS)
            for kk, g in ((-99, True), (b + 1, False), (s + 1, True)):
                o.hide_render = g
                o.keyframe_insert("hide_render", frame=kk)
            if i == len(BOLGE) - 1:
                o.hide_render = True
            for dk, q in ((0, 1.3), (5, 1.0)):
                o.scale = (q, q, q)
                o.keyframe_insert("scale", frame=b + 1 + dk)

    # doruk: konfeti
    km = [malzeme(f"Kn{j}", c, rough=0.3, emis=0.4) for j, c in enumerate(RENK)]
    for q in range(90):
        o = kutu("Konfeti", (0.09, 0.09, 0.025), (0, 0, -50), km[q % 6], 0.006)
        sg = rng.choice((-1, 1))
        yx, yy, dz = -sg * rng.uniform(0.2, 2.4), rng.uniform(-1.2, 0.6), rng.uniform(1.0, 6.5)
        don = [rng.uniform(-11, 11) for _ in range(3)]
        for k in range(int(DORUK * FPS) - 1, KARE + 1):
            d = max(0.0, k / FPS - DORUK)
            o.location = (sg * 1.0 + yx * d, -0.9 + yy * d, 2.2 + dz * d - 7 * d * d)
            o.rotation_euler = [a * d for a in don]
            o.scale = (max(0.001, 0.001 if d <= 0 else min(1.0, (SURE - k / FPS) / 0.13)),) * 3
            for yol in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(yol, frame=k + 1)
        sabitle(o, "LINEAR")

    def isik(ad, yer, enerji, boyut, renk, hedef):
        l = bpy.data.lights.new(ad, "AREA")
        l.energy, l.size, l.color = enerji, boyut, renk
        o = bpy.data.objects.new(ad, l)
        o.location = yer
        sc.collection.objects.link(o)
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0, 1.42)
    sc.collection.objects.link(hedef)
    isik("Anahtar", (-4.0, -6.0, 8.0), 1150, 3.0, (1, 0.95, 0.88), hedef)
    isik("Dolgu", (5, -6, 2), 260, 4, (0.75, 0.85, 1), hedef)
    gu = bpy.data.lights.new("Gunes", "SUN")
    gu.energy, gu.angle = 1.6, 0.1
    go = bpy.data.objects.new("Gunes", gu)
    go.rotation_euler = (math.radians(48), 0, math.radians(-28))
    sc.collection.objects.link(go)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 67
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -11.6, 2.5)
    sc.collection.objects.link(co)
    c = co.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    sc.camera = co
    return sc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/civciv")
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
    for k in [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
