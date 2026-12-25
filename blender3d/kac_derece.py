"""
3D Shorts: "Hangisi En Son Kayar?" (hangisi kazanır) - beş malzeme, bir tahta, büyüyen açı.

Buz, çelik, ahşap, taş ve kauçuk küp aynı tahtada durur; tahta yavaşça dikleşir. Her küp kendi sürtünme açısında
(tan θ = μ) kopup kayar. Kauçuk (μ > 1) hiç kaymaz: 45° geçilince ağırlık merkezi ön kenarını aşar ve küp
takla ata ata iner (doruk). Sayılar elle yazılmadı, benzetimden okunuyor.

Fizik: her küp, tahta düzleminde (d: tahta boyunca yukarı, h: tahtaya dik) rijit kare. Temaslar: küpün köşeleri ile
tahta yüzü, tahtanın ön kenarı ile küp; Coulomb sürtünmeli ardışık itki çözücüsü (esnemesiz). Tahta yavaş döndüğü
için dönen eksenin merkezkaç/Coriolis payı ihmal edilir (en çok %1).

Kullanım:
    python3 blender3d/kac_derece.py --cikti cikti/derece --onizleme --kareler 1,40,100
    python3 blender3d/kac_derece.py --cikti cikti/derece --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/derece --video videolar/3d-28-kac-derece.mp4 --yazi-y 0.06 --yazi "WHICH ONE\\nSLIDES LAST?"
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
from halka_atma import _fcurveler, malzeme  # noqa: E402
from kac_kose import prizma  # noqa: E402
from ziplama_yuzde import kutu, sabitle  # noqa: E402

FPS = 30
G = 24.0
A = 0.86                     # küp kenarı
SERIT = 1.04                 # şeritler arası
BOY = 5.30                   # tahta uzunluğu
D0 = 4.62                    # küpün başlangıç merkezi (ön kenardan)
HIZ = 6.6                    # derece/sn
KALKIS = 0.35                # tahtanın hızlanma süresi
DUS = 0.34                   # yeni küplerin düşüş süresi (döngü sonu)
TZ = -1.55                   # tahtanın ön kenarının yüksekliği
KUTU_ON, KUTU_Z = -2.75, TZ - 0.75       # önde küplerin düştüğü oluk
DT = 1 / 6000

# (ad, statik μ, kinetik μ)
KUP = [
    ("STONE", 0.70, 0.52),
    ("ICE", 0.075, 0.03),
    ("RUBBER", 1.30, 1.15),
    ("WOOD", 0.47, 0.33),
    ("STEEL", 0.27, 0.17),
]
SON = 2                      # kauçuk


def aci_ham(t):
    """Tahtanın açısı (derece), geri dönüş hariç."""
    return HIZ * (t * t / (2 * KALKIS) if t < KALKIS else t - KALKIS / 2)


@njit(cache=False)
def benzet(mus, muk, sure):
    m_i = 1.0 / (A * A / 6)
    x = np.array([D0, A / 2, 0.0])          # d, h, açı (saat tersi)
    v = np.zeros(3)
    n = int(round(sure / DT))
    her = int(round(1 / FPS / DT))
    yol = np.zeros((n // her + 1, 3))
    carp = np.zeros((n // her + 1))         # karedeki en büyük köşe itkisi
    lam = np.zeros((5, 2))
    for q in range(n + 1):
        t = q * DT
        if q % her == 0:
            yol[q // her] = x
        th = math.radians(HIZ * (t * t / (2 * KALKIS) if t < KALKIS else t - KALKIS / 2))
        v[0] -= G * math.sin(th) * DT
        v[1] -= G * math.cos(th) * DT
        c, s = math.cos(x[2]), math.sin(x[2])
        # temaslar: r, normal, derinlik
        rs = np.zeros((5, 5))
        k = 0
        for a in (-0.5, 0.5):
            for b in (-0.5, 0.5):
                rx, ry = A * (a * c - b * s), A * (a * s + b * c)
                py = x[1] + ry
                if py < 0.0005 and x[0] + rx > 0 and py > -0.2:
                    rs[k] = np.array([rx, ry, 0.0, 1.0, -py])
                    k += 1
        # ön kenar (0,0) küpün içinde mi
        lx, ly = -x[0] * c - x[1] * s, x[0] * s - x[1] * c
        if abs(lx) < A / 2 and abs(ly) < A / 2:
            dd = np.array([A / 2 - lx, A / 2 + lx, A / 2 - ly, A / 2 + ly])
            j = np.argmin(dd)
            nx, ny = ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0))[j]
            wx, wy = nx * c - ny * s, nx * s + ny * c
            if -wy > 0.3:
                rs[k] = np.array([-x[0], -x[1], -wx, -wy, dd[j]])
                k += 1
        if k:
            lam[:] = 0
            onceki = v.copy()
            for _ in range(30):
                for j in range(k):
                    rx, ry, nx, ny, der = rs[j]
                    vx, vy = v[0] - v[2] * ry, v[1] + v[2] * rx
                    vn = vx * nx + vy * ny
                    rn = rx * ny - ry * nx
                    hedef = min(2.0, max(0.0, der - 0.0005) * 60)
                    p = (hedef - vn) / (1 + rn * rn * m_i)
                    y = max(0.0, lam[j, 0] + p)
                    p, lam[j, 0] = y - lam[j, 0], y
                    v[0] += p * nx
                    v[1] += p * ny
                    v[2] += p * rn * m_i
                    tx, ty = ny, -nx
                    vx, vy = v[0] - v[2] * ry, v[1] + v[2] * rx
                    vt = vx * tx + vy * ty
                    rt = rx * ty - ry * tx
                    mu = mus if abs(onceki[0]) < 0.02 else muk
                    p = -vt / (1 + rt * rt * m_i)
                    sn = mu * lam[j, 0]
                    y = min(sn, max(-sn, lam[j, 1] + p))
                    p, lam[j, 1] = y - lam[j, 1], y
                    v[0] += p * tx
                    v[1] += p * ty
                    v[2] += p * rt * m_i
            f = q // her
            if f < len(carp):
                carp[f] = max(carp[f], lam[:, 0].max())
        for j in range(3):
            x[j] += v[j] * DT
    return yol, carp


def dunya(th, d, h):
    """Tahta düzlemi -> dünya (y, z)."""
    return d * math.cos(th) - h * math.sin(th), TZ + d * math.sin(th) + h * math.cos(th)


def hazirla():
    global SIM, KOPUS, VARIS, SURE, KARE
    SIM = [benzet(mu, mk, 13.0) for _, mu, mk in KUP]
    KOPUS, VARIS = [], []
    for i, (yol, _) in enumerate(SIM):
        k = next(k for k in range(len(yol)) if abs(yol[k, 0] - D0) > 0.02 or abs(yol[k, 2]) > 0.02)
        KOPUS.append(k)
        # oluğa giriş: merkez oluk ağzının altında
        v = next((k for k in range(k, len(yol)) if yol[k, 0] < 0 and
                  dunya(math.radians(aci_ham(k / FPS)), yol[k, 0], yol[k, 1])[1] < KUTU_Z), None)
        VARIS.append(v)
    KARE = VARIS[SON] + 15
    SURE = KARE / FPS



hazirla()
T_DON = (VARIS[SON] + 2) / FPS            # tahta geri inmeye başlar
T_DUZ = SURE - 1 / FPS


def aci(t):
    """Tahtanın açısı (derece), döngü sonundaki hızlı iniş dahil."""
    if t < T_DON:
        return aci_ham(t)
    u = min(1.0, (t - T_DON) / (T_DUZ - T_DON))
    return aci_ham(T_DON) * (1 - u) ** 2


def dusme(t):
    """Yeni küplerin tahtadan yüksekliği (döngü sonu), t: sahne süresi."""
    d = SURE - t
    return 6.0 * d + 0.5 * G * d * d


def koseler(th, x):
    c, s = math.cos(x[2]), math.sin(x[2])
    return [(x[0] + A * (a * c - b * s), x[1] + A * (a * s + b * c)) for a in (-.5, .5) for b in (-.5, .5)]


def denetle():
    derece = [math.degrees(math.atan(k[1])) for k in KUP]
    sira = sorted(range(5), key=lambda i: KOPUS[i])
    assert sira[-1] == SON and sira == sorted(range(5), key=lambda i: derece[i]), sira
    en = 0.0
    for i, (yol, _) in enumerate(SIM):
        a = aci_ham(KOPUS[i] / FPS)
        bek = 45.0 if i == SON else derece[i]
        assert 0 <= a - bek < 3.0, (KUP[i][0], a, bek)          # fizik: kaymada tan θ = μ, devrilmede 45°
        for k in range(VARIS[i] + 1):
            th = math.radians(aci_ham(k / FPS))
            for d, h in koseler(th, yol[k]):
                if d > 0:
                    en = max(en, -h)
                y, z = dunya(th, d, h)
                if z < KUTU_Z + 0.45:
                    assert KUTU_ON + 0.05 < y < 0.0, (KUP[i][0], k, y)
        if i != SON:
            assert max(abs(yol[:KOPUS[i] + 20, 2])) < 0.03, "kayan küp devriliyor"
    assert en < 0.02, en
    for k in range(KARE - 14, KARE):                            # inen tahta, düşen küpler
        t, th = k / FPS, math.radians(aci(k / FPS))
        if t < T_DON:
            continue
        for y in (D0 - A / 2, D0 + A / 2):
            if y < BOY * math.cos(th):
                assert dusme(t) >= y * math.tan(th) - 0.02, (k, dusme(t), y * math.tan(th))
    t_son = VARIS[SON] / FPS
    assert 0.30 <= SURE - t_son <= 0.65
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    print("[denetim]", ", ".join(f"{KUP[i][0]} {int(aci_ham(KOPUS[i] / FPS))}°" for i in sira),
          f"| {KARE} kare, doruk {t_son:.2f}/{SURE:.2f} sn, sessizlik {ara} kare, temas {en:.4f}")


def olaylar():
    o = [{"kare": 0, "tur": "bonk"}, {"kare": 0, "tur": "ahsap", "nota": 262, "guc": 1.3}]
    son = -1
    for k in range(KARE):
        g = int(aci_ham(k / FPS))
        if k / FPS < T_DON and g > son and g > 0:
            o.append({"kare": k, "tur": "tik", "nota": 392 * 2 ** (g / 24), "guc": 0.45})
        son = max(son, g)
    nota = [523.25, 587.33, 659.25, 783.99]
    for n, i in enumerate(sorted(range(5), key=lambda i: KOPUS[i])):
        if i != SON:
            o.append({"kare": KOPUS[i], "tur": "firlat"})
            o.append({"kare": VARIS[i], "tur": "cam", "nota": nota[n], "uzunluk": 0.6})
    c = SIM[SON][1]
    acik = -99
    for k in range(KOPUS[SON], VARIS[SON]):
        if c[k] > 0.6 and k - acik > 4:
            o.append({"kare": k, "tur": "jole", "nota": 150 + 1.4 * (k - KOPUS[SON])})
            acik = k
    o.append({"kare": VARIS[SON], "tur": "final"})
    return sorted(o, key=lambda a: a["kare"])


def dokulu(ad, c1, c2, olcek, rough, kabart, dalga=False, metal=0.0):
    """İki renkli gürültü (ya da ahşap damarı) dokulu malzeme."""
    m = malzeme(ad, c1, rough=rough, coat=0.0)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = metal
    kor = nt.nodes.new("ShaderNodeTexCoord")
    if dalga:
        d = nt.nodes.new("ShaderNodeTexWave")
        d.inputs["Distortion"].default_value = 5
        d.inputs["Detail"].default_value = 2
        d.inputs["Detail Scale"].default_value = 1.2
    else:
        d = nt.nodes.new("ShaderNodeTexNoise")
        d.inputs["Detail"].default_value = 6
    d.inputs["Scale"].default_value = olcek
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*c1, 1), (*c2, 1)
    p = nt.nodes.new("ShaderNodeBump")
    p.inputs["Strength"].default_value = kabart
    p.inputs["Distance"].default_value = 0.05
    cik = d.outputs["Fac"] if "Fac" in d.outputs else d.outputs[0]
    nt.links.new(kor.outputs["Object"], d.inputs["Vector"])
    nt.links.new(cik, r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(cik, p.inputs["Height"])
    nt.links.new(p.outputs["Normal"], b.inputs["Normal"])
    return m


RENK = [(0.45, 0.47, 0.52), (0.25, 0.75, 1.0), (1.0, 0.03, 0.10), (1.0, 0.42, 0.06), (0.70, 0.78, 0.90)]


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
    bg.inputs[0].default_value = (0.35, 0.22, 0.55, 1)
    bg.inputs[1].default_value = 0.45
    sc.world = w

    # arka duvar: mor dikey çıtalar; zemin
    duvar = malzeme("Duvar", (0.06, 0.012, 0.16), rough=0.95, coat=0.0)
    kutu("Arka", (30, 0.2, 30), (0, 7.6, 0), duvar)
    ilk = kutu("Cita", (0.62, 0.35, 30), (0, 7.4, 0), duvar, 0.12)
    for k in range(-9, 10):
        if k:
            o = ilk.copy()
            o.location.x = k * 0.80
            sc.collection.objects.link(o)

    def anim(o, yol, fn, k0=0, k1=None):
        for k in range(k0, (KARE if k1 is None else k1) + 1):
            setattr(o, yol, fn(k))
            o.keyframe_insert(yol, frame=k + 1)

    def th(k):
        return math.radians(aci((k % KARE) / FPS))

    # tahta: ön kenarı menteseli; ince şerit çizgileri
    gen = 5 * SERIT + 0.10
    KAL = 0.20
    mentese = bpy.data.objects.new("Mentese", None)
    mentese.location = (0, 0, TZ)
    sc.collection.objects.link(mentese)
    mentese.rotation_mode = "XYZ"
    anim(mentese, "rotation_euler", lambda k: (th(k), 0, 0))
    sabitle(mentese, "LINEAR")
    tahta = kutu("Tahta", (gen, BOY, KAL), (0, BOY / 2, -KAL / 2), malzeme("Tahta", (0.0, 0.17, 0.24), rough=0.7, coat=0.0), 0.03)
    tahta.parent = mentese
    cizgi = malzeme("Cizgi", (0.85, 0.95, 0.95), rough=0.5, coat=0.0, emis=0.15)
    for k in range(6):
        o = kutu(f"Cizgi{k}", (0.035, BOY - 0.1, 0.012), ((k - 2.5) * SERIT, BOY / 2, 0.002), cizgi, 0.004)
        o.parent = mentese

    # oluk: beş gözlü kutu; ön yüzünde ad ve kopma açısı
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    sari = malzeme("Oluk", (1.0, 0.44, 0.0), rough=0.25, coat=0.9)
    icmat = malzeme("OlukIc", (0.05, 0.015, 0.09), rough=0.9, coat=0.0)
    H = 4.6
    kutu("OlukOn", (gen + 0.2, 0.14, H), (0, KUTU_ON - 0.07, KUTU_Z - H / 2), sari, 0.04)
    for x in (-gen / 2 - 0.05, gen / 2 + 0.05):
        kutu("OlukYan", (0.10, -KUTU_ON - 0.1, H), (x, KUTU_ON / 2 - 0.05, KUTU_Z - H / 2), sari, 0.03)
    kutu("OlukArka", (gen + 0.2, 0.10, H), (0, -0.02, TZ - KAL - 0.35 - H / 2), icmat, 0.02)

    def yazi(ad, metin, boy, yer, mat, kalin=0.03):
        c = bpy.data.curves.new(ad, "FONT")
        c.body, c.font, c.size, c.extrude, c.bevel_depth = metin, font, boy, kalin, 0.006 if kalin > 0.05 else 0.0
        c.align_x, c.align_y = "CENTER", "CENTER"
        o = bpy.data.objects.new(ad, c)
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = yer
        sc.collection.objects.link(o)
        c.materials.append(mat)
        return o

    def aralik(o, k0, k1):
        """Yalnızca [k0, k1) karelerinde görünür."""
        for f, g in ((-60, True), (k0 + 1, False), (k1 + 1, True)):
            o.hide_render = g
            o.keyframe_insert("hide_render", frame=f)

    koyu = malzeme("Koyu", (0.05, 0.01, 0.10), rough=0.5, coat=0.0)
    beyaz = malzeme("Beyaz", (0.95, 0.95, 0.95), rough=0.4, coat=0.0, emis=0.5)
    sayac = malzeme("Sayac", (1.0, 0.62, 0.05), rough=0.4, coat=0.0, emis=0.7)
    for i, (ad, _, _) in enumerate(KUP):
        x = (i - 2) * SERIT
        yazi(f"Ad{i}", ad, 0.245, (x, KUTU_ON - 0.15, KUTU_Z - 0.34), koyu, 0.005)
        kutu(f"Plaka{i}", (0.88, 0.05, 0.62), (x, KUTU_ON - 0.15, KUTU_Z - 0.98), koyu, 0.05)
        o = yazi(f"Sonuc{i}", f"{int(aci_ham(KOPUS[i] / FPS))}°", 0.50, (x + 0.03, KUTU_ON - 0.19, KUTU_Z - 0.98), beyaz, 0.01)
        aralik(o, KOPUS[i], round(T_DON * FPS) + 5)

    # büyük açı sayacı
    k0 = 0
    for k in range(1, KARE + 1):
        g0 = int(aci(k0 / FPS))
        if k == KARE or int(aci(k / FPS)) != g0:
            o = yazi(f"Sayac{k0}", f"{g0}°", 2.7, (0.25, 6.2, 3.1), sayac, 0.12)
            aralik(o, k0, k)
            if k == KARE:
                aralik(o, k0, k + 5)
            k0 = k

    # küpler
    mat = [dokulu("Tas", (0.05, 0.055, 0.07), (0.30, 0.31, 0.35), 5, 0.9, 0.8),
           malzeme("Buz", (0.12, 0.62, 1.0), rough=0.08, coat=1.0, emis=0.15),
           malzeme("Kaucuk", RENK[2], rough=0.65, coat=0.0, emis=0.08),
           dokulu("Ahsap", (0.42, 0.15, 0.03), (0.85, 0.42, 0.13), 1.6, 0.45, 0.15, dalga=True),
           malzeme("Celik", (0.50, 0.56, 0.66), rough=0.28, coat=0.0)]
    mat[1].node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.55
    mat[4].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    for i in range(5):
        o = kutu(f"Kup{i}", (A, A, A), (0, 0, 0), mat[i], 0.05 if i != 2 else 0.07)
        if i == SON:                                     # kauçukta dönüşü gösteren oluklar
            oy = malzeme("Kanal", (0.35, 0.0, 0.03), rough=0.8, coat=0.0)
            for q in (-0.22, 0.0, 0.22):
                for ek, (bx, by, bz) in enumerate(((0.05, A + 0.008, A * 0.72), (0.05, A * 0.72, A + 0.008))):
                    c = kutu(f"Kanal{q}{ek}", (bx, by, bz), (q, 0, 0), oy, 0.004)
                    c.parent = o
        x = (i - 2) * SERIT
        yol = SIM[i][0]
        son = VARIS[i] + 14 if i != SON else KARE - 1
        for k in range(0, KARE + 1):
            t = k / FPS
            yeni = k > son or k == KARE or (i == SON and k >= VARIS[SON] + 4)
            if yeni:                                     # sıradaki döngünün küpü yukarıdan iner
                o.location, o.rotation_euler = (x, D0, TZ + A / 2 + dusme(t)), (0, 0, 0)
            else:
                h = math.radians(aci_ham(t))
                y, z = dunya(h, yol[k, 0], yol[k, 1])
                if k > VARIS[i]:
                    z -= 0.3 * (k - VARIS[i])
                o.location, o.rotation_euler = (x, y, z), (h + yol[k, 2], 0, 0)
            o.keyframe_insert("location", frame=k + 1)
            o.keyframe_insert("rotation_euler", frame=k + 1)
        sabitle(o, "LINEAR")
        atla = VARIS[SON] + 3 if i == SON else son       # yukarı sıçrama tek karede: hareket izi bırakmasın
        for fc in _fcurveler(o):
            for kp in fc.keyframe_points:
                if round(kp.co.x) == atla + 1:
                    kp.interpolation = "CONSTANT"

    # doruk: konfeti + oluk parlaması
    e = sari.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, v in ((0, 0.0), (VARIS[SON] - 1, 0.0), (VARIS[SON] + 2, 0.9), (KARE - 2, 0.0)):
        e.default_value = v
        e.keyframe_insert("default_value", frame=f + 1)
    rng = random.Random(28)
    km = [malzeme(f"Kn{j}", c, rough=0.3, emis=0.5) for j, c in enumerate(
        [(1, .03, .1), (.25, .75, 1), (1, .55, 0), (.1, .8, .2), (.6, .1, 1), (1, 1, 1)])]
    vy = dunya(math.radians(aci_ham(VARIS[SON] / FPS)), *SIM[SON][0][VARIS[SON], :2])[0]
    for n in range(110):
        o = kutu(f"Konfeti{n}", (0.13, 0.13, 0.03), (0, 0, -50), km[n % 6], 0.008)
        ux, uy, uz = rng.gauss(0, 3.0), rng.uniform(-2.0, 1.0), rng.uniform(6, 14)
        don = [rng.uniform(-11, 11) for _ in range(3)]
        for k in range(VARIS[SON] - 1, KARE + 1):
            d = max(0.0, (k - VARIS[SON]) / FPS)
            o.location = (ux * d, vy + uy * d, KUTU_Z + uz * d - 7 * d * d)
            o.rotation_euler = [q * d for q in don]
            o.scale = (max(0.001, 0.001 if d <= 0 else min(1.0, (KARE - k) / 4)),) * 3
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
    hedef.location = (0, 0, 0.55)
    sc.collection.objects.link(hedef)
    isik("Anahtar", (-5, -7.5, 9.5), 2600, 4, (1, 0.96, 0.92), hedef)
    isik("Dolgu", (6, -7, 3), 900, 4, (0.8, 0.8, 1), hedef)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    cam.lens = 50
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0, -15.6, 7.4)
    sc.collection.objects.link(co)
    c = co.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    sc.camera = co
    return sc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/derece")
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
