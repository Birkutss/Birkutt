"""
3D Shorts #43: "Yumurta Kolisi" (F8: sek-sek-TIK, sonsuz dalış) - 48 minik yumurta dev yumurtaların arasında langırt
topu gibi seker (birinden karşısındakine), sarmal sırayla minik koliye oturur ve sallanarak durur. Ortadaki tek boş göze
kamera dönerek dalar: o gözün içinde bir minik koli daha vardır.

Döngü: seviye k = seviye 0'ın 7^-k katı ve k*90° dönmüşü; zamanı t - (k-1)*SURE. Kamera ve güneş t = SURE'de 7 kat
yaklaşmış ve 90° dönmüştür: ilk kare = son kare.

    PIXELDROP_CPU=1 python3 blender3d/yumurta_koli.py --cikti cikti/yumurta --carpan 0.75 --ornek 20
    python3 blender3d/montaj.py cikti/yumurta --video videolar/3d-43-yumurta-koli.mp4 --imza-yok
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
NN = 7                                  # koli 7x7, ortası boş
S = 1 / NN
R, L, C0 = 0.425, 0.56, 0.07            # yumurta: yarı en, yarı boy, merkezin koli düzleminden yüksekliği
RO = 0.46 * S                           # minik yumurtanın sekerkenki ortalama yarıçapı
G = 11.0
T_ILK, T_SON, T_DALIS = 0.10, 6.25, 5.75
FI = math.pi / 2                        # seviye başına dönüş
TILT, YAW, KAM_D, LENS = math.radians(35), math.radians(38), 4.5, 52


def sarmal():
    """Dıştan içe tek çizgi: karşılıklı iki koldan sırayla (hareket iki yandan gelir)."""
    out = []
    for h in (3, 2, 1):
        hal = ([(i, -h) for i in range(-h, h)] + [(h, j) for j in range(-h, h)]
               + [(i, h) for i in range(h, -h, -1)] + [(-h, j) for j in range(h, -h, -1)])
        m = len(hal) // 2
        out += [p for a in range(m) for p in (hal[a], hal[a + m])]
    return out


YUVA = sarmal()


def renk(i, j):
    return ("krem", "kahve", "mavi")[(i + 2 * j) % 3]


# ------------------------------------------------------------- uçuş (birim: dev koli aralığı, seviye k-1 çerçevesi)
def yuzey(a, psi):
    """Dev yumurtanın yüzey noktası ve normali (a: tepeden açı)."""
    r, z = R * math.sin(a) * (1 - 0.13 * math.cos(a)), L * math.cos(a)
    dr = R * (math.cos(a) * (1 - 0.13 * math.cos(a)) + 0.13 * math.sin(a) ** 2)
    n = np.array([L * math.sin(a), dr])
    n /= np.linalg.norm(n)
    yon = np.array([math.cos(psi), math.sin(psi)])
    return np.array([*(r * yon), C0 + z]), np.array([*(n[0] * yon), n[1]])


def yay(p, q, h):
    """p'den q'ya, yüksek olandan h yukarı çıkan atış: (süre, dikey ilk hız)."""
    tepe = max(p[2], q[2]) + h
    return math.sqrt(2 * (tepe - p[2]) / G) + math.sqrt(2 * (tepe - q[2]) / G), math.sqrt(2 * G * (tepe - p[2]))


KOMSU = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0)]


def ucuslar():
    rng = np.random.default_rng(43)
    x = np.linspace(0, 1, len(YUVA))
    oturus = T_ILK + (T_SON - T_ILK) * (x - 0.06 * np.sin(math.pi * x) * x)
    out, izler = [], []
    for m, (i, j) in enumerate(YUVA):
        hedef = np.array([i * S, j * S, C0 * S])
        for deneme in range(20000):
            A, B = (KOMSU[k] for k in rng.choice(8, 2, replace=False))
            if np.dot(A, B) > 0:                                    # karşıya ya da yana seker
                continue
            A3, B3 = np.array([*A, 0.0]), np.array([*B, 0.0])
            pa, na = yuzey(rng.uniform(0.15, 0.5), math.atan2(B[1] - A[1], B[0] - A[0]) + rng.normal(0, 0.35))
            pb, nb = yuzey(rng.uniform(0.3, 0.75), math.atan2(hedef[1] - B[1], hedef[0] - B[0]) + rng.normal(0, 0.3))
            c1, c2 = A3 + pa + na * RO, B3 + pb + nb * RO
            s1, v1 = yay(c1, c2, rng.uniform(0.22, 0.42))
            s2, v2 = yay(c2, hedef, rng.uniform(0.16, 0.34))
            if not 0.35 < s1 < 0.75 or not 0.35 < s2 < 0.75:
                continue
            u = dict(yuva=(i, j), hedef=hedef, c1=c1, c2=c2, s1=s1, s2=s2, v1=v1, v2=v2, A=A, B=B, n1=na, n2=nb,
                     e1=rng.uniform(0, 2 * math.pi), e2=rng.uniform(0, 2 * math.pi), w1=rng.uniform(5, 9), faz=rng.uniform(0, 6.28),
                     dis=np.array([*(na[:2] * -0.5 + rng.uniform(-0.3, 0.3, 2)), 0]))
            u["t3"] = float(oturus[m])
            u["t2"] = u["t3"] - s2
            u["t1"] = u["t2"] - s1
            u["t0"] = u["t1"] - 0.5
            iz = {f: konum(u, f / 60)[0] for f in range(math.ceil(u["t0"] * 60), math.floor(u["t3"] * 60) + 1)}
            if temiz(u, iz, izler, out):
                break
        else:
            raise AssertionError(f"yuva {i, j} için çarpışmasız yol yok")
        out.append(u)
        izler.append(iz)
    return out


def temiz(u, iz, izler, onceki):
    for es in izler[-22:]:                                          # havadakiler birbirine değmez
        if any(np.sum((iz[f] - es[f]) ** 2) < (2.1 * RO) ** 2 for f in iz.keys() & es.keys()):
            return False
    for f, p in iz.items():
        t = f / 60
        if min(abs(t - u["t1"]), abs(t - u["t2"])) > 0.04:          # dev yumurtaların içinden geçmez
            for k in KOMSU:
                if ((p[0] - k[0]) ** 2 + (p[1] - k[1]) ** 2) / (R + RO) ** 2 + ((p[2] - C0) / (L + RO)) ** 2 < 0.97:
                    return False
        if t > u["t2"]:                                             # oturmuş komşulara gömülmez
            for es in onceki:
                if es["t3"] < t and np.linalg.norm((p - es["hedef"]) * (1, 1, R / L)) < 0.80 * S:
                    return False
    return True


def konum(u, t):
    """(merkez, dönme) - dönme seviye k-1 çerçevesinde, oturunca birim."""
    I = Quaternion((1, 0, 0, 0))
    if t >= u["t3"]:                                                # oturunca sallanıp durur
        x = t - u["t3"]
        a = 0.30 * math.exp(-x / 0.16) * math.sin(x * 26)
        y = u["hedef"] - u["c2"]
        q = Quaternion((-y[1], y[0], 0), a) if x < 1.2 else I
        z = -0.10 * S * math.exp(-x / 0.05) * math.sin(min(1, x / 0.1) * math.pi)
        return u["hedef"] + np.array([0, 0, z]), q
    e2 = (math.cos(u["e2"]), math.sin(u["e2"]), 0)
    e1 = (math.cos(u["e1"]), math.sin(u["e1"]), 0)
    if t >= u["t2"]:
        x = t - u["t2"]
        p = u["c2"] + (u["hedef"] - u["c2"]) * x / u["s2"]
        p[2] = u["c2"][2] + u["v2"] * x - G * x * x / 2
        r = min(1, x / u["s2"] / 0.92)
        return p, Quaternion(e2, 2 * math.pi * (1 - (1 - r) ** 1.5))
    if t >= u["t1"]:
        x = t - u["t1"]
        p = u["c1"] + (u["c2"] - u["c1"]) * x / u["s1"]
        p[2] = u["c1"][2] + u["v1"] * x - G * x * x / 2
        return p, Quaternion(e1, u["w1"] * (x - u["s1"]))
    x = u["t1"] - t
    return u["c1"] + u["dis"] * x + np.array([0, 0, 2.2 * x + G * x * x / 2]), \
        Quaternion(e1, u["w1"] * -u["s1"]) @ Quaternion((0.3, 1, 0), 6 * x)


UCUS = ucuslar()
VURUS = {}
for _u in UCUS:
    VURUS.setdefault(_u["A"], []).append((_u["t1"], _u["n1"]))
    VURUS.setdefault(_u["B"], []).append((_u["t2"], _u["n2"]))


def salla(kim, tau):
    """Dev yumurta her vuruşta geriye yaylanır: (x, y) eğim vektörü."""
    v = np.zeros(2)
    for tv, n in VURUS.get(kim, ()):
        x = tau - tv
        if 0 < x < 0.9:
            v -= n[:2] * 0.20 * math.exp(-x / 0.17) * math.sin(x * 20)
    return v


# ------------------------------------------------------------- kamera
_T = np.linspace(0, SURE, 8001)
_V0 = 0.016
_B = np.where(_T > T_DALIS, np.sin(math.pi * np.clip((_T - T_DALIS) / (SURE - T_DALIS), 0, 1)) ** 2, 0)
_B *= (1 - _V0 * SURE) / np.trapezoid(_B, _T)
_U = np.concatenate([[0], np.cumsum((_B[1:] + _B[:-1]) / 2 * np.diff(_T))]) + _V0 * _T


def yakin(t):
    n = math.floor(t / SURE + 1e-9)
    return n + float(np.interp(t - n * SURE, _T, _U))


# ------------------------------------------------------------- sahne
def malzeme(ad, rgb, rough, benek=None):
    """Düz renk; benek: yumurta üstünde yuvarlak benekler (kabartma yok: ölçekle değişir, döngüyü bozar)."""
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if benek:
        k, g, r, c = (n.new(f"ShaderNode{x}") for x in ("TexCoord", "TexVoronoi", "ValToRGB", "Math"))
        g.inputs["Scale"].default_value = 9.0
        ay = n.new("ShaderNodeSeparateColor")
        c.operation = "MULTIPLY_ADD"                  # hücrenin rastgele rengi benek boyunu değiştirir
        c.inputs[1].default_value = 0.22
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.21, 0.25
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*benek, 1), (*rgb, 1)
        l.new(k.outputs["Object"], g.inputs["Vector"])
        l.new(g.outputs["Color"], ay.inputs[0])
        l.new(ay.outputs[0], c.inputs[0])
        l.new(g.outputs["Distance"], c.inputs[2])
        l.new(c.outputs[0], r.inputs[0])
        l.new(r.outputs[0], b.inputs["Base Color"])
    return m


def yumurta_mesh(ad, mat, na=40, nb=56):
    v = [(0, 0, L)]
    for h in range(1, na):
        a = math.pi * h / na
        r, z = R * math.sin(a) * (1 - 0.13 * math.cos(a)), L * math.cos(a)
        v += [(r * math.cos(2 * math.pi * k / nb), r * math.sin(2 * math.pi * k / nb), z) for k in range(nb)]
    v.append((0, 0, -L))
    f = [(0, 1 + k, 1 + (k + 1) % nb) for k in range(nb)]
    for h in range(na - 2):
        a = 1 + h * nb
        f += [(a + k, a + nb + k, a + nb + (k + 1) % nb, a + (k + 1) % nb) for k in range(nb)]
    a = 1 + (na - 2) * nb
    f += [(a + k, len(v) - 1, a + (k + 1) % nb) for k in range(nb)]
    me = bpy.data.meshes.new(ad)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    return me


def koli_mesh(mat, n=26):
    """7x7 göz, ortası açık. Göz: yumuşak çanak; dört köşede yükselen dikmeler."""
    v, f = [], []
    e = np.linspace(-0.5, 0.5, n + 1)
    X, Y = np.meshgrid(e, e, indexing="ij")
    ss = np.clip((np.hypot(X, Y) - 0.13) / (0.475 - 0.13), 0, 1)
    ss = ss * ss * (3 - 2 * ss)
    ko = (4 * X * X) * (4 * Y * Y)
    Z = -0.40 * (1 - ss) + 0.17 * np.clip((ko - 0.25) / 0.6, 0, 1) ** 1.2
    for i in range(-3, 4):
        for j in range(-3, 4):
            if (i, j) == (0, 0):
                continue
            b = len(v)
            v += list(zip((X + i).ravel(), (Y + j).ravel(), Z.ravel()))
            f += [(b + a * (n + 1) + c, b + (a + 1) * (n + 1) + c, b + (a + 1) * (n + 1) + c + 1, b + a * (n + 1) + c + 1)
                  for a in range(n) for c in range(n)]
    # ortadaki boşluğun ve dış kenarın duvarı
    for yar, tt in ((0.5, 1), (3.5, 7)):
        kenar = np.linspace(-yar, yar, tt * n + 1)
        zk = np.array([Z[0, k % n] if k < tt * n else Z[0, n] for k in range(tt * n + 1)])
        for don in range(4):
            c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][don]
            b = len(v)
            for q, z in zip(kenar, zk):
                x, y = yar * c - q * s, yar * s + q * c
                v += [(x, y, z), (x, y, -0.45)]
            f += [(b + 2 * k, b + 2 * k + 1, b + 2 * k + 3, b + 2 * k + 2) for k in range(tt * n)]
    me = bpy.data.meshes.new("koli")
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    return me


SEVIYE = (-2, -1, 0, 1, 2, 3)             # 3: yalnız koli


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
    sc.view_settings.exposure = -0.35
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.86, 0.93, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sc.world = w
    g = bpy.data.lights.new("Gunes", "SUN")
    g.energy, g.angle, g.color = 4.3, math.radians(6), (1.0, 0.95, 0.87)
    gunes = bpy.data.objects.new("Gunes", g)
    gunes.rotation_mode = "QUATERNION"
    sc.collection.objects.link(gunes)

    mal = {"krem": malzeme("krem", (0.93, 0.84, 0.70), 0.36),
           "kahve": malzeme("kahve", (0.66, 0.24, 0.085), 0.36),
           "mavi": malzeme("mavi", (0.30, 0.66, 0.74), 0.36, benek=(0.13, 0.09, 0.06))}
    ag = {k: yumurta_mesh(k, m) for k, m in mal.items()}
    koli = koli_mesh(malzeme("koli", (0.0, 0.27, 0.27), 0.7))
    nesne = {}
    for k in SEVIYE:
        o = bpy.data.objects.new(f"koli{k}", koli)
        o.rotation_mode = "QUATERNION"
        sc.collection.objects.link(o)
        nesne[k, None] = o
        for ij in YUVA:
            if k == 3 or k < 0 and max(map(abs, ij)) > 1:
                continue
            o = bpy.data.objects.new(f"y{k}_{ij}", ag[renk(*ij)])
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
    return sc, nesne, ko, gunes


def dz(a):
    return Quaternion((0, 0, 1), a)


UC = {u["yuva"]: u for u in UCUS}


def yer(k, ij, t):
    """Seviye k'nın (kendi çerçevesinde) ij yumurtası: (konum, dönme, ölçek)."""
    e = salla(ij, t - k * SURE)                       # bir alt seviyenin yumurtaları buna çarpar
    b = np.hypot(*e)
    sal = Quaternion((-e[1], e[0], 0), b) if b > 1e-7 else Quaternion((1, 0, 0, 0))
    kendi = dz(1.7 * ij[0] + 2.9 * ij[1])
    tau = t - (k - 1) * SURE
    ust = (-ij[1], ij[0])                             # aynı göz, bir üst seviyenin çerçevesinde (90° dönmüş)
    u = UC[ust]
    if k <= 0 or tau > SURE:
        p, q = Vector((ij[0], ij[1], C0)) * S ** k, dz(k * FI) @ sal @ kendi
        return dz(k * FI) @ p, q, S ** k
    if tau < u["t0"]:
        return Vector((0, 0, -5)), kendi, 1e-6
    p, q = konum(u, tau)
    return dz((k - 1) * FI) @ (Vector(p) * S ** (k - 1)), dz((k - 1) * FI) @ q @ dz(FI) @ sal @ kendi, S ** k


