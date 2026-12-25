"""
3D Shorts: "Kaç Köşe Yuvarlanır?" (E4: tırmanan karşılaştırma) - 3, 4, 6, 8, 12 köşe, daire ve sürpriz.

Hepsi aynı rampaya düşer, aynı hızla itilir. Köşeli cisim her köşesine çarptığında enerji yitirir:
3 ve 4 tek takla atıp kalır, 6 yarı yolda sallanıp durur, 8 zar zor varır, 12 ve daire rahat gider.
Sonda yine "3" yazar: kenarları kavisli üçgen (Reuleaux) genişliği sabit olduğu için çarpmadan yuvarlanır (doruk).

Fizik: kaymadan yuvarlanan rijit cisim. Çokgen, köşesi üstünde ters sarkaç gibi döner; köşe değişiminde
açısal momentum korunur (esnemesiz çarpma). Daire ve Reuleaux için enerji korunumu, destek fonksiyonu h(θ).

Kullanım:
    python3 blender3d/kac_kose.py --cikti cikti/kose --onizleme --kareler 1,40,100
    python3 blender3d/kac_kose.py --cikti cikti/kose --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/kose --video videolar/3d-27-kac-kose.mp4 --yazi-y 0.06 --yazi "HOW MANY CORNERS\\nUNTIL IT ROLLS?"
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
from halka_atma import malzeme  # noqa: E402
from ziplama_yuzde import kutu, sabitle, tup  # noqa: E402

FPS = 30
G = 24.0
R = 0.50                     # merkez-köşe uzaklığı (hepsinde aynı)
EGIM = math.radians(4.0)
V0 = 3.2                     # itişten sonraki merkez hızı (hepsinde aynı)
BOY = 2.70                   # başlangıç merkezinden rampa ucuna
SOL = 0.72                   # rampanın başlangıç merkezinin solunda kalan kısmı
RX, RZ = -1.72, 0.35         # rampa yüzeyinde başlangıç noktası (dünya)
KAL = 0.16                   # rampa kalınlığı
DER = 0.62                   # cisim derinliği
BARDAK_R = 0.97
BX, BZ = 1.87, -0.34         # bardak ağzı
DUS = 0.30                   # tüpten rampaya düşüş süresi
DT = 1 / 3000

# (köşe sayısı, yazı, süre, renk)   0: daire, -3: Reuleaux
DENEME = [
    (3, "3", 1.95, (1.00, 0.02, 0.05)),
    (4, "4", 1.95, (1.00, 0.20, 0.0)),
    (6, "6", 3.00, (1.00, 0.60, 0.0)),
    (8, "8", 2.55, (0.02, 0.65, 0.08)),
    (12, "12", 2.10, (0.0, 0.42, 0.95)),
    (0, "0", 2.20, (0.35, 0.06, 1.0)),
    (-3, "3", 1.56, (1.00, 0.02, 0.05)),
]
BEKLE = [0.10, 0.25, 0.25, 0.25, 0.25, 0.25, 0.70, 0.10]     # rampaya konma ile itiş arası
BAS = [sum(d[2] for d in DENEME[:i]) for i in range(len(DENEME) + 1)]
SURE = BAS[-1]
KARE = round(SURE * FPS)


def dunya(s, h):
    """Rampa koordinatı (s: yüzey boyunca, h: yüzeye dik) -> dünya (x, z)."""
    return (RX + s * math.cos(EGIM) + h * math.sin(EGIM), RZ - s * math.sin(EGIM) + h * math.cos(EGIM))


def kontur(n):
    """Cismin gövde koordinatındaki dış çizgisi; başlangıçta düz yüzü (ya da yayı) aşağıda."""
    if n == 0:
        return [(R * math.cos(2 * math.pi * k / 128), R * math.sin(2 * math.pi * k / 128)) for k in range(128)]
    m = abs(n)
    kose = [(R * math.sin(math.pi / m + 2 * math.pi * k / m), -R * math.cos(math.pi / m + 2 * math.pi * k / m))
            for k in range(m)]
    if n > 0:
        return kose
    p, w = [], R * math.sqrt(3)
    for k in range(3):       # her kenar, karşı köşe merkezli yay
        a, b, c = kose[k], kose[(k + 1) % 3], kose[(k + 2) % 3]
        t0 = math.atan2(a[1] - c[1], a[0] - c[0])
        d = (math.atan2(b[1] - c[1], b[0] - c[0]) - t0 + math.pi) % (2 * math.pi) - math.pi
        p += [(c[0] + w * math.cos(t0 + d * j / 40), c[1] + w * math.sin(t0 + d * j / 40)) for j in range(40)]
    return p


def eylemsizlik(p):
    """k² = I/m (ağırlık merkezi etrafında), çokgen formülü."""
    ust = alt = 0.0
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        c = x0 * y1 - x1 * y0
        alt += c
        ust += c * (x0 * x0 + x0 * x1 + x1 * x1 + y0 * y0 + y0 * y1 + y1 * y1)
    return ust / (6 * alt)


def destek(n, th):
    """h(θ), h'(θ): merkezin yüzeyden yüksekliği (daire / Reuleaux)."""
    if n == 0:
        return R, 0.0
    f = (th + math.pi / 6) % (2 * math.pi / 3) - math.pi / 6    # 0: yayın ortası, π/3: köşe
    w = R * math.sqrt(3)
    if f < math.pi / 6:
        return w - R * math.cos(f), R * math.sin(f)
    f -= math.pi / 3
    return R * math.cos(f), -R * math.sin(f)


