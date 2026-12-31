"""
3D Shorts #46: "Kurabiye Kalıbı" (F8: sek-sek-TIK, sonsuz dalış) - 36 minik kurabiye (kalp, yıldız, çiçek) dev
kurabiyelerin üstünden girdap gibi aynı yöne takla atarak seker ve KENDİ ŞEKLİNDEKİ yuvaya döne döne tık diye oturur.
Ortadaki tek boş yuvada yuvarlak bir minik kalıp daha vardır; kamera oraya dalar.

3d-40 ve 3d-43'ten farkı: altıgen dizilim, şekil eşleştirme, girdap yönlü akış (karşıdan karşıya değil), sürekli dönen kamera.

Döngü: seviye k = seviye 0'ın S^k katı ve k*60° dönmüşü; zamanı t - (k-1)*SURE. Kamera ve güneş t = SURE'de 1/S kat
yaklaşmış ve 60° dönmüştür: ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/kurabiye_kalip.py --cikti cikti/kurabiye --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/kurabiye --video videolar/3d-46-kurabiye-kalip.mp4 --imza-yok
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

FPS, SURE = 30, 8.0
KARE = int(FPS * SURE)
BUY = 7.5                               # bir seviyenin büyütmesi
S = 1 / BUY
KENAR = 3.525                           # yuvarlak kalıbın yarıçapı (hücre aralığı 1) = ortadaki deliğin 7,5 katı
UST = 0.092                             # kurabiyenin kalıp düzleminden yüksekliği
G = 10.0
T_ILK, T_SON, T_DALIS = 0.10, 6.15, 5.75
FI = math.pi / 3
TILT, YAW, KAM_D, LENS = math.radians(33), math.radians(10), 3.95, 52
YON = 1                                 # girdabın yönü


def xy(q, r):
    return q + 0.5 * r, r * math.sqrt(3) / 2


def halka(q, r):
    return max(abs(q), abs(r), abs(q + r))


def sarmal():
    """Dıştan içe halkalar; her halkada iki karşılıklı koldan sırayla."""
    out = []
    for h in (3, 2, 1):
        hal = sorted([(q, r) for q in range(-h, h + 1) for r in range(-h, h + 1) if halka(q, r) == h],
                     key=lambda c: math.atan2(xy(*c)[1], xy(*c)[0]) % (2 * math.pi))
        m = len(hal) // 2
        out += [p for a in range(m) for p in (hal[a], hal[a + m])]
    return out


YUVA = sarmal()


def sekil(q, r):
    return ("kalp", "yildiz", "cicek")[(q - r) % 3]


# ------------------------------------------------------------- uçuş (birim: dev hücre aralığı; seviye k'nın kendi yönünde)
def dev(i):
    return np.array([math.cos(i * FI), math.sin(i * FI)])


def ucuslar():
    rng = np.random.default_rng(46)
    x = np.linspace(0, 1, len(YUVA))
    oturus = T_ILK + (T_SON - T_ILK) * (x - 0.07 * np.sin(math.pi * x) * x)
    out, izler = [], []
    for m, c in enumerate(YUVA):
        hx, hy = xy(*c)
        hedef = np.array([hx * S, hy * S, 0.0])
        sektor = math.atan2(hy, hx) / FI
        for deneme in range(20000):
            b = round(sektor - YON * rng.uniform(0.5, 1.3))
            a = b - YON
            teg = lambda i: YON * np.array([-math.sin(i * FI), math.cos(i * FI)])  # noqa: E731
            pa = dev(a) * rng.uniform(0.86, 1.04) + teg(a) * rng.uniform(-0.15, 0.15)
            pb = dev(b) * rng.uniform(0.84, 1.0) + teg(b) * rng.uniform(-0.12, 0.18)
            z = UST + 0.10 * S
            h1, h2 = rng.uniform(0.24, 0.38), rng.uniform(0.34, 0.50)
            s1 = 2 * math.sqrt(2 * h1 / G)
            s2 = math.sqrt(2 * h2 / G) + math.sqrt(2 * (h2 + z) / G)
            u = dict(yuva=c, hedef=hedef, p1=np.array([*pa, z]), p2=np.array([*pb, z]), s1=s1, s2=s2,
                     v1=math.sqrt(2 * G * h1), v2=math.sqrt(2 * G * h2), a=a % 6, b=b % 6,
                     gel=teg(a) * rng.uniform(1.1, 1.5) - dev(a) * rng.uniform(-0.1, 0.5),
                     tw=rng.uniform(1.2, 2.4) * rng.choice([-1, 1]))
            u["t3"] = float(oturus[m])
            u["t2"] = u["t3"] - s2
            u["t1"] = u["t2"] - s1
            u["t0"] = u["t1"] - 0.55
            iz = {f: konum(u, f / 60)[0] for f in range(math.ceil(u["t0"] * 60), math.floor(u["t3"] * 60) + 1)}
            if all(np.sum((iz[f] - es[f]) ** 2) > (0.88 * S) ** 2 for es in izler[-24:] for f in iz.keys() & es.keys()):
                break
        else:
            raise AssertionError(f"yuva {c} için çarpışmasız yol yok")
        out.append(u)
        izler.append(iz)
    return out


def takla(yon, x):
    """Gidiş yönüne doğru tam tur (x: 0..1)."""
    n = math.hypot(*yon[:2])
    return Quaternion((-yon[1] / n, yon[0] / n, 0), 2 * math.pi * x)


def konum(u, t):
    """(merkez, dönme): dev kurabiyelere hep düz yüzüyle basar; son sıçrayışta şekli yuvasına denk gelecek biçimde döner."""
    if t >= u["t3"]:
        x = t - u["t3"]
        z = -0.24 * S * math.sin(min(1, x / 0.12) * math.pi) * math.exp(-x / 0.10)
        return u["hedef"] + np.array([0, 0, z]), Quaternion((1, 0, 0, 0))
    if t >= u["t2"]:
        x = (t - u["t2"])
        r = x / u["s2"]
        e = 1 - (1 - min(1, r / 0.93)) ** 1.6                       # deliğin üstüne gelir, sonra düz iner
        p = u["p2"] + (u["hedef"] - u["p2"]) * e
        p[2] = u["p2"][2] + u["v2"] * x - G * x * x / 2
        c = min(1, r / 0.86)
        c = c * c * (3 - 2 * c)
        return p, takla(u["hedef"] - u["p2"], c) @ Quaternion((0, 0, 1), u["tw"] * (1 - c))
    if t >= u["t1"]:
        x = t - u["t1"]
        r = x / u["s1"]
        p = u["p1"] + (u["p2"] - u["p1"]) * r
        p[2] = u["p1"][2] + u["v1"] * x - G * x * x / 2
        return p, takla(u["p2"] - u["p1"], r * r * (3 - 2 * r)) @ Quaternion((0, 0, 1), u["tw"] * (2 - r))
    x = u["t1"] - t
    p = u["p1"] - np.array([*u["gel"], 0]) * x + np.array([0, 0, 1.6 * x + G * x * x / 2])
    return p, takla(u["gel"], -min(1.0, x / 0.5)) @ Quaternion((0, 0, 1), u["tw"] * (2 + x))


UCUS = ucuslar()
UC = {u["yuva"]: u for u in UCUS}
VURUS = {}
for _u in UCUS:
    for _i, _t, _p in ((_u["a"], _u["t1"], _u["p1"]), (_u["b"], _u["t2"], _u["p2"])):
        VURUS.setdefault((_i + 1) % 6, []).append((_t, _p[:2] - dev(_i)))      # vurulan devin kendi seviyesindeki sektörü
SEKTOR = {(1, 0): 0, (0, 1): 1, (-1, 1): 2, (-1, 0): 3, (0, -1): 4, (1, -1): 5}


def salla(c, tau):
    """Dev kurabiye vurulunca çöker ve vurulan yana eğilir: (eğim x, eğim y, z)."""
    v = np.zeros(3)
    for tv, p in VURUS.get(SEKTOR.get(c, -1), ()):
        x = tau - tv
        if 0 < x < 0.8:
            s = math.exp(-x / 0.10) * math.sin(x * 24)
            q = np.array([p[0] * math.cos(FI) - p[1] * math.sin(FI), p[0] * math.sin(FI) + p[1] * math.cos(FI)])
            v += np.array([*(q * 0.5 * s), -0.030 * s])
    return v


# ------------------------------------------------------------- kamera
_T = np.linspace(0, SURE, 8001)
_V0 = 0.014
_B = np.where(_T > T_DALIS, np.sin(math.pi * np.clip((_T - T_DALIS) / (SURE - T_DALIS), 0, 1)) ** 2, 0)
_B *= (1 - _V0 * SURE) / np.trapezoid(_B, _T)
_U = np.concatenate([[0], np.cumsum((_B[1:] + _B[:-1]) / 2 * np.diff(_T))]) + _V0 * _T


def yakin(t):
    n = math.floor(t / SURE + 1e-9)
    return n + float(np.interp(t - n * SURE, _T, _U))


def kamera(t):
    return dz(YAW + FI * t / SURE) @ Quaternion((1, 0, 0), TILT), KAM_D * BUY ** -yakin(t)


def dz(a):
    return Quaternion((0, 0, 1), a)


# ------------------------------------------------------------- şekiller (kutupsal dış çizgi)
NA = 180
ACI = np.linspace(0, 2 * math.pi, NA, endpoint=False)


def _kalp():
    s = np.linspace(0, 2 * math.pi, 4000, endpoint=False)
    x, y = 16 * np.sin(s) ** 3, 13 * np.cos(s) - 5 * np.cos(2 * s) - 2 * np.cos(3 * s) - np.cos(4 * s)
    y = y + 1.5
    a = np.arctan2(y, x) % (2 * math.pi)
    i = np.argsort(a)
    r = np.interp(ACI, a[i], np.hypot(x, y)[i], period=2 * math.pi)
    for _ in range(30):                               # uç ve oyuk yumuşar
        r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    return r * 0.415 / r.max()


CIZGI = {"kalp": _kalp(), "yildiz": 0.318 + 0.092 * np.cos(5 * (ACI - math.pi / 2)),
         "cicek": 0.352 + 0.052 * np.cos(6 * ACI)}


def malzeme(ad, rgb, rough, coat=0.0, pisik=None):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.12
    if pisik:                                         # fırınlanmış ton dalgası (nesne ekseninde: ölçekle birlikte küçülür)
        k, g, r = (n.new(f"ShaderNode{x}") for x in ("TexCoord", "TexNoise", "ValToRGB"))
        g.inputs["Scale"].default_value = 9.0
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.38, 0.62
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*pisik, 1), (*rgb, 1)
        l.new(k.outputs["Object"], g.inputs["Vector"])
        l.new(g.outputs["Fac"], r.inputs[0])
        l.new(r.outputs[0], b.inputs["Base Color"])
    return m


def seritler(v, f, mi, halkalar, mat):
    """Aynı açılı halkaları şeritle birleştirir."""
    b = len(v)
    for r, z in halkalar:
        v += list(zip(r * np.cos(ACI), r * np.sin(ACI), np.broadcast_to(z, NA)))
    for h in range(len(halkalar) - 1):
        a = b + h * NA
        f += [(a + k, a + (k + 1) % NA, a + NA + (k + 1) % NA, a + NA + k) for k in range(NA)]
        mi += [mat] * NA


def kurabiye_mesh(ad, hamur, krema, sus):
    r, v, f, mi = CIZGI[ad], [], [], []
    ic = lambda d: np.maximum(r - d, 0.02)            # noqa: E731
    seritler(v, f, mi, [(ic(0.05), -0.10), (ic(0.012), -0.088), (r, -0.06), (r, 0.0), (ic(0.008), 0.022), (ic(0.026), 0.036),
                        (ic(0.05), 0.040), (ic(0.09), 0.040)], 0)
    seritler(v, f, mi, [(ic(0.052), 0.034), (ic(0.050), 0.052), (ic(0.056), 0.068), (ic(0.072), 0.080), (ic(0.10), 0.086),
                        (ic(0.10) * 0.6, 0.089), (ic(0.10) * 0.25, UST), (ic(0.10) * 0.0, UST)], 1)
    nokta = {"kalp": [(0.60 * CIZGI["kalp"][k], ACI[k], 0.020) for k in range(6, NA, 15)],
             "yildiz": [(0.70 * CIZGI["yildiz"][k], ACI[k], 0.021) for k in range(9, NA, 36)] + [(0.0, 0, 0.030)],
             "cicek": [(0.0, 0, 0.095)] + [(0.24, math.pi / 3 * k, 0.018) for k in range(6)]}[ad]
    for d, a, s in nokta:
        b, n, m = len(v), 48, 9
        for i in range(m):
            g = math.pi / 2 * i / (m - 1)
            v += [(d * math.cos(a) + s * math.cos(g) * math.cos(2 * math.pi * k / n), d * math.sin(a) + s * math.cos(g) * math.sin(2 * math.pi * k / n),
                   0.084 + min(s, 0.034) * math.sin(g)) for k in range(n)]
        f += [(b + i * n + k, b + i * n + (k + 1) % n, b + (i + 1) * n + (k + 1) % n, b + (i + 1) * n + k) for i in range(m - 1) for k in range(n)]
        mi += [2] * (n * (m - 1))
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    for x in (hamur, krema, sus):
        me.materials.append(x)
    me.polygons.foreach_set("material_index", mi)
    me.shade_smooth()
    return me


def kalip_mesh(mat, koyu):
    """Altıgen hücreler; her hücrede kendi şeklinde yuva. Ortası yuvarlak açık (alt seviye orada). Dışı yuvarlak, dudaklı."""
    v, f, mi = [], [], []
    k = np.round((ACI - 0) / FI)
    alti = 0.5 / np.cos(ACI - k * FI)                 # Voronoi altıgeni (komşular 0°, 60°, ...)
    for q in range(-3, 4):
        for r in range(-3, 4):
            if halka(q, r) > 3:
                continue
            b = len(v)
            if (q, r) == (0, 0):
                seritler(v, f, mi, [(alti, 0.0), (np.full(NA, KENAR * S), 0.0)], 0)
                continue
            c = CIZGI[sekil(q, r)]
            seritler(v, f, mi, [(alti, 0.0), (c + 0.040, 0.0), (c + 0.026, -0.004), (c + 0.018, -0.014)], 0)
            seritler(v, f, mi, [(c + 0.018, -0.014), (c + 0.014, -0.11), (c * 0.9, -0.118), (c * 0.0, -0.118)], 1)
            x, y = xy(q, r)
            for i in range(b, len(v)):
                v[i] = (v[i][0] + x, v[i][1] + y, v[i][2])
    # dış kenar: yamanın girintili sınırından daireye
    kose = []
    for q in range(-3, 4):
        for r in range(-3, 4):
            if halka(q, r) == 3:
                x, y = xy(q, r)
                kose += [(x + math.cos(a) / math.sqrt(3), y + math.sin(a) / math.sqrt(3)) for a in (math.pi / 6 + FI * i for i in range(6))]
    dis = {(round(x, 4), round(y, 4)) for x, y in kose if min(math.hypot(x - xy(q, r)[0], y - xy(q, r)[1]) for q in range(-2, 3) for r in range(-2, 3) if halka(q, r) == 2) > 0.6}
    dis = np.array(sorted(dis, key=lambda p: math.atan2(p[1], p[0])))
    a0 = np.arctan2(dis[:, 1], dis[:, 0])
    a0 = np.concatenate([a0, [a0[0] + 2 * math.pi]])
    dis = np.vstack([dis, dis[:1]])
    ic, aci = [], []
    for i in range(len(a0) - 1):
        for s in np.linspace(0, 1, 8, endpoint=False):
            p = dis[i] * (1 - s) + dis[i + 1] * s
            ic.append(p)
            aci.append(math.atan2(p[1], p[0]))
    ic, aci = np.array(ic), np.array(aci)
    n, b = len(ic), len(v)
    prof = [None, (KENAR - 0.012, 0.0), (KENAR - 0.010, 0.05), (KENAR, 0.085), (KENAR + 0.03, 0.10), (KENAR + 0.07, 0.085), (KENAR + 0.085, 0.04), (KENAR + 0.085, -0.2)]
    for p in prof:
        v += [(x, y, 0.0) for x, y in ic] if p is None else [(p[0] * math.cos(a), p[0] * math.sin(a), p[1]) for a in aci]
    for h in range(len(prof) - 1):
        f += [(b + h * n + i, b + h * n + (i + 1) % n, b + (h + 1) * n + (i + 1) % n, b + (h + 1) * n + i) for i in range(n)]
        mi += [0] * n
    me = bpy.data.meshes.new("kalip")
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    me.materials.append(koyu)
    me.polygons.foreach_set("material_index", mi)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(9))
    return me


SEVIYE = (-1, 0, 1, 2, 3)                 # -1 ve 3: yalnız kalıp


def sahne_kur(carpan, ornek):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.35
    sc.render.resolution_x, sc.render.resolution_y = int(1080 * carpan), int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Very High Contrast"
    sc.view_settings.exposure = -0.55
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.95, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sc.world = w
    g = bpy.data.lights.new("Gunes", "SUN")
    g.energy, g.angle, g.color = 4.4, math.radians(6), (1.0, 0.95, 0.87)
    gunes = bpy.data.objects.new("Gunes", g)
    gunes.rotation_mode = "QUATERNION"
    sc.collection.objects.link(gunes)
    hamur = malzeme("hamur", (0.72, 0.31, 0.085), 0.6, pisik=(0.52, 0.18, 0.04))
    beyaz, nane = malzeme("beyaz", (0.93, 0.90, 0.85), 0.3, 0.4), malzeme("nane", (0.03, 0.52, 0.30), 0.3, 0.4)
    pembe = malzeme("pembe", (0.86, 0.012, 0.085), 0.3, 0.4)
    ag = {"kalp": kurabiye_mesh("kalp", hamur, pembe, beyaz), "yildiz": kurabiye_mesh("yildiz", hamur, nane, beyaz),
          "cicek": kurabiye_mesh("cicek", hamur, beyaz, pembe)}
    kalip = kalip_mesh(malzeme("kalip", (0.03, 0.20, 0.66), 0.5), malzeme("yuva", (0.008, 0.045, 0.22), 0.7))
    nesne = {}
    for k in SEVIYE:
        o = bpy.data.objects.new(f"kalip{k}", kalip)
        o.rotation_mode = "QUATERNION"
        sc.collection.objects.link(o)
        nesne[k, None] = o
        for c in YUVA if k in (0, 1, 2) else ():
            o = bpy.data.objects.new(f"k{k}_{c}", ag[sekil(*c)])
            o.rotation_mode = "QUATERNION"
            sc.collection.objects.link(o)
            nesne[k, c] = o
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = LENS, "VERTICAL", 36
    kam.clip_start, kam.clip_end = 0.005, 500
    ko = bpy.data.objects.new("Kamera", kam)
    ko.rotation_mode = "QUATERNION"
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ko, gunes


def yer(k, c, t):
    """Seviye k'nın c hücresindeki kurabiye: (konum, dönme, ölçek)."""
    e = salla(c, t - k * SURE)
    b = math.hypot(e[0], e[1])
    sal = Quaternion((-e[1], e[0], 0), b) if b > 1e-7 else Quaternion((1, 0, 0, 0))
    tau = t - (k - 1) * SURE
    u = UC[c]
    if k <= 0 or tau > SURE:
        return dz(k * FI) @ (Vector((*xy(*c), e[2])) * S ** k), dz(k * FI) @ sal, S ** k
    if tau < u["t0"]:
        return Vector((0, 0, -5)), dz(0), 1e-6
    p, q = konum(u, tau)
    return dz(k * FI) @ ((Vector(p) + Vector((0, 0, e[2] * S))) * S ** (k - 1)), dz(k * FI) @ q @ sal, S ** k