def kamera(t):
    a = YAW + FI * yakin(t)
    return dz(a) @ Quaternion((1, 0, 0), TILT), KAM_D * NN ** -yakin(t)


def yerlestir(nesne, ko, gunes, t, kare):
    def yaz(o, p, q, s):
        o.location, o.rotation_quaternion, o.scale = p, q, (s,) * 3
        for y in ("location", "rotation_quaternion", "scale"):
            o.keyframe_insert(y, frame=kare)
    for (k, ij), o in nesne.items():
        if ij is None:
            yaz(o, (0, 0, 0), dz(k * FI), S ** k)
        else:
            yaz(o, *yer(k, ij, t))
    q, d = kamera(t)
    yaz(ko, q @ Vector((0, 0, d)), q, 1)
    yaz(gunes, (0, 0, 0), dz(FI * yakin(t)) @ Matrix.Rotation(math.radians(-102), 4, "Z").to_quaternion()
        @ Quaternion((1, 0, 0), math.radians(38)), 1)


def denetle():
    assert min(u["t0"] for u in UCUS) + SURE > T_SON + 0.1, "yeni tur, eskisi oturmadan başlıyor"
    assert abs(yakin(SURE) - 1) < 1e-6
    for ij in YUVA:                                   # döngü: seviye k (t=0) = seviye k+1 (t=SURE), 90° dönük ve 1/7
        for k in (0, 1):
            (p, q, s), (P, Q, B) = yer(k, ij, 0.0), yer(k + 1, ij, SURE)
            if s < 1e-5:
                assert B < 1e-5
                continue
            assert abs(B * NN - s) < 1e-6 and (dz(FI) @ p * S - P).length < 1e-5, (k, ij)
            assert abs(abs((dz(FI) @ q).dot(Q)) - 1) < 1e-5, (k, ij)


def olaylar():
    k = lambda t: round((t % SURE) * FPS, 2) % KARE  # noqa: E731
    gam = [523.25, 587.33, 659.25, 783.99, 880.0]
    out = []
    for n, u in enumerate(UCUS):
        out.append({"kare": k(u["t1"]), "tur": "ahsap", "nota": 760 + 45 * (n % 4), "guc": 0.34})
        out.append({"kare": k(u["t2"]), "tur": "ahsap", "nota": 940 + 55 * (n % 4), "guc": 0.40})
        out.append({"kare": k(u["t3"]), "tur": "tus_tik", "nota": 330 + 5 * n, "guc": 1.0})
        out.append({"kare": k(u["t3"]), "tur": "tik", "nota": gam[n % 5] * (2 if n >= 24 else 1), "guc": 0.8})
    out.append({"kare": k(T_DALIS + 0.55), "tur": "firlat"})
    return sorted(out, key=lambda o: o["kare"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/yumurta")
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
