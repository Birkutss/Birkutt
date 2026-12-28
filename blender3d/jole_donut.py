"""
3D Shorts: "Hangi Jöle Donutlardan Geçer?" (E5: yumuşaklık karşılaştırması, %0 -> %100) - gözlü jöle, üç donut, bir bardak.

Her turda yeni bir kule ve daha yumuşak bir jöle: %0 ilk donutta takılır, sonrakiler bir donut daha ileri gider,
%75 son delikten sarkar ama düşemez, %100 hepsinden akıp bardağa düşer (doruk). Kim nerede takılır elle yazılmadı:
jole_fizik.py benzetiminden çıkar, denetle() doğrular. Kamera sonunda ilk kulenin kopyasına savrulur (kusursuz döngü).

Kullanım:
    python3 blender3d/jole_donut.py --cikti cikti/jole_donut --onizleme --kareler 1,40,100
    PIXELDROP_CPU=1 python3 blender3d/jole_donut.py --cikti cikti/jole_donut --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/jole_donut --video videolar/3d-34-jole-donut.mp4 --yazi-y 0.06 --yazi "HOW SOFT TO FIT\\nTHROUGH ALL 3?"
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from jole_fizik import benzet, dolu_top  # noqa: E402
from ziplama_yuzde import sabitle  # noqa: E402

FPS = 30
P = 9.0                                   # kuleler arası uzaklık
ROZET_Z = 3.2
SAV = 9                                   # kameranın yeni kuleye savrulma süresi (kare)
ON = 15                                   # tur başında jöle bu kadar karedir düşüyor: ilk karede yüzü görünür
DONUT = np.array([[2.6, 1.27, 0.42], [0.2, 1.20, 0.50], [-2.2, 1.13, 0.57]])   # z, büyük yarıçap, kalınlık
BARDAK = np.array([1.72, -5.6, -4.05])      # iç yarıçap, taban, ağız
Z0, VZ0, G = 7.4, -3.0, 18.0
# (yüzde, sertlik, kare, renk)
TUR = [(0, 2500.0, 62, (0.95, 0.02, 0.05)), (25, 140.0, 80, (1.0, 0.30, 0.01)), (50, 28.0, 88, (1.0, 0.66, 0.02)),
       (75, 8.0, 112, (0.06, 0.75, 0.16)), (100, 6.0, None, (0.03, 0.42, 1.0))]
BEKLENEN = [0, 1, 2, 2, 3]                # takıldığı donut (3: bardak)

NOKTA, DORTYUZ, YUZEY, DIS = dolu_top(9)
UCGEN = np.concatenate([YUZEY[:, [0, 1, 2]], YUZEY[:, [0, 2, 3]]])
SIM, TEMAS = [], []
for _y, _s, _k, _r in TUR:
    _x, _t = benzet(NOKTA + [0.02, 0.0, Z0], DORTYUZ, _s, DONUT, BARDAK, VZ0, (_k or 170) + ON + 20, 24, G, 0.12, 1.5)
    SIM.append(_x[:, DIS])
    TEMAS.append(_t)
NOKTA = NOKTA[DIS]
MERKEZ = [x.mean(axis=1) for x in SIM]
INIS = int(np.argmax(MERKEZ[-1][:, 2] < -4.75))       # son jölenin gövdesinin bardağa oturduğu benzetim karesi
UZUN = [t[2] for t in TUR[:-1]] + [INIS - ON + 19]
BAS = [sum(UZUN[:i]) for i in range(len(UZUN) + 1)]
KARE = BAS[-1]
SURE = KARE / FPS
DORUK = BAS[-2] + INIS - ON


def tur_no(k):
    return max(i for i in range(len(TUR)) if BAS[i] <= k)


def kam_z(i, f):
    """Kamera jöleyi yumuşakça izler (yalnız aşağı doğru)."""
    f = min(max(f, ON), len(MERKEZ[i]) - 1)
    z = np.minimum(MERKEZ[i][ON:f + 1, 2], 2.8)
    y = 2.8
    for q in z:
        y += (min(y, q) - y) * 0.15
    return max(-3.7, min(2.2, y - 0.6))


def kamera(k):
    i = tur_no(min(k, KARE - 1))
    x, z = i * P, kam_z(i, k - BAS[i] + ON)
    u = (k - (BAS[i + 1] - SAV)) / SAV
    if u > 0:
        u = u * u * (3 - 2 * u)
        x, z = (i + u) * P, z + (kam_z(0, ON) - z) * u
    return x, z


def ilk_temas(i, d):
    t = TEMAS[i][:, d]
    return int(np.argmax(t > 0)) if (t > 0).any() else None


def denetle():
    for i, (yuzde, *_ ) in enumerate(TUR):
        son = min(len(SIM[i]) - 1, UZUN[i] + ON - 1)
        z = MERKEZ[i][son, 2]
        yer = next((d for d in range(3) if z > DONUT[d, 0] - 1.2), 3)
        print(f"[denetim] %{yuzde}: z={z:.2f}, durak {yer}, hız {(MERKEZ[i][son, 2] - MERKEZ[i][son - 5, 2]) * 6:.2f}/sn")
        assert not np.isnan(SIM[i]).any()
        assert yer == BEKLENEN[i], (yuzde, yer)
    assert 0.3 <= (KARE - DORUK) / FPS <= 0.65
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    print(f"[denetim] {KARE} kare, {SURE:.2f} sn, doruk {DORUK / FPS:.2f}, en uzun sessizlik {ara} kare")
    assert ara <= FPS, (ara, ks)
    assert 13.0 <= SURE <= 25.0


def olaylar():
    nota = [523.25, 587.33, 659.25, 783.99, 1046.5]
    o = []
    for i in range(len(TUR)):
        def ekle(f, **d):
            k = BAS[i] + f - ON
            if BAS[i] <= k < BAS[i + 1]:
                o.append({"kare": k, **d})
        o.append({"kare": BAS[i + 1] - SAV, "tur": "firlat"})
        o.append({"kare": BAS[i], "tur": "cam", "nota": nota[i], "uzunluk": 0.3})
        for d in range(3):
            f = ilk_temas(i, d)
            if f is None:
                continue
            if i == 0:
                ekle(f, tur="bonk")
                ekle(f + 20, tur="tik", nota=392.0, guc=1.2)
                ekle(f + 34, tur="tik", nota=330.0, guc=1.2)
            else:
                ekle(f, tur="jole", nota=150.0 + 45 * d + 12 * i)
                ekle(f + 5, tur="sikis")
                if i == 4 and d == 2:
                    ekle(f + 34, tur="sikis")
                for a, n in ((26, 1.0), (50, 1.19), (74, 1.33)):       # takılınca kıpırdanma
                    if d == min(BEKLENEN[i], 2) and (i < 4 or f + a < INIS - 6):
                        ekle(f + a, tur="jole", nota=(150.0 + 45 * d) * n)
    o += [{"kare": DORUK, "tur": "final"}, {"kare": DORUK, "tur": "jole", "nota": 130.8}]
    return sorted(o, key=lambda a: a["kare"])


def normaller(x):
    n = np.zeros_like(x)
    c = np.cross(x[UCGEN[:, 1]] - x[UCGEN[:, 0]], x[UCGEN[:, 2]] - x[UCGEN[:, 0]])
    for a in range(3):
        np.add.at(n, UCGEN[:, a], c)
    return n / np.linalg.norm(n, axis=1, keepdims=True)


def halka_ag(ad, buyuk, r, mat, bas=0.0, bit=2 * math.pi, dalga=0.0, na=96, nb=28):
    """Torus ya da (bas..bit açılarında) üst krema kabuğu; dalga: kremanın akmış kenarı."""
    v, u = [], []
    kapali = bit - bas > 6.28
    for a in range(na):
        fi = 2 * math.pi * a / na
        d = dalga * (math.sin(5 * fi) + 0.6 * math.sin(9 * fi + 1))
        for b in range(nb):
            q = b / nb if kapali else b / (nb - 1)
            te = (bas - d) + (bit - bas + 2 * d) * q
            rr = r * (1 if kapali else 1 - 0.10 * (abs(2 * q - 1) ** 10))
            v.append(((buyuk + rr * math.cos(te)) * math.cos(fi), (buyuk + rr * math.cos(te)) * math.sin(fi), rr * math.sin(te)))
            if kapali or b < nb - 1:
                a2, b2 = (a + 1) % na, (b + 1) % nb
                u.append((a * nb + b, a2 * nb + b, a2 * nb + b2, a * nb + b2))
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], u)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return me


def cam_mat():
    m = bpy.data.materials.new("Cam")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, mix = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeMixShader")
    t, g, w = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeBsdfGlossy"), n.new("ShaderNodeLayerWeight")
    t.inputs[0].default_value = (0.86, 0.95, 1.0, 1)
    g.inputs["Roughness"].default_value = 0.06
    w.inputs["Blend"].default_value = 0.5
    l.new(w.outputs["Facing"], mix.inputs[0])
    l.new(t.outputs[0], mix.inputs[1])
    l.new(g.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0])
    return m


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
    sc.cycles.transparent_max_bounces = 8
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
    bg.inputs[0].default_value = (0.35, 0.35, 0.75, 1)
    bg.inputs[1].default_value = 0.45
    sc.world = w

    def nesne(ad, veri, yer=(0, 0, 0), ebeveyn=None):
        o = bpy.data.objects.new(ad, veri)
        sc.collection.objects.link(o)
        o.location = yer
        o.parent = ebeveyn
        return o

    def ag(islem, mat, **a):
        islem(**a)
        o = bpy.context.active_object
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(mat)
        me = o.data
        bpy.data.objects.remove(o)
        return me

    # duvar: koyu mor üstünde puanlar (P aralığıyla tekrarlar) ve zemin
    duvar = malzeme("Duvar", (0.050, 0.012, 0.150), rough=0.9, coat=0.0)
    puan = malzeme("Puan", (0.085, 0.022, 0.235), rough=0.9, coat=0.0)
    kutu = ag(bpy.ops.mesh.primitive_cube_add, duvar, size=1)
    nesne("Duvar", kutu, (2.5 * P, 3.2, 0)).scale = (90, 0.2, 40)
    disk = ag(bpy.ops.mesh.primitive_cylinder_add, puan, radius=0.62, depth=0.08, vertices=48, rotation=(0, 0, 0))
    for a in range(-6, 38):
        for b in range(-6, 8):
            o = nesne("Puan", disk, ((a + 0.5 * (b % 2)) * P / 4, 3.06, b * 1.95))
            o.rotation_euler = (math.pi / 2, 0, 0)
    masa = malzeme("Masa", (0.95, 0.30, 0.50), rough=0.35, coat=0.6)
    zemin = ag(bpy.ops.mesh.primitive_cube_add, masa, size=1)
    nesne("Masa", zemin, (2.5 * P, -6.0, BARDAK[1] - 0.62)).scale = (90, 20, 1)

    hamur = malzeme("Hamur", (0.80, 0.40, 0.12), rough=0.55, coat=0.1)
    krema = [malzeme(f"Krema{j}", c, rough=0.18, coat=1.0) for j, c in enumerate([(1.0, 0.18, 0.42), (0.16, 0.05, 0.022), (0.92, 0.88, 0.80)])]
    seker = [malzeme(f"Seker{j}", c, rough=0.3, coat=0.5, emis=0.15) for j, c in enumerate([(1, 0.85, 0.1), (0.1, 0.7, 1), (0.2, 0.9, 0.3), (1, 0.2, 0.2), (1, 1, 1)])]
    tane = []
    for m in seker:
        me = ag(bpy.ops.mesh.primitive_uv_sphere_add, m, radius=1, segments=12, ring_count=8)
        tane.append(me)
    sek = [(halka_ag(f"Hamur{d}", R_, r, hamur), halka_ag(f"KremaAg{d}", R_, r + 0.035, krema[d], math.radians(8), math.radians(172), 0.13))
           for d, (_z, R_, r) in enumerate(DONUT)]
    def birlestir(d, R_, r):
        rng = random.Random(7 + d)
        don = nesne("Sus", sek[d][1])
        parca = [don]
        for _ in range(70):
            fi, te = rng.uniform(0, 6.283), rng.uniform(0.6, 2.54)
            rr = r + 0.05
            nor = Vector((math.cos(te) * math.cos(fi), math.cos(te) * math.sin(fi), math.sin(te)))
            t = nesne("Tane", rng.choice(tane), Vector((R_ * math.cos(fi), R_ * math.sin(fi), 0)) + nor * rr)
            parca.append(t)
            t.scale = (0.085, 0.030, 0.030)
            t.rotation_mode = "QUATERNION"
            t.rotation_quaternion = nor.to_track_quat("Z", "Y") @ Vector((math.cos(rng.uniform(0, 6)), 1, 0)).to_track_quat("X", "Z")
        for t in parca[1:]:
            t.data = t.data.copy()
        bpy.context.view_layer.update()
        with bpy.context.temp_override(active_object=don, object=don, selected_objects=parca, selected_editable_objects=parca):
            bpy.ops.object.join()
        me = don.data
        bpy.data.objects.remove(don)
        return me
    sek = [(sek[d][0], birlestir(d, R_, r)) for d, (_z, R_, r) in enumerate(DONUT)]
    direk_m = malzeme("Direk", (0.95, 0.95, 1.0), rough=0.2, coat=1.0)
    direk = ag(bpy.ops.mesh.primitive_cylinder_add, direk_m, radius=0.10, depth=26, vertices=24)
    cam = cam_mat()
    # bardak: dış + iç yüz, döndürme yüzeyi
    ri, z0, z1 = BARDAK
    prof = [(ri + 0.08, z0 - 0.12), (ri + 0.10, z1)]
    nv = 72
    v = [(r * math.cos(2 * math.pi * a / nv), r * math.sin(2 * math.pi * a / nv), z) for a in range(nv) for r, z in prof]
    m_ = len(prof)
    u = [(a * m_ + b, (a + 1) % nv * m_ + b, (a + 1) % nv * m_ + b + 1, a * m_ + b + 1) for a in range(nv) for b in range(m_ - 1)]
    bme = bpy.data.meshes.new("Bardak")
    bme.from_pydata(v, [], u)
    bme.materials.append(cam)
    for p in bme.polygons:
        p.use_smooth = True
    agiz = halka_ag("Agiz", ri + 0.06, 0.05, direk_m, nb=12)

    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    etiket_m = malzeme("EtiketYazi", (1, 1, 1), rough=0.5, coat=0.0, emis=1.6)
    tasiyici = nesne("TasiyiciZ", None)                      # etiketler kamerayla yükselip alçalır
    for i in range(len(TUR) + 1):
        kok = nesne(f"Kule{i}", None, (i * P, 0, 0))
        for d, (z, _R, _r) in enumerate(DONUT):
            don = nesne(f"D{i}_{d}", None, (0, 0, z), kok)
            don.rotation_euler = (0, 0, d * 1.1)
            for me in sek[d]:
                nesne("Halka", me, (0, 0, 0), don)
        for sg in (-1, 1):
            nesne("Direk", direk, (sg * 1.18, 0.62, 7.0), kok)
        nesne("Bardak", bme, (0, 0, 0), kok)
        nesne("Agiz", agiz, (0, 0, z1 + 0.03), kok)
        yuzde, _s, _k, renk = TUR[i % len(TUR)]
        bpy.ops.mesh.primitive_cube_add(size=1)
        ro = bpy.context.active_object
        ro.data.transform(__import__("mathutils").Matrix.Diagonal((2.9, 0.12, 0.74, 1)))
        ro.modifiers.new("Yuvarlak", "BEVEL").width = 0.055
        ro.data.materials.append(malzeme(f"Rozet{i}", renk, rough=0.4, coat=0.3, emis=0.12))
        ro.parent, ro.location = tasiyici, (i * P, -2.2, ROZET_Z)
        c = bpy.data.curves.new("Etiket", "FONT")
        c.body, c.font, c.size, c.extrude = f"{yuzde}% SOFT", font, 0.56, 0.02
        c.align_x, c.align_y = "CENTER", "CENTER"
        c.materials.append(etiket_m)
        nesne("Etiket", c, (i * P, -2.30, ROZET_Z), tasiyici).rotation_euler = (math.pi / 2, 0, 0)

    # jöleler: konum anahtarlı (hareket bulanıklığı), şekil her karede ağa yazılır
    beyaz = malzeme("GozAk", (0.95, 0.95, 0.95), rough=0.15, coat=1.0, emis=0.12)
    siyah = malzeme("GozBebek", (0.006, 0.006, 0.010), rough=0.08, coat=1.0)
    ak = ag(bpy.ops.mesh.primitive_uv_sphere_add, beyaz, radius=0.23, segments=32, ring_count=16)
    bebek = ag(bpy.ops.mesh.primitive_uv_sphere_add, siyah, radius=0.135, segments=24, ring_count=12)
    agiz_ag = ag(bpy.ops.mesh.primitive_uv_sphere_add, siyah, radius=0.09, segments=20, ring_count=10)
    yuz = [int(np.argmax(NOKTA @ (np.array(q) / np.linalg.norm(q)))) for q in ((-0.34, -1, 0.34), (0.34, -1, 0.34), (0, -1, 0.02))]
    joleler = []
    for i in range(len(TUR) + 1):
        s = i % len(TUR)
        renk = TUR[s][3]
        m = malzeme(f"Jole{i}", renk, rough=0.10, coat=1.0, emis=0.10)
        b = m.node_tree.nodes["Principled BSDF"].inputs
        b["Subsurface Weight"].default_value = 0.45
        b["Subsurface Radius"].default_value = tuple(0.25 + 0.75 * q for q in renk)
        b["Subsurface Scale"].default_value = 0.35
        me = bpy.data.meshes.new(f"JoleAg{i}")
        me.from_pydata(NOKTA.tolist(), [], YUZEY.tolist())
        me.materials.append(m)
        for p in me.polygons:
            p.use_smooth = True
        o = nesne(f"Jole{i}", me)
        alt = o.modifiers.new("Alt", "SUBSURF")
        alt.levels = alt.render_levels = 2
        gozler = [nesne("Ak", ak, ebeveyn=o), nesne("Ak", ak, ebeveyn=o), nesne("Bebek", bebek, ebeveyn=o), nesne("Bebek", bebek, ebeveyn=o),
                  nesne("AgizO", agiz_ag, ebeveyn=o)]
        k0 = (BAS[i] if i < len(TUR) else KARE) - ON
        k1 = (BAS[i + 1] if i < len(TUR) else KARE)
        for k in range(k0 - 1, k1 + 2):
            f = min(max(k - k0, 0), len(SIM[s]) - 1)
            c = MERKEZ[s][f]
            o.location = (i * P + c[0], c[1], c[2])
            o.keyframe_insert("location", frame=k + 1)
            x = SIM[s][f] - c
            n = normaller(x)
            asagi = 0.9 if f > ON + 8 else 0.5
            for j, vi in enumerate(yuz):
                y, nn = x[vi], n[vi]
                if j < 2:
                    gozler[j].location = y - nn * 0.05
                    bak = nn * 0.6 + np.array([0.12 * (1 if j == 0 else -1), -0.6, -asagi * 0.55])
                    gozler[j + 2].location = y - nn * 0.05 + bak / np.linalg.norm(bak) * 0.135
                    gozler[j].keyframe_insert("location", frame=k + 1)
                    gozler[j + 2].keyframe_insert("location", frame=k + 1)
                else:
                    gozler[4].location = y
                    gozler[4].keyframe_insert("location", frame=k + 1)
        for q in [o] + gozler:
            sabitle(q, "LINEAR")
            if i:                                            # sırası gelene kadar görünmez
                for f, g in ((-60, True), (k0 + 1, False)):
                    q.hide_render = g
                    q.keyframe_insert("hide_render", frame=f)
        joleler.append((o, s, k0))

    kam = nesne("KamKok", None)
    for k in range(KARE + 2):
        x, z = kamera(k)
        kam.location = (x, 0, z)
        kam.keyframe_insert("location", frame=k + 1)
        tasiyici.location = (0, 0, z)
        tasiyici.keyframe_insert("location", frame=k + 1)
    for q in (kam, tasiyici):
        sabitle(q, "LINEAR")
    hedef = nesne("Hedef", None, (0, 0, 0), kam)

    def bak_(o):
        o.parent = kam
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    for yer, enerji, boyut, r in (((-4.5, -7, 6.5), 1500, 3.0, (1, 0.96, 0.9)), ((5, -6, -1), 500, 4, (0.75, 0.85, 1)), ((2.5, 2.4, 5.0), 450, 1.5, (1, 0.6, 0.9))):
        l = bpy.data.lights.new("Isik", "AREA")
        l.energy, l.size, l.color = enerji, boyut, r
        bak_(nesne("Isik", l, yer))
    c = bpy.data.cameras.new("Kamera")
    c.sensor_fit, c.sensor_height, c.lens = "VERTICAL", 36, 55
    co = nesne("Kamera", c, (0, -16.6, 3.4))
    bak_(co)
    sc.camera = co
    return sc, joleler


def kare_yaz(joleler, k):
    """k: 0 tabanlı video karesi. Görünen jölelerin ağını benzetimden yazar."""
    for o, s, k0 in joleler:
        f = min(max(k - k0, 0), len(SIM[s]) - 1)
        x = SIM[s][f] - MERKEZ[s][f]
        o.data.vertices.foreach_set("co", x.astype(np.float32).ravel())
        o.data.update()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/jole_donut")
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
    sc, joleler = sahne_kur(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    for k in [int(q) for q in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.frame_set(k)
        kare_yaz(joleler, k - 1)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