def koseler(i, x, z, th):
    """Dünya koordinatında dış çizgi. th: saat yönünde dönüş; başlangıçta rampaya yatık."""
    a = -(th + EGIM)
    c, s = math.cos(a), math.sin(a)
    return [(x + px * c - pz * s, z + px * s + pz * c) for px, pz in kontur(DENEME[i][0])]


def temaslar(i, x, z, th, v, w, k2):
    """Uçan cismin rampa ucu, bardak ağzı ve bardağın iç yüzüyle sürtünmesiz teması (sekme 0.1)."""
    p = koseler(i, x, z, th)
    bul = []                 # (temas noktası, cisme doğru normal, derinlik)
    ex, ez = dunya(BOY, 0)
    for qx, qz in ((ex, ez), (ex - KAL * math.sin(EGIM), ez - KAL * math.cos(EGIM)),
                   (BX - BARDAK_R, BZ), (BX + BARDAK_R, BZ)):
        if math.hypot(qx - x, qz - z) >= R:
            continue
        en = None
        for (x0, z0), (x1, z1) in zip(p, p[1:] + p[:1]):
            L = math.hypot(x1 - x0, z1 - z0)
            nx, nz = (z1 - z0) / L, -(x1 - x0) / L          # dışa normal (saat yönü tersi çizgi)
            d = (qx - x0) * nx + (qz - z0) * nz             # < 0: içeride
            if en is None or d > en[0]:
                en = (d, nx, nz)
        if en[0] < 0:
            bul.append((qx, qz, -en[1], -en[2], -en[0]))
    ic = [q for q in p if q[1] < BZ]
    if ic:
        q = min(ic)
        if BX - BARDAK_R - q[0] > 0:
            bul.append((*q, 1.0, 0.0, BX - BARDAK_R - q[0]))
        q = max(ic)
        if q[0] - BX - BARDAK_R > 0:
            bul.append((*q, -1.0, 0.0, q[0] - BX - BARDAK_R))
    guc = 0.0
    for qx, qz, nx, nz, d in bul:
        rx, rz = qx - x, qz - z
        vn = (v[0] + w * rz) * nx + (v[1] - w * rx) * nz
        if vn < 0:
            c = rz * nx - rx * nz
            j = -1.1 * vn / (1 + c * c / k2)
            v[0] += j * nx
            v[1] += j * nz
            w += j * c / k2
            guc = max(guc, -vn)
        x, z = x + nx * d, z + nz * d
    return x, z, w, guc


