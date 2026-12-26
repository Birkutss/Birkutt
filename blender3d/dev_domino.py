"""
3D Shorts: "5 mm Domino Dev Dominoyu Devirir mi?" (E4: tırmanan karşılaştırma) - her domino bir öncekinin 1,5 katı.

5 mm ile başlar, 26. domino 126 m. Kamera boyla birlikte uzaklaşır; yandaki para, top, araba, ağaç, ev ve bina ölçeği
gösterir. Dev yere çarpınca kamera onun üstüne dalar: orada yeni 5 mm'lik dizi beklemektedir (döngü).

Fizik: her domino ön alt kenarı çevresinde döner; önceki dominolar yaslanarak iter. Tek serbestlik dereceli enerji
korunumu (sürtünmesiz temas) + çarpışmada açısal momentumla hız aktarımı. Küçük dominolar gerçekte göz açıp
kapayana kadar devrilir; aralarındaki süre okunabilsin diye zaman esnetilir, sıra ve hareket biçimi hesaptan gelir.

Kullanım:
    python3 blender3d/dev_domino.py --cikti cikti/dev --onizleme --kareler 1,40,100
    python3 blender3d/dev_domino.py --cikti cikti/dev --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/dev --video videolar/3d-30-dev-domino.mp4 --yazi-y 0.06 --yazi "WAIT FOR THE BIG ONE"
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from ziplama_yuzde import kutu, sabitle  # noqa: E402

FPS = 30
G = 9.81
H0 = 0.005                   # ilk domino 5 mm
ORAN = 1.5
N = 26
KD, KW, KB = 0.13, 0.52, 0.50   # kalınlık, genişlik, aradaki boşluk (boyun oranı); daha kalın ya da sıkı dizide zincir durur
H = H0 * ORAN ** np.arange(N + 1)
# konumlar sıfır noktasına göre kendine benzer: x_i = c * H_i
XC = (KB + KD * ORAN) / (ORAN - 1)
X = XC * H
W0 = 3.0                     # bilyenin ilk dominoya verdiği hız (boyutsuz, kök(g/h) katı)
K_ILK = 12                   # bilyenin çarptığı kare
ARA = (0.31, 0.76)           # ekrandaki ilk ve son çarpma aralığı (sn)
DEV_SURE = 1.35              # dev dominonun düşüşü (sn)
SON = 18                     # çarpmadan sonraki kare sayısı
ACILIS = 0.95                # görüntüde etkin dominonun boyu
ESIK = 400                   # bundan büyük görünenler öndekinin arkasında kalır, çizilmez


def temas(fi):
    """Sonraki domino fi kadar yatmışken (boyu ORAN) öncekinin (boyu 1) açısı: üst ön köşe arka yüze değer."""
    ara = KB + KD * ORAN     # iki dönme ekseni arası

    def g(q):
        return (math.sin(q) - ara) * math.cos(fi) - math.cos(q) * math.sin(fi) + KD * ORAN
    a, b = 0.0, math.pi / 2
    for _ in range(60):
        m = (a + b) / 2
        if g(m) > 0:
            b = m
        else:
            a = m
    return a


_FI = np.linspace(0, math.pi / 2, 2001)
_TE = np.array([temas(f) for f in _FI])
Q_C = _TE[0]


def coz():
    """Her aşama (en öndeki domino n) için fiziksel süre ve açı eğrisi."""
    asama, w = [], W0 * math.sqrt(G / H[0])
    m = (H / H0) ** 3
    J = m * H ** 2 * (1 + KD ** 2) / 3
    t0 = 0.0
    for n in range(N):
        q = np.linspace(0, math.pi / 2 if n == N - 1 else Q_C, 1500)
        aci = [q]
        for _ in range(n):
            aci.append(np.interp(aci[-1], _FI, _TE))
        aci = aci[::-1]                                   # aci[j]: domino j
        M = sum(J[j] * np.gradient(aci[j], q) ** 2 for j in range(n + 1))
        U = sum(m[j] * G * H[j] / 2 * (np.cos(aci[j]) + KD * np.sin(aci[j])) for j in range(n + 1))
        E = 0.5 * M[0] * w * w + U[0]
        assert (E - U).min() > 0, f"domino {n} devrilmiyor"
        hiz = np.sqrt(2 * (E - U) / M)
        t = np.concatenate([[0], np.cumsum(np.diff(q) * 2 / (hiz[1:] + hiz[:-1]))])
        asama.append((t0, t0 + t[-1], t, q))
        t0 += t[-1]
        if n < N - 1:
            kk = (_TE[1] - _TE[0]) / (_FI[1] - _FI[0])     # w_n = kk * w_{n+1} (temas sürerken)
            w = kk * M[-1] * hiz[-1] / (J[n + 1] + kk * kk * M[-1])
    return asama


ASAMA = coz()
_vid = [K_ILK / FPS]
for _i in range(N - 1):
    _vid.append(_vid[-1] + ARA[0] + (ARA[1] - ARA[0]) * _i / (N - 2))
_vid.append(_vid[-1] + DEV_SURE)
VURUS = np.array(_vid)                                    # domino i'nin vurulduğu an; sonuncu: devin yere çarpması
K_CARP = math.ceil(VURUS[-1] * FPS)
KARE = K_CARP + SON
SURE = KARE / FPS
_FIZ = np.array([a[0] for a in ASAMA] + [ASAMA[-1][1]])
_ZAMAN = PchipInterpolator(VURUS, _FIZ)


def acilar(k):
    """k karesinde bütün dominoların açısı."""
    t = k / FPS
    a = np.zeros(N)
    if t <= VURUS[0]:
        return a
    if t >= VURUS[-1]:
        n, q = N - 1, math.pi / 2
    else:
        n = int(np.searchsorted(VURUS, t, "right")) - 1
        f = float(_ZAMAN(t)) - ASAMA[n][0]
        q = float(np.interp(f, ASAMA[n][2], ASAMA[n][3]))
    for j in range(n, -1, -1):
        a[j] = q
        q = float(np.interp(q, _FI, _TE))
    return a


def etkin(k):
    return int(np.clip(np.searchsorted(VURUS[:-1], k / FPS + 1e-9, "right") - 1, 0, N - 1))


# görüntü ölçeği: etkin dominonun boyunu izler, ucu yumuşatılmış
_kk = np.arange(0, KARE + 1)
_ls = np.interp(_kk / FPS, np.concatenate([[0], VURUS[:-1], [VURUS[-1]]]), np.concatenate([[0], np.arange(N) - 0.35, [N - 2.05]]))
_ls = np.maximum(_ls, 0)
_ls = gaussian_filter1d(_ls, 7, mode="nearest")
_ls -= _ls[0]
KAYMA = gaussian_filter1d((_kk / FPS > VURUS[-2]).astype(float), 8, mode="nearest")   # dev düşerken kamera onunla sağa kayar
LOGS = _ls * math.log(ORAN) + math.log(H0 / ACILIS)
O2 = np.array([X[N - 1] + 0.42 * H[N - 1], 0, KD * H[N - 1]])   # yeni dizinin başladığı nokta: devin üst yüzü


def gorus(k):
    """(ölçek, merkez): dünya noktası P görüntüde (P - merkez) / ölçek."""
    if k <= K_CARP + 3:
        s = math.exp(LOGS[min(k, K_CARP)])
        d = k - K_CARP
        sars = 0.07 * math.cos(2.6 * d) * math.exp(-d / 2.5) if d >= 0 else 0.0
        return s, np.array([KAYMA[min(k, K_CARP)] * s, 0, sars * s])
    u = (k - K_CARP - 3) / (SON - 3)
    u = u * u * (3 - 2 * u)
    s1 = math.exp(LOGS[K_CARP])
    s = math.exp((1 - u) * math.log(s1) + u * LOGS[0])
    return s, O2 - s * (O2 / s1 - np.array([KAYMA[K_CARP], 0, 0])) * (1 - u) ** 2


def yazi_boy(h):
    if h < 0.01:
        return f"{h * 1000:.0f} mm"
    if h < 1:
        return f"{h * 100:.0f} cm"
    return f"{h:.1f} m" if h < 10 else f"{h:.0f} m"


def denetle():
    top = [acilar(k) for k in range(KARE + 1)]
    for k, a in enumerate(top):
        for j in range(N - 1):                            # öncekinin üst köşesi sonrakinin arka yüzünü geçmez
            tx, tz = X[j] + H[j] * math.sin(a[j]) - X[j + 1], H[j] * math.cos(a[j])
            yx = tx * math.cos(a[j + 1]) - tz * math.sin(a[j + 1]) + KD * H[j + 1]
            assert yx < 2e-3 * H[j], (k, j, yx / H[j])
        if k:
            assert (a >= top[k - 1] - 1e-6).all(), k       # geri dönme yok
    assert abs(top[K_CARP][-1] - math.pi / 2) < 1e-9 and top[K_CARP - 1][-1] < math.pi / 2
    g0, g1 = gorus(0), gorus(KARE)
    assert abs(g0[0] / g1[0] - 1) < 1e-6 and np.abs(g1[1] - O2).max() < 1e-9 * H[-1], "döngü kapanmıyor"
    assert 15.0 <= SURE <= 25.0, SURE
    assert 0.30 <= SURE - K_CARP / FPS <= 0.65
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    print(f"[denetim] {N} domino, {yazi_boy(H[0])} -> {yazi_boy(H[N - 1])}, {KARE} kare, doruk {K_CARP / FPS:.2f}/{SURE:.2f} sn,",
          f"sessizlik {ara} kare, gerçek süre {_FIZ[-1]:.1f} sn")


def olaylar():
    o = []
    gam = [0, 2, 4, 7, 9]
    for i in range(N):
        k = round(VURUS[i] * FPS)
        b = N - 1 - i                                      # boy büyüdükçe ses kalınlaşır
        f = 65.41 * 2 ** ((gam[b % 5] + 12 * (b // 5)) / 12)
        o.append({"kare": k, "tur": "ahsap", "nota": max(110.0, f), "guc": 0.8 + 0.02 * i})
        if i >= 6:
            o.append({"kare": k, "tur": "nota", "nota": f, "uzunluk": 0.3})
        else:
            o.append({"kare": k, "tur": "cam_tik", "nota": f, "guc": 1.2})
        if i >= 17:
            o.append({"kare": k, "tur": "bonk"})
    o += [{"kare": round(VURUS[N - 1] * FPS) + 14, "tur": "firlat"},
          {"kare": K_CARP, "tur": "final"}, {"kare": K_CARP, "tur": "bonk"}, {"kare": K_CARP + 5, "tur": "firlat"}]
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
    sc.render.motion_blur_shutter = 0.3
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Very High Contrast"
    sc.view_settings.exposure = -0.9
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    kor, ayir, ramp = (nt.nodes.new(f"ShaderNode{a}") for a in ("TexCoord", "SeparateXYZ", "ValToRGB"))
    nt.links.new(kor.outputs["Generated"], ayir.inputs[0])
    nt.links.new(ayir.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.10, 0.62, 0.72, 1), (0.01, 0.10, 0.42, 1)
    ramp.color_ramp.elements[1].position = 0.55
    bg.inputs[1].default_value = 0.8
    sc.world = w

    def bagla(o):
        sc.collection.objects.link(o)
        return o

    sari = [malzeme(f"Sari{j}", c, rough=0.45, coat=0.2) for j, c in enumerate([(1.0, 0.52, 0.02), (1.0, 0.36, 0.01)])]
    beyaz = malzeme("Beyaz", (0.95, 0.95, 0.95), rough=0.3, coat=0.6)

    # birim domino: ön alt kenar (dönme ekseni) sıfırda, arka yüzünde noktalar
    def domino_ag(ad, mat, ust, alt):
        g = kutu(ad, (KD, KW, 1), (-KD / 2, 0, 0.5), mat, 0.022)
        parca = [g]
        parca.append(kutu("cizgi", (0.006, KW * 0.78, 0.014), (-KD, 0, 0.5), beyaz, 0.002))
        yer = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
               5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}
        for z0, n in ((0.735, ust), (0.265, alt)):
            for a, b in yer[n]:
                bpy.ops.mesh.primitive_cylinder_add(radius=0.048, depth=0.008, vertices=32, rotation=(0, math.pi / 2, 0),
                                                    location=(-KD, a * 0.145, z0 + b * 0.145))
                c = bpy.context.active_object
                c.data.materials.append(beyaz)
                parca.append(c)
        return birlestir(parca)

    def birlestir(parca):
        """Parçaları dünya koordinatında tek ağa çevirir, özgünleri siler."""
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        import bmesh
        bm = bmesh.new()
        mats = []
        for o in parca:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            me.transform(o.matrix_world)
            m = o.data.materials[0]
            if m not in mats:
                mats.append(m)
            n0 = len(bm.faces)
            bm.from_mesh(me)
            bm.faces.ensure_lookup_table()
            for f in bm.faces[n0:]:
                f.material_index = mats.index(m)
        me = bpy.data.meshes.new("Birlesik")
        bm.to_mesh(me)
        for m in mats:
            me.materials.append(m)
        for o in parca:
            bpy.data.objects.remove(o)
        return me

    renk = [(0.95, 0.02, 0.06), (0.03, 0.20, 0.95), (0.03, 0.62, 0.12), (0.95, 0.06, 0.42), (0.34, 0.06, 0.85), (0.0, 0.55, 0.62)]
    ag = [domino_ag(f"D{j}", malzeme(f"Renk{j}", c, rough=0.22, coat=1.0), 1 + (j * 2 + 2) % 6, 1 + (j * 5 + 1) % 6) for j, c in enumerate(renk)]
    dev_ag = domino_ag("Dev", sari[0], 5, 6)

    # yer halkaları: yarıçapları da ORAN ile büyür
    def halka_ag(j):
        n, r0, r1 = 160, XC - 0.5, (XC - 0.5) * ORAN
        v = [(r * math.cos(2 * math.pi * a / n), r * math.sin(2 * math.pi * a / n), 0) for r in (r0, r1) for a in range(n)]
        m = bpy.data.meshes.new(f"Halka{j}")
        m.from_pydata(v, [], [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)])
        m.materials.append(sari[j])
        for p in m.polygons:
            p.flip()
        m.update()
        return m
    halka = [halka_ag(0), halka_ag(1)]

    # ölçek eşyaları (birim: metre), dizinin arka yanında
    m_altin = malzeme("Altin", (1.0, 0.62, 0.10), rough=0.25, coat=0.3)
    m_altin.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
    koyu = malzeme("Koyu", (0.02, 0.02, 0.03), rough=0.5, coat=0.3)
    kirmizi = malzeme("Kirmizi", (0.9, 0.03, 0.03), rough=0.25, coat=1.0)
    yesil = malzeme("Yesil", (0.05, 0.42, 0.06), rough=0.7, coat=0.0)
    agac = malzeme("Agac", (0.28, 0.12, 0.04), rough=0.8, coat=0.0)
    cam = malzeme("Pencere", (0.05, 0.22, 0.45), rough=0.1, coat=1.0)
    krem = malzeme("Krem", (0.90, 0.80, 0.66), rough=0.6, coat=0.0)
    cati = malzeme("Cati", (0.70, 0.12, 0.05), rough=0.6, coat=0.0)

    def silindir(r, d, yer, don, mat, **kw):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=yer, rotation=don, vertices=kw.get("v", 48))
        o = bpy.context.active_object
        o.data.materials.append(mat)
        return o

    def top(r, yer, mat):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=4, location=yer)
        bpy.ops.object.shade_smooth()
        o = bpy.context.active_object
        o.data.materials.append(mat)
        return o

    dik = (math.pi / 2, 0, 0)
    para = birlestir([silindir(0.0125, 0.0022, (0, 0, 0.0125), dik, m_altin, v=96), silindir(0.0098, 0.0028, (0, 0, 0.0125), dik, m_altin, v=96)])
    futbol = [top(0.11, (0, 0, 0.11), beyaz)]
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=1)
    ico = bpy.context.active_object
    nok = [v.co.normalized() for v in ico.data.vertices]
    bpy.data.objects.remove(ico)
    for q in nok[:12]:
        c = silindir(0.036, 0.012, tuple(q * 0.1045 + type(q)((0, 0, 0.11))), (0, 0, 0), koyu, v=5)
        c.rotation_mode = "QUATERNION"
        c.rotation_quaternion = q.to_track_quat("Z", "Y")
        futbol.append(c)
    futbol = birlestir(futbol)
    araba = [kutu("a", (3.9, 1.7, 0.62), (0, 0, 0.62), kirmizi, 0.16), kutu("b", (2.1, 1.5, 0.62), (-0.15, 0, 1.13), cam, 0.2),
             kutu("c", (1.8, 1.4, 0.12), (-0.15, 0, 1.43), kirmizi, 0.05)]
    araba += [silindir(0.34, 0.25, (x, y, 0.34), dik, koyu) for x in (-1.2, 1.2) for y in (-0.8, 0.8)]
    araba = birlestir(araba)
    agacim = birlestir([silindir(0.22, 2.6, (0, 0, 1.3), (0, 0, 0), agac)]
                       + [top(r, q, yesil) for r, q in ((1.5, (0, 0, 3.6)), (1.1, (-0.9, -0.3, 3.0)), (1.1, (0.95, -0.2, 3.1)), (1.1, (0.1, 0, 4.7)))])
    bpy.ops.mesh.primitive_cylinder_add(radius=5.2, depth=8.6, vertices=3, location=(0, 0, 6.4), rotation=(math.pi / 2, 0, 0))
    ct = bpy.context.active_object
    ct.scale = (1, 0.62, 1)
    ct.rotation_euler = (math.pi / 2, math.pi, 0) if ct.data.vertices[0].co.y < 0 else (math.pi / 2, 0, 0)
    ct.data.materials.append(cati)
    ev = birlestir([kutu("ev", (7.6, 8, 5.0), (0, 0, 2.5), krem, 0.05), ct, kutu("kapi", (1.3, 0.2, 2.3), (0, -4.0, 1.15), cati, 0.03)]
                   + [kutu("p", (1.4, 0.2, 1.2), (x, -4.0, z), cam, 0.03) for x, z in ((-2.4, 1.7), (2.4, 1.7), (-2.4, 3.9), (0, 3.9), (2.4, 3.9))])
    bina = [kutu("bina", (18, 18, 60), (0, 0, 30), krem, 0.3)]
    bina += [kutu("kat", (15.5, 0.6, 1.7), (0, -8.9, 3 + 3.0 * j), cam, 0.05) for j in range(19)]
    bina += [kutu("kat", (0.6, 15.5, 1.7), (-8.9, 0, 3 + 3.0 * j), cam, 0.05) for j in range(19)]
    bina = birlestir(bina)
    # (ağ, yakınındaki domino, x ve y: o dominonun boyu cinsinden)
    esya = [(para, 5, -0.42, -1.15, 0.5), (futbol, 10, -0.45, -1.10, 0.3), (araba, 15, -0.45, -1.45, 0.35), (agacim, 18, -0.45, -1.30, 0),
            (ev, 20, -0.45, -1.35, 0.35), (bina, 24, -0.55, -1.15, 0.3)]

    # hareketli nesneler: her karede dünya konumu + ölçek -> görüntü
    gorusler = [gorus(k) for k in range(KARE + 1)]
    acis = [acilar(k) for k in range(KARE + 1)]

    def canlandir(ad, veri, fn, k0=0, k1=KARE, en_cok=ESIK):
        """fn(k) -> (dünya konumu, ölçek, dönüş). Çok küçük ya da çok büyük görünen kareler gizlenir."""
        o = bagla(bpy.data.objects.new(ad, veri))
        onceki = None
        for k in range(k0, k1 + 1):
            yer, olc, don = fn(k)
            s, c = gorusler[k]
            gor = 0.003 < olc / s < en_cok
            if gor != onceki:
                o.hide_render = not gor
                o.keyframe_insert("hide_render", frame=k + 1)
                onceki = gor
            o.location = (np.asarray(yer) - c) / s
            o.scale = (olc / s,) * 3
            o.rotation_euler = don
            for a in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(a, frame=k + 1)
        sabitle(o, "LINEAR")
        for f, g in ((k0, True),) * (k0 > 0) + ((k1 + 2, True),) * (k1 < KARE):
            o.hide_render = g
            o.keyframe_insert("hide_render", frame=f)
        return o

    k_yer = next(k for k in range(K_CARP, KARE + 1) if H[N - 1] / gorusler[k][0] > 3000)   # dev artık bütün yeri kaplar
    k_yeni = K_CARP + 3
    r_b = 0.17 * H0
    v_b = 0.62 * H0 * FPS / K_ILK                          # bilye hızı (m/sn, ekran zamanı)

    def bilye(k):
        x = X[0] - KD * H0 - r_b + min(0, (k / FPS - VURUS[0])) * v_b
        return (x, 0, r_b), H0, (0, (x / r_b) % (2 * math.pi * 1000), 0)

    bilye_ag = birlestir([top(0.17, (0, 0, 0), kirmizi), silindir(0.172, 0.05, (0, 0, 0), dik, beyaz)])
    for kopya in (0, 1):
        ot = O2 if kopya else np.zeros(3)
        k0, k1 = (k_yeni, KARE) if kopya else (0, k_yer)
        for i in range(N):
            a = ag[(i * 1) % 6] if i < N - 1 else dev_ag
            canlandir(f"Do{kopya}_{i}", a, lambda k: ((X[i], 0, 0) + ot, H[i], (0, 0 if kopya else acis[k][i], 0)), k0, k1,
                      1e9 if i == N - 1 and not kopya else ESIK)
        for i in range(-9, N + 14):
            h = H0 * ORAN ** i
            canlandir(f"Ha{kopya}_{i}", halka[i % 2], lambda k: ((0, 0, 0.0004 * h) + ot, h, (0, 0, 0)), k0, k1, 3000)
        for j, (a, i, dx, dy, rz) in enumerate(esya):
            canlandir(f"Es{kopya}_{j}", a, lambda k: ((X[i] + dx * H[i], dy * H[i], 0) + ot, 1.0, (0, 0, rz)), k0, k1, ESIK / H[i])
        canlandir(f"Bi{kopya}", bilye_ag, lambda k: (np.array(bilye(k - KARE if kopya else k)[0]) + ot, *bilye(k - KARE if kopya else k)[1:]), k0, k1)

    bpy.ops.mesh.primitive_plane_add(size=60000)
    yer = bpy.context.active_object
    yer.data.materials.append(sari[0])
    for k in range(KARE + 1):
        s, c = gorusler[k]
        z = (O2[2] if k >= k_yer else 0.0) - c[2]
        yer.location = (0, 0, z / s - (0.002 if k else 0.002))
        yer.keyframe_insert("location", frame=k + 1)
    sabitle(yer, "CONSTANT")

    # çarpma tozu
    toz = malzeme("Toz", (1.0, 0.86, 0.55), rough=1.0, coat=0.0, emis=0.15)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=3, location=(0, 0, -900))
    bpy.ops.object.shade_smooth()
    tz = bpy.context.active_object
    tz.data.materials.append(toz)
    rng = random.Random(3)
    hn = H[N - 1]
    for n in range(70):
        u, sg = rng.random(), rng.choice((-1, 1))
        if n % 4 == 0:
            p, d = np.array([X[N - 1] + hn, (u - 0.5) * KW * hn, 0]), np.array([1.0, u - 0.5, 0.25])
        else:
            p, d = np.array([X[N - 1] + u * hn, sg * KW / 2 * hn, 0]), np.array([0.2, sg, 0.35])
        v, r = rng.uniform(0.15, 0.5), rng.uniform(0.02, 0.055)

        def duman(k):
            e = 1 - math.exp(-(k - K_CARP + 1) / 5)
            return p + d * v * e * hn, r * hn * (0.3 + e), (0, 0, 0)
        canlandir(f"To{n}", tz.data, duman, K_CARP, k_yer, 60)

    # kamera, güneş, boy yazısı (hepsi görüntü uzayında sabit)
    cam_v = bpy.data.cameras.new("Kamera")
    cam_v.sensor_fit, cam_v.sensor_height, cam_v.lens = "VERTICAL", 36, 42
    cam_v.clip_start, cam_v.clip_end = 0.02, 200000
    co = bagla(bpy.data.objects.new("Kamera", cam_v))
    co.location = KAM_YER
    from mathutils import Vector
    co.rotation_euler = (Vector(KAM_HEDEF) - Vector(KAM_YER)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    l = bpy.data.lights.new("Gunes", "SUN")
    l.energy, l.angle, l.color = 5.2, 0.06, (1, 0.95, 0.86)
    g = bagla(bpy.data.objects.new("Gunes", l))
    g.rotation_euler = Vector((0.55, 0.62, -0.95)).to_track_quat("-Z", "Y").to_euler()

    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    ym = malzeme("Yazi", (1.0, 1.0, 1.0), rough=0.5, coat=0.0, emis=0.9)
    bas = [0] + [round(VURUS[i] * FPS) for i in range(1, N)] + [K_CARP + 9]
    for i in range(N + 1):
        c = bpy.data.curves.new(f"Y{i}", "FONT")
        c.body, c.font, c.size, c.extrude = yazi_boy(H[i % N]), font, 0.021, 0.0004
        c.align_x, c.align_y = "CENTER", "CENTER"
        c.materials.append(ym)
        o = bagla(bpy.data.objects.new(f"Y{i}", c))
        o.parent = co
        o.location = (0, 0.056, -0.2)
        for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            setattr(o, a, False)
        for f, gz in ((-60, True), (bas[i] + 1, False)) + (((bas[i + 1] + 1, True),) if i < N else ()):
            o.hide_render = gz
            o.keyframe_insert("hide_render", frame=f)
        for d, b in ((0, 1.22 if 0 < i < N else 1.0), (5, 1.0)):      # sayı değişince küçük bir atım
            o.scale = (b,) * 3
            o.keyframe_insert("scale", frame=bas[i] + 1 + d)
    return sc


KAM_YER = (-1.9, -4.4, 1.75)
KAM_HEDEF = (1.55, 0.0, 0.95)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/dev")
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
        sc.render.use_motion_blur = k > K_CARP - 8      # yavaş karelerde etkisi görünmez, süreyi ikiye katlar
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