def yerlestir(nesne, ko, gunes, t, kare):
    def yaz(o, p, q, s):
        o.location, o.rotation_quaternion, o.scale = p, q, (s,) * 3
        for y in ("location", "rotation_quaternion", "scale"):
            o.keyframe_insert(y, frame=kare)
    for (k, c), o in nesne.items():
        yaz(o, *(((0, 0, 0), dz(k * FI), S ** k) if c is None else yer(k, c, t)))
    q, d = kamera(t)
    yaz(ko, q @ Vector((0, 0, d)), q, 1)
    yaz(gunes, (0, 0, 0), dz(FI * t / SURE) @ dz(math.radians(-115)) @ Quaternion((1, 0, 0), math.radians(40)), 1)


def denetle():
    assert min(u["t0"] for u in UCUS) + SURE > T_SON + 0.1, "yeni tur, eskisi oturmadan başlıyor"
    assert abs(yakin(SURE) - 1) < 1e-6
    assert abs(abs((dz(FI) @ kamera(0)[0]).dot(kamera(SURE)[0])) - 1) < 1e-6 and abs(kamera(0)[1] * S - kamera(SURE)[1]) < 1e-6
    for c in YUVA:                                    # seviye k (t=0) = seviye k+1 (t=SURE): 60° dönük, S kat; şekil aynı hücrede aynı
        for k in (0, 1):
            (p, q, s), (P, Q, B) = yer(k, c, 0.0), yer(k + 1, c, SURE)
            if s < 1e-5:
                assert B < 1e-5
                continue
            assert abs(B * BUY - s) < 1e-6 and (dz(FI) @ p * S - P).length < 1e-5, (k, c)
            assert abs(abs((dz(FI) @ q).dot(Q)) - 1) < 1e-5, (k, c)