def benzet(i):
    """Bir deneme: t=0 itiş. Her kare (x, z, açı), olaylar [(t, tür, güç)]."""
    n, _, sure, _ = DENEME[i]
    k2 = eylemsizlik(kontur(n))
    yol, olay = [], []
    s = th = 0.0
    a = math.pi / n if n > 0 else 0
    ph = -a
    if n > 0:
        I = k2 + R * R
        mu = (k2 + R * R * math.cos(2 * a)) / I
        w = V0 / R
        h = R * math.cos(a)
        pv = R * math.sin(a)          # dayanak köşesi (s)
    else:
        h, dh = destek(n, 0)
        w = V0 / math.hypot(h, dh)
        E = 0.5 * w * w * (k2 + h * h + dh * dh) + G * h * math.cos(EGIM)
    durdu, ucus, dibe, son_ic = False, None, False, 0.0
    kare_adim = round(1 / FPS / DT)
    for q in range(round((sure + 0.6) / DT) + 1):
        t = q * DT
        if ucus is None:
            x, z = dunya(s, h)
        if q % kare_adim == 0:
            yol.append((x, z, th))
        if ucus is None and durdu and t >= sure - BEKLE[i + 1] - 0.53:
            ucus = [0.0, 0.0]         # rampa çekildi: serbest düşüş
            w = 0.0
        if ucus is not None:
            ucus[1] -= G * DT
            x += ucus[0] * DT
            z += ucus[1] * DT
            th += w * DT
            if not durdu:
                x, z, w, guc = temaslar(i, x, z, th, ucus, w, k2)
                if guc > 0.5 and t - son_ic > 0.12:
                    olay.append((t, "ic", guc))
                    son_ic = t
                if not dibe and z < BZ - 0.05:
                    dibe = True
                    olay.append((t, "bardak", 1.0))
            continue
        if durdu:
            continue
        if n > 0:
            w += G * R / I * math.sin(ph + EGIM) * DT
            ph += w * DT
            th += w * DT
            if ph >= a and w > 0:
                olay.append((t, "kose", w * R))
                w *= max(mu, 0.0)
                th -= ph - a
                ph = -a
                pv += 2 * R * math.sin(a)
                durdu = w < 0.05
            elif ph <= -a and w < 0:
                olay.append((t, "geri", -w * R))
                w *= max(mu, 0.0)
                th -= ph + a
                if -w < 0.05:
                    durdu, ph = True, -a
                else:
                    ph = a
                    pv -= 2 * R * math.sin(a)
            s = pv + R * math.sin(ph)
            h = R * math.cos(ph)
            vs, vh = w * h, -w * R * math.sin(ph)
        else:
            h, dh = destek(n, th)
            w = math.sqrt(max(0.0, 2 * (E - G * (h * math.cos(EGIM) - s * math.sin(EGIM))) / (k2 + h * h + dh * dh)))
            assert w > 0.5, "daire/Reuleaux durdu"
            s += w * h * DT
            th += w * DT
            vs, vh = w * h, w * dh
        if s >= BOY:
            c, si = math.cos(EGIM), math.sin(EGIM)
            ucus = [vs * c + vh * si, -vs * si + vh * c]
            olay.append((t, "uc", math.hypot(*ucus)))
    return yol, olay


SIM = [benzet(i) for i in range(len(DENEME))]


def konum(i, t):
    """Denemenin itişten t saniye sonraki (x, z, açı) değeri; t<0: tüpten düşüş."""
    if t < 0:
        x, z, th = SIM[i][0][0]
        d = min(0.0, t + BEKLE[i])
        return x, z + 0.5 * G * d * d, th
    return SIM[i][0][min(round(t * FPS), len(SIM[i][0]) - 1)]


def gecti(i):
    return any(o[1] == "bardak" for o in SIM[i][1])


def rampa_cek(t):
    """0: yerinde, 1: duvarın içinde. Başarısız denemeden sonra kısa süre çekilir."""
    for i in range(len(DENEME)):
        if gecti(i):
            continue
        d = t - BAS[i + 1] + BEKLE[i + 1]
        if -0.66 <= d <= -0.09:
            u = min(1.0, (d + 0.66) / 0.12) if d < -0.3 else max(0.0, min(1.0, (-0.09 - d) / 0.12))
            return u * u * (3 - 2 * u)
    return 0.0


