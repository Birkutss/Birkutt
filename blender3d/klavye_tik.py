"""
3D Shorts #40: "Minik Tuşlar" (F8: sek-sek-TIK, sonsuz dalış) - dev bir klavyede bir tuş eksik. 80 minik tuş dev
tuşlara iki kez çarpar, takla atar ve boşluğa tık diye oturur; ortada bir tuşluk boşluk kalır. Kamera o boşluğa dalar:
orası dev klavyenin kendisidir (ilk kare = son kare, kusursuz döngü).

Döngü: sahne merkeze göre kendine benzer. Seviye k'nın bütün ölçüleri 9^-k katı, zamanı tau = t - (k-1)*SURE.
Kamera t = SURE'de merkeze 9 kat yaklaşmıştır; güneş ve gök ışığı ölçekten bağımsız olduğu için görüntü aynıdır.
Uçuş: yerçekimi altında parabol, tam turlu takla. Dev tuş her çarpmada gerçek tuş gibi basılıp kalkar.

    PIXELDROP_CPU=1 python3 blender3d/klavye_tik.py --cikti cikti/klavye --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/klavye --video videolar/3d-40-klavye-tik.mp4 --imza-yok
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

FPS, SURE = 30, 9.0
KARE = int(FPS * SURE)
S = 1 / 9                         # bir alt seviyenin ölçeği
A_UST, A_ALT, YUK, CUKUR = 0.405, 0.488, 0.42, 0.055   # tuş: üst ve alt yarı genişlik, yükseklik, üst çukurluk
US = 5.5                          # yuvarlatılmış kare (süper elips) üssü
G = 13.0
T_ILK, T_SON = 0.12, 7.15         # ilk ve son oturuş
T_DALIS = 6.75
TILT, YAW = math.radians(36), math.radians(24)
KAM_D, LENS = 4.3, 52
RENK = {"beyaz": (0.90, 0.88, 0.84), "mercan": (0.93, 0.055, 0.06), "turkuaz": (0.0, 0.36, 0.46), "sari": (1.0, 0.47, 0.0)}
HARF = "QWERTYUIOPASDFGHJKLZXCVBNM1234567890"


def cukur(x, y):
    f = min(1.0, (abs(x / A_UST) ** US + abs(y / A_UST) ** US) ** (1 / US))
    return -CUKUR * (1 - f * f)


YUVA = [(i, j) for j in range(4, -5, -1) for i in range(-4, 5) if (i, j) != (0, 0)]


def renk(i, j):
    if (i + j) % 2:
        return "beyaz"
    return ["mercan", "turkuaz", "sari"][(max(abs(i), abs(j)) - 1) % 3]


# ------------------------------------------------------------- uçuş (birim: dev tuş aralığı)
def ucuslar():
    """Her yuva için sıçrama noktaları ve anları; havadaki tuşlar birbirine değmeyecek biçimde seçilir."""
    rng = np.random.default_rng(40)
    sira = sorted(YUVA, key=lambda p: (-max(abs(p[0]), abs(p[1])), math.atan2(p[0], -p[1])))
    # aynı halkada sıra dört köşeye dağıtılır: her yandan yağar
    yeni = []
    for h in (4, 3, 2, 1):
        halka = [p for p in sira if max(abs(p[0]), abs(p[1])) == h]
        yeni += [halka[(k * (len(halka) // 4) + a) % len(halka)] for a in range(len(halka) // 4) for k in range(4)]
    assert len(set(yeni)) == 80
    n = len(yeni)
    x = np.linspace(0, 1, n)
    oturus = T_ILK + (T_SON - T_ILK) * (x - 0.10 * np.sin(math.pi * x) * x)   # sona doğru biraz seyrelir
    out = []
    izler = []
    for m, (i, j) in enumerate(yeni):
        hedef = np.array([i * S, j * S])
        for deneme in range(3000):
            aci = math.atan2(j, i) + rng.normal(0, 0.35)
            dk = np.array([round(math.cos(aci) * 1.2), round(math.sin(aci) * 1.2)], float)
            dk = np.clip(dk, -1, 1)
            if not dk.any():
                continue
            yon = dk / np.linalg.norm(dk)
            b2 = dk - yon * rng.uniform(0.02, 0.2) + rng.uniform(-0.2, 0.2, 2)
            b1 = b2 + yon * rng.uniform(0.12, 0.3) + rng.uniform(-0.12, 0.12, 2)
            if max(abs(b1 - dk).max(), abs(b2 - dk).max()) > A_UST - 0.09:
                continue
            h1, h2 = rng.uniform(0.34, 0.5), rng.uniform(0.42, 0.55)
            u = dict(yuva=(i, j), hedef=hedef, b1=b1, b2=b2, yon=yon, tus=(int(dk[0]), int(dk[1])),
                     z1=cukur(*(b1 - dk)) + YUK * S, z2=cukur(*(b2 - dk)) + YUK * S, h1=h1, h2=h2,
                     donus1=rng.choice([-1, 1]), eksen1=rng.uniform(0, math.pi), eksen2=rng.uniform(0, math.pi),
                     donus2=rng.choice([-1, 1]), tw=rng.uniform(0.5, 1.0) * rng.choice([-1, 1]))
            u["sure2"] = math.sqrt(2 * (h2 - u["z2"]) / G) + math.sqrt(2 * h2 / G)
            u["sure1"] = math.sqrt(2 * (h1 - u["z1"]) / G) + math.sqrt(2 * (h1 - u["z2"]) / G)
            u["t3"] = oturus[m]
            u["t2"] = u["t3"] - u["sure2"]
            u["t1"] = u["t2"] - u["sure1"]
            u["t0"] = u["t1"] - 0.5
            iz = {}
            for f in range(math.floor(u["t0"] * 60), math.ceil(u["t3"] * 60)):
                iz[f] = konum(u, f / 60)[0]
            iyi = True
            for es in izler[-26:]:
                for f in iz.keys() & es.keys():
                    if np.sum((iz[f] - es[f]) ** 2) < 0.15 ** 2:
                        iyi = False
                        break
                if not iyi:
                    break
            if iyi:
                break
        else:
            raise AssertionError(f"yuva {i, j} için çarpışmasız yol yok")
        out.append(u)
        izler.append(iz)
    return out


def konum(u, t):
    """(konum, dönme ekseni açısı, takla, burgu) - seviye birimiyle; z=0 oturmuş tuşun üst kenarı."""
    if t >= u["t3"]:
        x = t - u["t3"]
        z = -0.30 * YUK * S * math.sin(min(1, x / 0.13) * math.pi) * math.exp(-x / 0.12)   # tık: basılıp kalkar
        return np.array([*u["hedef"], z]), 0.0, 0.0, 0.0
    if t >= u["t2"]:
        x, s = t - u["t2"], u["sure2"]
        v = math.sqrt(2 * G * (u["h2"] - u["z2"]))
        p = u["b2"] + (u["hedef"] - u["b2"]) * x / s
        q = x / s / 0.88
        q = 1.0 if q >= 1 else q * q * (3 - 2 * q)
        return np.array([*p, u["z2"] + v * x - G * x * x / 2]), u["eksen2"], u["donus2"] * 2 * math.pi * q, 0.0
    if t >= u["t1"]:
        x, s = t - u["t1"], u["sure1"]
        v = math.sqrt(2 * G * (u["h1"] - u["z1"]))
        p = u["b1"] + (u["b2"] - u["b1"]) * x / s
        q = x / s
        q = q * q * (3 - 2 * q)
        return np.array([*p, u["z1"] + v * x - G * x * x / 2]), u["eksen1"], u["donus1"] * 2 * math.pi * q, u["tw"] * (1 - q)
    x = u["t1"] - t                       # yandan, yukarıdan geliş
    p = u["b1"] + u["yon"] * 1.5 * x
    return np.array([*p, u["z1"] + 2.6 * x + G * x * x / 2]), u["eksen1"], u["donus1"] * 3.0 * x, u["tw"]


UCUS = ucuslar()
VURUS = {}
for _u in UCUS:
    for _t, _g in ((_u["t1"], 1.0), (_u["t2"], 0.8)):
        VURUS.setdefault(_u["tus"], []).append((_t, _g))


def basma(tus, tau):
    """Dev tuşun çarpmalarla inişi (seviye birimi)."""
    z = 0.0
    for tv, g in VURUS.get(tus, ()):
        x = tau - tv
        if 0 < x < 0.6:
            z -= 0.045 * g * (x / 0.05) * math.exp(1 - x / 0.05)
    return max(z, -0.11)


# ------------------------------------------------------------- kamera
_T = np.linspace(0, SURE, 9001)
_V0 = 0.013
_B = np.where(_T > T_DALIS, np.sin(math.pi * np.clip((_T - T_DALIS) / (SURE - T_DALIS), 0, 1)) ** 2, 0)
_B *= (1 - _V0 * SURE) / np.trapezoid(_B, _T)
_U = np.concatenate([[0], np.cumsum((_B[1:] + _B[:-1]) / 2 * np.diff(_T))]) + _V0 * _T


def yakin(t):
    n = math.floor(t / SURE + 1e-9)
    return n + float(np.interp(t - n * SURE, _T, _U))


# ------------------------------------------------------------- sahne
def plastik(ad, rgb, rough=0.32):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.15
    return m


def tus_verisi(n=96):
    """Tuş gövdesi: çukur üst, yuvarlak kenar, genişleyen yan."""
    halkalar = [(A_UST * f, -CUKUR * (1 - f * f), US) for f in (0.15, 0.3, 0.45, 0.6, 0.72, 0.82, 0.9, 0.96, 1.0)]
    for a in np.radians([18, 36, 54, 72, 90]):
        halkalar.append((A_UST + 0.028 * math.sin(a), -0.028 * (1 - math.cos(a)), US))
    w0 = halkalar[-1][0]
    for f in (0.12, 0.4, 0.8, 1.0):
        halkalar.append((w0 + (A_ALT - w0) * f, -0.028 - (YUK - 0.028) * f, US + 5 * f))
    v, yuz = [(0, 0, -CUKUR)], []
    for w, z, us in halkalar:
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s = math.cos(a), math.sin(a)
            r = w / (abs(c) ** us + abs(s) ** us) ** (1 / us)
            v.append((r * c, r * s, z))
    for k in range(n):
        yuz.append((0, 1 + k, 1 + (k + 1) % n))
        for h in range(len(halkalar) - 1):
            a, b = 1 + h * n + k, 1 + h * n + (k + 1) % n
            yuz.append((a, a + n, b + n, b))
    return v, yuz


def simge(harf, font):
    c = bpy.data.curves.new("h", "FONT")
    c.body, c.font, c.size = harf, font, 0.44
    c.align_x, c.align_y, c.resolution_u = "CENTER", "CENTER", 6
    o = bpy.data.objects.new("h", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    v = np.array([w.co[:2] for w in me.vertices])
    v -= (v.max(0) + v.min(0)) / 2
    f = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    return [(x, y, cukur(x, y) + 0.004) for x, y in v], f


def tuslar(mal):
    font = bpy.data.fonts.load(os.environ.get("PIXELDROP_FONT", "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"))
    gv, gy = tus_verisi()
    out = {}
    for n, (i, j) in enumerate(YUVA):
        r = renk(i, j)
        sv, sy = simge(HARF[n % len(HARF)], font)
        me = bpy.data.meshes.new(f"tus{i}_{j}")
        k = len(gv)
        me.from_pydata(gv + sv, [], gy + [tuple(a + k for a in y) for y in sy])
        me.materials.append(mal[r])
        me.materials.append(mal["yazi_koyu" if r == "beyaz" else "yazi_acik"])
        for p in me.polygons:
            p.use_smooth = p.index < len(gy)
            p.material_index = int(p.index >= len(gy))
        out[i, j] = me
    return out


def sahne_kur(carpan, ornek):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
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
    sc.view_settings.exposure = -0.35

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    nd, l = w.node_tree.nodes, w.node_tree.links
    bg = nd["Background"]
    bg.inputs[0].default_value = (0.86, 0.93, 1.0, 1)
    bg.inputs[1].default_value = 0.75
    kara = nd.new("ShaderNodeBackground")
    kara.inputs[0].default_value = (0.004, 0.004, 0.007, 1)
    yol, kar = nd.new("ShaderNodeLightPath"), nd.new("ShaderNodeMixShader")
    l.new(yol.outputs["Is Camera Ray"], kar.inputs[0])
    l.new(bg.outputs[0], kar.inputs[1])
    l.new(kara.outputs[0], kar.inputs[2])
    l.new(kar.outputs[0], nd["World Output"].inputs[0])
    sc.world = w
    g = bpy.data.lights.new("Gunes", "SUN")
    g.energy, g.angle, g.color = 3.6, math.radians(7), (1.0, 0.95, 0.88)
    go = bpy.data.objects.new("Gunes", g)
    go.rotation_euler = (math.radians(38), math.radians(-18), math.radians(-50))
    sc.collection.objects.link(go)

    mal = {k: plastik(k, c) for k, c in RENK.items()}
    mal["yazi_koyu"] = plastik("yazi_koyu", (0.05, 0.06, 0.12), 0.5)
    mal["yazi_acik"] = plastik("yazi_acik", (0.95, 0.94, 0.9), 0.5)
    ag = tuslar(mal)
    nesne = {}
    for k in (-1, 0, 1, 2):
        for ij, me in ag.items():
            if k == -1 and max(map(abs, ij)) > 2:
                continue
            o = bpy.data.objects.new(f"s{k}_{ij[0]}_{ij[1]}", me)
            o.rotation_mode = "QUATERNION"
            sc.collection.objects.link(o)
            nesne[k, ij] = o
    kam = bpy.data.cameras.new("Kamera")
    kam.lens, kam.sensor_fit, kam.sensor_height = LENS, "VERTICAL", 36
    kam.clip_start, kam.clip_end = 0.005, 500
    ko = bpy.data.objects.new("Kamera", kam)
    ko.rotation_mode = "QUATERNION"
    sc.collection.objects.link(ko)
    sc.camera = ko
    return sc, nesne, ko


def yerlestir(nesne, ko, t, kare):
    from mathutils import Matrix, Quaternion, Vector
    ucus = {u["yuva"]: u for u in UCUS}

    def yaz(o, yer, q, olcek):
        o.location, o.rotation_quaternion, o.scale = yer, q, (olcek,) * 3
        for y in ("location", "rotation_quaternion", "scale"):
            o.keyframe_insert(y, frame=kare)
    for (k, ij), o in nesne.items():
        ol = S ** k
        z = basma(ij, t - k * SURE)                   # bir alt seviyenin tuşları buna çarpar
        if k <= 0:
            yaz(o, (ij[0] * ol, ij[1] * ol, z * ol), (1, 0, 0, 0), ol)
            continue
        u, tau = ucus[ij], t - (k - 1) * SURE
        p, e, a, b = konum(u, tau)
        q = Quaternion((math.cos(e), math.sin(e), 0), a) @ Quaternion((0, 0, 1), b)
        # takla tuşun ortası çevresinde: yerel başlangıç üst kenarda
        m = Vector((0, 0, -YUK / 2 * S))
        p = Vector(p) + m - q @ m
        ust = S ** (k - 1)
        yaz(o, (p[0] * ust, p[1] * ust, p[2] * ust + z * ol), q, ol if tau > u["t0"] else 1e-6)
    d = KAM_D * 9 ** -yakin(t)
    yw = YAW + math.radians(4) * math.sin(2 * math.pi * t / SURE)
    rot = Matrix.Rotation(yw, 4, "Z") @ Matrix.Rotation(TILT, 4, "X")
    yaz(ko, rot @ Vector((0, 0, d)), rot.to_quaternion(), 1)


def olaylar():
    k = lambda t: round((t % SURE) * FPS, 2) % KARE  # noqa: E731
    out = []
    for n, u in enumerate(UCUS):
        r = max(map(abs, u["yuva"]))
        out.append({"kare": k(u["t1"]), "tur": "tus", "nota": 210 + 14 * (n % 5), "guc": 0.40})
        out.append({"kare": k(u["t2"]), "tur": "tus", "nota": 270 + 16 * (n % 5), "guc": 0.32})
        out.append({"kare": k(u["t3"]), "tur": "tus_tik", "nota": {4: 520, 3: 585, 2: 695, 1: 780}[r] * (1 + 0.02 * (n % 3)), "guc": 1.0})
    out.append({"kare": k(T_DALIS + 0.55), "tur": "firlat"})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/klavye")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    assert min(u["t0"] for u in UCUS) + SURE > T_SON + 0.1, "yeni tur, eskisi oturmadan başlıyor"
    assert abs(yakin(SURE) - 1) < 1e-6
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
    sc, nesne, ko = sahne_kur(0.35 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    kareler = [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1)
    for k in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        for o in [*nesne.values(), ko]:
            o.animation_data_clear()
        for x in (-1, 0, 1):                         # hareket bulanıklığı için komşu kareler
            yerlestir(nesne, ko, (k - 1 + x) / FPS, k + x)
        sc.frame_set(k)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