def olaylar():
    k = lambda t: round((t % SURE) * FPS, 2) % KARE  # noqa: E731
    gam = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    ses = {"kalp": 0, "yildiz": 60, "cicek": 120}
    out = []
    for n, u in enumerate(UCUS):
        z = ses[sekil(*u["yuva"])]
        out.append({"kare": k(u["t1"]), "tur": "ahsap", "nota": 520 + z, "guc": 0.36})
        out.append({"kare": k(u["t2"]), "tur": "ahsap", "nota": 640 + z, "guc": 0.44})
        out.append({"kare": k(u["t3"]), "tur": "tus_tik", "nota": 300 + 6 * n, "guc": 1.0})
        out.append({"kare": k(u["t3"]), "tur": "tik", "nota": gam[n % 6] * (2 if n >= 30 else 1), "guc": 0.8})
    out.append({"kare": k(T_DALIS + 0.55), "tur": "firlat"})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/kurabiye")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    denetle()
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    sc, nesne, ko, gunes = sahne_kur(0.35 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    for k in [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1):
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        for o in [*nesne.values(), ko, gunes]:
            o.animation_data_clear()
        for x in (-1, 0, 1):                          # hareket bulanıklığı için komşu kareler
            yerlestir(nesne, ko, gunes, (k - 1 + x) / FPS, k + x)
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