def denetle():
    sonuc = [gecti(i) for i in range(len(DENEME))]
    assert sonuc == [False, False, False, True, True, True, True], sonuc
    # rampaya / bardağa girme (her kare, her köşe)
    en = 0.0
    for i in range(len(DENEME)):
        uc = next((o[0] for o in SIM[i][1] if o[1] == "uc"), 99)
        for k, (x, z, th) in enumerate(SIM[i][0]):
            t = k / FPS
            if rampa_cek(BAS[i] + t) > 0 or t > DENEME[i][2]:
                continue
            for px, pz in koseler(i, x, z, th):
                dx, dz = px - RX, pz - RZ
                s = dx * math.cos(EGIM) - dz * math.sin(EGIM)
                h = dx * math.sin(EGIM) + dz * math.cos(EGIM)
                if s < BOY and -0.5 < h < 0:
                    g = -h if t < uc else min(-h, BOY - s)
                    if g > en:
                        en, yer = g, (i, k)
                if t > uc and BZ - 2 < pz < BZ:
                    g = abs(px - BX) - BARDAK_R
                    assert g < 0.03, f"deneme {i} kare {k}: bardak kenarına giriyor {g:.3f}"
    assert en < 0.03, f"rampaya giriyor {en:.3f} {yer}"
    t_son = BAS[-2] + next(o[0] for o in SIM[-1][1] if o[1] == "bardak")
    assert 0.30 <= SURE - t_son <= 0.65, SURE - t_son
    for i, d in enumerate(DENEME):   # durma / varma yeni denemeden önce
        son = [o[0] for o in SIM[i][1] if o[1] != "ic"][-1]
        print(f"  {d[0]:>3}: {'GEÇTİ' if sonuc[i] else 'kaldı'} son olay {son:.2f}/{d[2]:.2f} sn,",
              f"durduğu yer {max(p[0] for p in SIM[i][0]):.2f}, uç hızı",
              next((round(o[2], 2) for o in SIM[i][1] if o[1] == 'uc'), "-"))
        assert son < d[2] - (0.25 if sonuc[i] else 0.60 + BEKLE[i + 1]), i
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    print(f"[denetim] {KARE} kare, doruk {t_son:.2f}/{SURE:.2f} sn, en uzun sessizlik {ara} kare, en derin temas {en:.3f}")


def olaylar():
    taban = [220.0, 246.9, 293.7, 329.6, 392.0, 440.0, 523.25]
    o = []
    for i, d in enumerate(DENEME):
        k0 = round(BAS[i] * FPS)
        o.append({"kare": k0, "tur": "tik", "nota": 1046.5, "guc": 1.5})
        o.append({"kare": round((BAS[i] - BEKLE[i]) * FPS) % KARE, "tur": "ahsap", "nota": 330, "guc": 1.1})
        sayac = 0
        for t, tur, guc in SIM[i][1]:
            k = round((BAS[i] + t) * FPS) % KARE
            if tur in ("kose", "geri"):
                if d[0] <= 4 and tur == "kose":
                    o.append({"kare": k, "tur": "bonk"})
                elif guc > 0.12:
                    sayac += 1
                    adim = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24][min(sayac - 1, 10)] if tur == "kose" else 0
                    o.append({"kare": k, "tur": "tik", "nota": taban[i] * 2 * 2 ** (adim / 12),
                              "guc": min(1.6, 0.35 + guc / 2.5)})
            elif tur == "bardak":
                if i == len(DENEME) - 1:
                    o.append({"kare": k, "tur": "final"})
                else:
                    o.append({"kare": k, "tur": "cam", "nota": [0, 0, 0, 784.0, 880.0, 987.8][i], "uzunluk": 0.5})
        if d[0] <= 0:                 # pürüzsüz yuvarlanma: yükselen küçük notalar
            uc = next(x[0] for x in SIM[i][1] if x[1] == "uc")
            for j in range(1, int(uc / 0.15) + 1):
                o.append({"kare": round((BAS[i] + 0.15 * j) * FPS), "tur": "tik",
                          "nota": taban[i] * 2 ** ([0, 4, 7, 12, 16, 19, 24, 28, 31, 36][min(j - 1, 9)] / 12), "guc": 0.9})
        elif not gecti(i):            # rampa çekiliyor
            o.append({"kare": round((BAS[i + 1] - BEKLE[i + 1] - 0.60) * FPS), "tur": "zip", "nota": 392.0})
    return sorted(o, key=lambda a: a["kare"])


def prizma(ad, p, der, mat, pah):
    """Dış çizgiyi y ekseninde kalınlaştırır; kenarları yumuşatılmış."""
    n = len(p)
    v = [(x, -der / 2, z) for x, z in p] + [(x, der / 2, z) for x, z in p]
    f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[k, k + n, (k + 1) % n + n, (k + 1) % n] for k in range(n)]
    m = bpy.data.meshes.new(ad)
    m.from_pydata(v, [], f)
    m.update()
    o = bpy.data.objects.new(ad, m)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    b = o.modifiers.new("Pah", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = pah, 4, "ANGLE", math.radians(25)
    for pol in m.polygons:
        pol.use_smooth = True
    wn = o.modifiers.new("Normal", "WEIGHTED_NORMAL")
    wn.keep_sharp = False
    return o


def piston_x(t):
    """Pistonun ucunun başlangıç temas noktasına göre konumu (s)."""
    for i in range(len(DENEME) + 1):
        d = t - BAS[i]
        if -0.12 <= d < 0:
            return -0.55 * (-d / 0.12)
        if 0 <= d < 0.04:
            return 2.0 * d
        if 0.04 <= d < 0.34:
            u = (d - 0.04) / 0.30
            return 0.08 - 0.63 * u * u * (3 - 2 * u)
    return -0.55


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
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.12, 0.22, 0.42, 1)
    bg.inputs[1].default_value = 0.35
    sc.world = w

    # arka duvar: koyu petrol mavisi, altıgen kabartma
    kutu("Arka", (14, 0.2, 18), (0, 1.32, 0), malzeme("Arka", (0.004, 0.014, 0.034), rough=0.9, coat=0.0))
    ton = [malzeme(f"Karo{j}", c, rough=0.75, coat=0.0)
           for j, c in enumerate([(0.008, 0.045, 0.095), (0.012, 0.060, 0.120), (0.006, 0.034, 0.075)])]
    alti = [(0.37 * math.cos(math.pi / 3 * k + math.pi / 6), 0.37 * math.sin(math.pi / 3 * k + math.pi / 6)) for k in range(6)]
    ilk = [prizma(f"A{j}", alti, 0.2, m, 0.04) for j, m in enumerate(ton)]
    for o in ilk:
        o.location = (0, 0, -60)
    dx, dz = 0.68, 0.59
    for a in range(-6, 7):
        for b in range(-11, 12):
            o = ilk[(a * 7 + b * 5 + a * b) % 3].copy()
            o.location = (a * dx + (b % 2) * dx / 2, 1.20, b * dz)
            sc.collection.objects.link(o)

    def anim(o, yol, fn):
        for k in range(KARE + 1):
            setattr(o, yol, fn((k % KARE) / FPS))
            o.keyframe_insert(yol, frame=k + 1)
        sabitle(o, "LINEAR")

    # rampa: arkadaki duvara çekilebilen parlak levha
    uz = BOY + SOL - 0.02
    rampa = kutu("Rampa", (uz, 1.0, KAL), (0, 0, 0), malzeme("Rampa", (0.70, 0.74, 0.82), rough=0.25, coat=1.0), 0.03)
    rampa.rotation_euler = (0, EGIM, 0)
    mx, mz = dunya(uz / 2 - SOL, -KAL / 2)
    anim(rampa, "location", lambda t: (mx, 1.75 * rampa_cek(t), mz))

    # piston (rampa eğiminde)
    turuncu = malzeme("Piston", (1.0, 0.45, 0.02), rough=0.2, coat=1.0)
    celik = malzeme("Celik", (0.55, 0.60, 0.70), rough=0.25, coat=0.5)
    zp = 0.24
    kafa = kutu("PistonKafa", (0.10, 0.42, 0.30), (0, 0, 0), turuncu, 0.03)
    kol = kutu("PistonKol", (1.6, 0.12, 0.12), (0, 0, 0), celik, 0.03)
    for o in (kafa, kol):
        o.rotation_euler = (0, EGIM, 0)

    def temas(i):            # cismin piston yüksekliğindeki sol sınırı (s)
        p = kontur(DENEME[i % len(DENEME)][0])
        alt = min(z for _, z in p)
        return min(x0 + (x1 - x0) * ((q - z0) / (z1 - z0))
                   for q in [alt + zp + d for d in (-0.14, -0.07, 0.0, 0.07, 0.14)]
                   for (x0, z0), (x1, z1) in zip(p, p[1:] + p[:1]) if (z0 - q) * (z1 - q) <= 0 and z0 != z1)

    def kafa_yeri(t, geri):
        i = max(j for j in range(len(DENEME) + 1) if j == 0 or BAS[j] - BEKLE[j] - 0.02 <= t)
        x, z = dunya(temas(i) + piston_x(t) - 0.05 - geri, zp)
        return x, 0, z
    anim(kafa, "location", lambda t: kafa_yeri(t, 0))
    anim(kol, "location", lambda t: kafa_yeri(t, 0.84))

    # besleme tüpü
    boru_mat = malzeme("Boru", (0.0, 0.36, 0.46), rough=0.2, coat=1.0)
    ic = R + 0.05
    tup("Tup", ic, ic + 0.09, 6, boru_mat).location = (SIM[0][0][0][0], 0, RZ + 1.62)
    tup("TupAgiz", ic + 0.05, ic + 0.16, 0.22, boru_mat).location = (SIM[0][0][0][0], 0, RZ + 1.52)

    # bardak
    altin = malzeme("Altin", (1.0, 0.36, 0.0), rough=0.22, coat=1.0, emis=0.05)
    tup("Bardak", BARDAK_R, BARDAK_R + 0.07, 6, altin).location = (BX, 0, BZ - 6)
    tup("BardakAgiz", BARDAK_R, BARDAK_R + 0.14, 0.20, altin).location = (BX, 0, BZ - 0.20)
    sok = altin.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    goller = [BAS[i] + next(o[0] for o in SIM[i][1] if o[1] == "bardak") for i in range(len(DENEME)) if gecti(i)]
    for t, v in [(0, 0.05)] + [p for g in goller for p in
                               ((g - 0.03, 0.05), (g + 0.05, 1.3 if g == goller[-1] else 0.5), (g + 0.36, 0.05))]:
        sok.default_value = v
        sok.keyframe_insert("default_value", frame=t * FPS + 1)

    # doruk: konfeti (son karede kaybolur)
    t_gol = goller[-1]
    rng = random.Random(11)
    renkler = [d[3] for d in DENEME[:6]]
    km = [malzeme(f"Kn{j}", c, rough=0.3, emis=0.5) for j, c in enumerate(renkler)]
    for n in range(110):
        o = kutu(f"Konfeti{n}", (0.11, 0.11, 0.03), (0, 0, -50), km[n % 6], 0.008)
        yatx, yaty, dik = rng.gauss(-0.9, 1.9), rng.uniform(-1.6, 0.2), rng.uniform(5.5, 12.5)
        don = [rng.uniform(-11, 11) for _ in range(3)]
        for k in range(int(t_gol * FPS) - 1, KARE + 1):
            d = max(0.0, k / FPS - t_gol)
            o.location = (BX + yatx * d, yaty * d, BZ - 0.1 + dik * d - 0.5 * 14 * d * d)
            o.rotation_euler = [q * d for q in don]
            o.scale = (max(0.001, 0.001 if d <= 0 else min(1.0, (SURE - k / FPS) / 0.13)),) * 3
            for yol in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(yol, frame=k + 1)
        sabitle(o, "LINEAR")

    # cisimler: köşelerinde beyaz noktalar
    beyaz = malzeme("Beyaz", (0.95, 0.95, 0.95), rough=0.35, coat=0.3, emis=0.25)
    font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
    for i, (n, yazi, sure, renk) in enumerate(DENEME):
        mat = malzeme(f"Cisim{i}", renk, rough=0.22, coat=0.8, emis=0.12)
        govde = prizma(f"Cisim{i}", kontur(n), DER, mat, 0.035)
        govde.rotation_mode = "XYZ"
        m = abs(n)
        for k in range(m):
            a = math.pi / m + 2 * math.pi * k / m
            r, u = (0.060, 0.66) if m <= 4 else (0.050, 0.78) if m <= 8 else (0.040, 0.84)
            u = u if n > 0 else 0.74
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.03, vertices=32, rotation=(math.radians(90), 0, 0),
                                                location=(R * u * math.sin(a), -DER / 2 - 0.004, -R * u * math.cos(a)))
            d = bpy.context.active_object
            d.data.materials.append(beyaz)
            d.parent = govde
        # görünür aralık: tüpten düşüş .. aşağı çıkış; son denemeden sonra başa sarar
        b = round(BAS[i] * FPS)
        ilk_k, son_k = b - round((DUS + BEKLE[i]) * FPS) - 6, b + round(sure * FPS) + 12
        araliklar = [(ilk_k, son_k, 0)]
        if i == 0:
            araliklar.append((KARE + ilk_k, KARE + 1, KARE))
        if i == len(DENEME) - 1:
            araliklar.append((0, son_k - KARE, -KARE))
        parca = [govde] + list(govde.children)
        for o in parca:
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=-60)
        for k0, k1, kay in sorted(araliklar):
            for k in range(max(k0, -20), k1 + 1):
                x, z, th = konum(i, (k - kay - b) / FPS)
                govde.location = (x, 0, z)
                govde.rotation_euler = (0, th + EGIM, 0)
                govde.keyframe_insert("location", frame=k + 1)
                govde.keyframe_insert("rotation_euler", frame=k + 1)
            for o in parca:
                for kare, gizli in ((max(k0, -20), False), (k1 + 1, True)):
                    o.hide_render = gizli
                    o.keyframe_insert("hide_render", frame=kare + 1)
        for o in parca:
            sabitle(o, "LINEAR")

        # köşe sayısı
        c = bpy.data.curves.new(f"Y{i}", "FONT")
        c.body, c.font = yazi, font
        c.size, c.extrude, c.bevel_depth = 2.7, 0.07, 0.015
        c.align_x, c.align_y = "CENTER", "CENTER"
        y = bpy.data.objects.new(f"Sayi{i}", c)
        y.rotation_euler = (math.radians(90), 0, 0)
        y.location = (0.85, 0.85, 2.35)
        sc.collection.objects.link(y)
        c.materials.append(malzeme(f"Ym{i}", renk, rough=0.45, coat=0.0, emis=0.30))
        b = max(0, round((BAS[i] - BEKLE[i]) * FPS))
        son = round((BAS[i + 1] - BEKLE[i + 1] * (i < len(DENEME) - 1)) * FPS)
        for kare, gizli in ((-60, True), (b + 1, False), (son + 1, True)):
            y.hide_render = gizli
            y.keyframe_insert("hide_render", frame=kare)
        for d, s in ((0, 1.25), (5, 1.0)):
            y.scale = (s, s, s)
            y.keyframe_insert("scale", frame=b + 1 + d)

    def isik(ad, yer, enerji, boyut, renk, hedef):
        l = bpy.data.lights.new(ad, "AREA")
        l.energy, l.size, l.color = enerji, boyut, renk
        o = bpy.data.objects.new(ad, l)
        o.location = yer
        sc.collection.objects.link(o)
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"

    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.12, 0, 0.25)
    sc.collection.objects.link(hedef)
    isik("Anahtar", (-3.5, -5.5, 6.5), 640, 3.5, (1, 0.96, 0.92), hedef)
    isik("Dolgu", (4, -5, 0), 230, 3, (0.7, 0.8, 1), hedef)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    cam.lens = 50
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.12, -13.4, 1.6)
    sc.collection.objects.link(co)
    c = co.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    sc.camera = co
    return sc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/kose")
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
