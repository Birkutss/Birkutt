"""
3D Shorts: "Engelin Altından Kim Geçer?" (sığacak mı) - kamyonla gelen ördek, domuz ve fil alçak engelin altından geçer.

Fil milimetrik sığar. Zürafa engelden çok uzundur: önünde durur, sonra boynunu geriye yatırıp limbo ile fırlar (doruk).
Engele hiçbir parçanın değmediği denetle() içinde her karede ölçülür.

Kullanım:
    python3 blender3d/limbo_zurafa.py --cikti cikti/limbo --onizleme --kareler 1,40,100
    python3 blender3d/limbo_zurafa.py --cikti cikti/limbo --carpan 0.75 --ornek 16
    python3 blender3d/montaj.py cikti/limbo --video videolar/3d-33-limbo-zurafa.mp4 --yazi-y 0.06 --yazi "WILL THEY ALL FIT?"
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
import hayvanlar  # noqa: E402
from halka_atma import malzeme  # noqa: E402
from ziplama_yuzde import kutu, sabitle  # noqa: E402

FPS = 30
SURE = 9.1
KARE = round(SURE * FPS)
K_DORUK = KARE - 18
T_D = K_DORUK / FPS           # zürafa boynunu yatırıp fırlar
KASA = 0.75                   # kamyon kasasının yüksekliği
ENGEL, ENGEL_R = 3.10, 0.13   # engel ekseninin yüksekliği ve yarıçapı
T_GEC = (1.35, 3.05, 5.05)    # ördek, domuz, filin hortumu engelin altında
HIZ = 2.2
DUR_X = -1.05                 # zürafanın boyun tabanı burada durur
DUR_T = 7.45
ONX = 1.60                    # kamyonun ön ucu (merkeze göre)


def yum(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def kamyon_x(i, t):
    """i. kamyonun merkezi. Zürafa döngünün başında hâlâ sağa kaçmaktadır."""
    if i < 3:
        if t > 8.0:                       # döngünün sonunda ördek yeniden yaklaşır
            t = t - SURE if i == 0 else t
        u = t - T_GEC[i]
        if i == 2:
            return HIZ * u - 0.9 * math.tanh(u / 0.5) - hayvanlar.fil_uc_x
        return (2.6 if i == 0 else HIZ) * u
    t = t + SURE if t < 1.5 else t
    a = HIZ / 1.2
    if t < DUR_T - 1.2:
        b = DUR_X - 0.5 * a * 1.44 - HIZ * (DUR_T - 1.2 - t)
    elif t < DUR_T:
        b = DUR_X - 0.5 * a * (DUR_T - t) ** 2
    elif t < T_D:
        b = DUR_X
    else:
        b = DUR_X + 0.5 * 25.0 * (t - T_D) ** 2
    return b - hayvanlar.BOYUN_TABAN[0]


def zipla(i, t):
    """Kasanın hafif yaylanması; zürafa kamyonu durunca öne dalar."""
    x = kamyon_x(i, t)
    return 0.018 * math.sin(x * 7.0 + i)


def boyun(t):
    """(boyun açısı, baş eğimi): yolda sallanır, durunca engele bakar, son anda geriye yatar."""
    t = t + SURE if t < 1.5 else t
    sal = 0.07 * math.sin(2 * math.pi * 1.1 * t)
    if t >= DUR_T - 0.25:
        d = t - DUR_T + 0.25
        sal = 0.07 * math.sin(2 * math.pi * 1.1 * (DUR_T - 0.25)) * math.exp(-4 * d) - 0.30 * math.exp(-3.2 * d) * math.sin(7.5 * d)
    e = yum((t - DUR_T - 0.05) / 0.25) * 0.55                          # aşağı, engele bakar
    if T_D - 0.45 < t:
        e += 0.0 - 0.35 * yum((t - T_D + 0.45) / 0.2)
    u = yum((t - T_D + 0.10) / 0.26)
    return sal * (1 - u) + 1.86 * u, e * (1 - u) + 0.15 * u


def zurafa_noktalari(t):
    """(x, z, yarıçap) örnekleri: boyun ve baş (dünya)."""
    x0 = kamyon_x(3, t)
    z0 = KASA + zipla(3, t)
    aci, eg = boyun(t)
    yol = hayvanlar.boyun_yolu(aci)
    p = [(x0 + x, z0 + z, hayvanlar.boyun_yaricap(j / len(yol))) for j, (x, z, _) in enumerate(yol)]
    x, z, a = yol[-1]
    a += eg
    for bx, bz, r in ((0.06, 0.12, 0.25), (0.36, 0.03, 0.17), (0.52, 0.03, 0.11), (-0.05, 0.40, 0.05), (-0.06, 0.51, 0.06), (0.16, 0.20, 0.10)):
        p.append((x0 + x + bx * math.cos(a) + bz * math.sin(a), z0 + z - bx * math.sin(a) + bz * math.cos(a), r))
    return p


def denetle():
    en = 9.0
    for k in range(KARE * 4):
        t = k / FPS / 4
        for x, z, r in zurafa_noktalari(t):
            en = min(en, math.hypot(x, z - ENGEL) - r - ENGEL_R)
    assert en > 0.02, f"zürafa engele değiyor: {en:.3f}"
    fil = ENGEL - ENGEL_R - (KASA + 0.018 + hayvanlar.fil_tepe)
    assert 0.01 < fil < 0.08, fil
    boy = max(z + r for x, z, r in zurafa_noktalari(DUR_T + 0.8))
    for k in range(KARE):                                              # kamyonlar çakışmaz
        xs = sorted(kamyon_x(i, k / FPS) for i in range(4))
        assert min(b - a for a, b in zip(xs, xs[1:]) if a > -4.5 and b < 4.5 or b - a < 0.1) > 2.8 if any(a > -4.5 and b < 4.5 for a, b in zip(xs, xs[1:])) else True, (k, xs)
    for i in range(4):
        d = abs(kamyon_x(i, 0) - kamyon_x(i, SURE))
        assert d < 1e-6 or min(abs(kamyon_x(i, 0)), abs(kamyon_x(i, SURE))) > 4.2, (i, d)
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    print(f"[denetim] {KARE} kare, doruk {T_D:.2f}/{SURE:.2f} sn; zürafa boyu {boy:.2f} (engel altı {ENGEL - ENGEL_R:.2f}), limbo boşluğu {en:.3f}, "
          f"fil boşluğu {fil:.3f}, sessizlik {ara} kare")


def olaylar():
    o = [{"kare": 0, "tur": "tik", "nota": 392.0, "guc": 0.8}]
    for i, nota in enumerate((523.25, 659.25, 783.99)):
        k = round(T_GEC[i] * FPS)
        o += [{"kare": k, "tur": "cam", "nota": nota, "uzunluk": 0.5}, {"kare": k + 4, "tur": "cam_tik", "nota": nota * 2, "guc": 1.2}]
    o += [{"kare": round((T_GEC[2] - 0.15) * FPS), "tur": "sikis"}]
    for k in range(8, round((DUR_T - 0.3) * FPS), 8):              # tekerlek tıkırtısı
        o.append({"kare": k, "tur": "tik", "nota": 261.63 * (1.5 if k // 8 % 2 else 1.0), "guc": 0.6})
    o += [{"kare": round((DUR_T - 0.2) * FPS), "tur": "sikis"}, {"kare": round(DUR_T * FPS), "tur": "bonk"}]
    for j, k in enumerate(range(round(DUR_T * FPS) + 6, K_DORUK - 2, 5)):       # gerilim: yükselen uyarı
        o.append({"kare": k, "tur": "tik", "nota": 440.0 * 2 ** (j / 12), "guc": 1.6})
    o += [{"kare": K_DORUK - 2, "tur": "jole", "nota": 246.9}, {"kare": K_DORUK + 2, "tur": "firlat"}, {"kare": K_DORUK + 10, "tur": "final"}]
    return sorted(o, key=lambda a: a["kare"])


def kamyon(n, renk):
    """Oyuncak kamyon: kasa üstü z=KASA, +x'e bakar. (kök, tekerlekler)"""
    m = malzeme(f"Kamyon{n}", renk, rough=0.28, coat=0.9)
    koyu = malzeme(f"Lastik{n}", (0.015, 0.015, 0.02), rough=0.6, coat=0.1)
    jant = malzeme(f"Jant{n}", (0.95, 0.90, 0.80), rough=0.3, coat=0.6)
    cam = malzeme(f"Cam{n}", (0.02, 0.10, 0.20), rough=0.05, coat=1.0)
    far = malzeme(f"Far{n}", (1.0, 0.85, 0.45), rough=0.2, coat=1.0, emis=1.0)
    p = [kutu("Kasa", (2.15, 1.25, 0.20), (-0.12, 0, KASA - 0.10), m, 0.06), kutu("Sase", (2.6, 0.7, 0.16), (0.1, 0, 0.42), koyu, 0.04),
         kutu("Kabin", (0.56, 1.20, 0.86), (1.30, 0, 0.78), m, 0.13), kutu("OnCam", (0.06, 0.95, 0.30), (1.57, 0, 0.98), cam, 0.02),
         kutu("YanCam", (0.30, 1.22, 0.28), (1.32, 0, 0.98), cam, 0.03), kutu("Tampon", (0.12, 1.22, 0.14), (1.58, 0, 0.42), jant, 0.05)]
    p += [hayvanlar.boya(hayvanlar.elips((1.59, y, 0.62), (0.035, 0.09, 0.09)), far) for y in (-0.42, 0.42)]
    kok = hayvanlar._kok(f"KamyonK{n}", p)
    teker = []
    for x in (-0.80, 1.05):
        for sg in (-1, 1):
            t = bpy.data.objects.new("Teker", None)
            bpy.context.scene.collection.objects.link(t)
            t.location, t.parent = (x, sg * 0.56, 0.32), kok
            for r, d, mt in ((0.32, 0.24, koyu), (0.18, 0.26, jant)):
                bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, vertices=48, rotation=(math.radians(90), 0, 0))
                o = bpy.context.active_object
                b = o.modifiers.new("Pah", "BEVEL")
                b.width, b.segments, b.limit_method = 0.04, 3, "ANGLE"
                bpy.ops.object.shade_smooth()
                o.data.materials.append(mt)
                o.parent = t
            for a in range(5):                      # jant delikleri: dönüş görünsün
                q = hayvanlar.boya(hayvanlar.elips((0.10 * math.cos(a * 1.2566), sg * 0.13, 0.10 * math.sin(a * 1.2566)), (0.028, 0.012, 0.028)), koyu)
                q.parent = t
            teker.append(t)
    return kok, teker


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
    sc.render.motion_blur_shutter = 0.35
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Very High Contrast"
    sc.view_settings.exposure = -0.8
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.80, 1.0, 1)
    bg.inputs[1].default_value = 0.7
    sc.world = w

    def bagla(o):
        sc.collection.objects.link(o)
        return o

    # gök duvarı, tepeler, bulutlar, yol
    kutu("Gok", (40, 0.2, 40), (0, 9, 6), malzeme("Gok", (0.01, 0.30, 0.85), rough=1.0, coat=0.0, emis=0.25), 0.01)
    cim = [malzeme(f"Cim{j}", c, rough=0.8, coat=0.0) for j, c in enumerate([(0.03, 0.42, 0.06), (0.06, 0.58, 0.08)])]
    for x, y, r, h, j in ((-3.6, 6.5, 4.2, 2.6, 0), (3.4, 7.0, 4.6, 3.3, 0), (0.3, 5.0, 3.6, 1.5, 1), (-5.5, 4.4, 3.0, 1.2, 1), (5.6, 4.6, 3.2, 1.4, 1)):
        hayvanlar.boya(hayvanlar.elips((x, y, 0), (r, 1.5, h)), cim[j])
    bulut = malzeme("Bulut", (1, 1, 1), rough=0.9, coat=0.0, emis=0.25)
    for x, z, s in ((-2.0, 5.6, 0.75), (2.7, 4.7, 0.6)):
        for dx, dz, r in ((-0.8, 0, 0.5), (0, 0.18, 0.72), (0.8, 0, 0.52), (0.35, -0.1, 0.55), (-0.4, -0.1, 0.5)):
            hayvanlar.boya(hayvanlar.elips((x + dx * s, 7.6, z + dz * s), (r * s, 0.4 * s, r * s)), bulut)
    kutu("Cimen", (40, 40, 0.2), (0, 0, -0.16), cim[1], 0.01)
    kutu("Yol", (40, 2.9, 0.2), (0, 0, -0.10), malzeme("Yol", (0.06, 0.06, 0.09), rough=0.75, coat=0.0), 0.02)
    ser = malzeme("Serit", (0.95, 0.92, 0.85), rough=0.6, coat=0.0)
    for j in range(-9, 10):
        kutu("S", (0.7, 0.10, 0.02), (j * 1.25, -1.18, 0.004), ser, 0.005)

    # engel: kırmızı-beyaz çubuk, iki direk, uyarı lambaları, yükseklik levhası
    kirmizi = malzeme("EKirmizi", (0.90, 0.01, 0.03), rough=0.3, coat=0.8)
    beyaz = malzeme("EBeyaz", (0.95, 0.95, 0.95), rough=0.3, coat=0.8)
    direk = malzeme("Direk", (1.0, 0.55, 0.02), rough=0.35, coat=0.7)
    n = 9
    for j in range(n):
        bpy.ops.mesh.primitive_cylinder_add(radius=ENGEL_R, depth=2.85 / n, vertices=48, location=(0, -0.95 + 2.85 * (j + 0.5) / n, ENGEL), rotation=(math.radians(90), 0, 0))
        bpy.ops.object.shade_smooth()
        bpy.context.active_object.data.materials.append((kirmizi, beyaz)[j % 2])
    lamba = malzeme("Lamba", (1.0, 0.50, 0.0), rough=0.2, coat=1.0, emis=0.6)
    hayvanlar.boya(hayvanlar.elips((0, -0.98, ENGEL), (0.19, 0.19, 0.19)), kirmizi)
    for y in (1.95,):                      # tek direk: engel arkadan uzanır, önü açık kalır
        kutu("Direk", (0.32, 0.32, ENGEL + 0.25), (0, y, (ENGEL + 0.25) / 2), direk, 0.05)
        kutu("Taban", (0.6, 0.6, 0.16), (0, y, 0.08), kirmizi, 0.05)
        hayvanlar.boya(hayvanlar.elips((0, y, ENGEL + 0.42), (0.24, 0.24, 0.27)), lamba)
    d = lamba.node_tree.nodes["Principled BSDF"].inputs
    for k in range(KARE + 1):
        t = k / FPS
        c, g = (1.0, 0.50, 0.0), 0.5
        for tg in T_GEC:
            if 0 <= t - tg < 0.6:
                c, g = (0.02, 1.0, 0.10), 2.5
        if DUR_T - 0.5 < t < T_D + 0.25:
            c, g = (1.0, 0.0, 0.02), 3.5 if int(t * 8) % 2 else 0.5
        for ad, q in (("Base Color", (*c, 1)), ("Emission Color", (*c, 1)), ("Emission Strength", g)):
            d[ad].default_value = q
            d[ad].keyframe_insert("default_value", frame=k + 1)

    # kamyonlar ve yolcular
    renk = [(0.0, 0.20, 0.90), (0.05, 0.60, 0.15), (0.95, 0.30, 0.0), (0.42, 0.03, 0.70)]
    kam = [kamyon(j, c) for j, c in enumerate(renk)]
    yolcu = [hayvanlar.ordek(), hayvanlar.domuz()]
    fk, kulak = hayvanlar.fil()
    yolcu.append(fk)
    zk, boy, bas = hayvanlar.zurafa()
    yolcu.append(zk)
    for (kok, _), y in zip(kam, yolcu):
        y.parent = kok
        y.location = (0, 0, KASA)
    for i, (kok, teker) in enumerate(kam):
        for k in range(-1, KARE + 2):
            t = min(SURE - 1e-6, max(0.0, k / FPS))
            x = kamyon_x(i, t)
            kok.location = (max(-7, min(9, x)), 0, zipla(i, t))
            kok.keyframe_insert("location", frame=k + 1)
            for q in teker:
                q.rotation_euler = (0, x / 0.32, 0)
                q.keyframe_insert("rotation_euler", frame=k + 1)
            if i == 2:
                for sg, e in zip((-1, 1), kulak):
                    e.rotation_euler = (0, 0, sg * (-0.38 - 0.2 * math.sin(5 * t)))
                    e.keyframe_insert("rotation_euler", frame=k + 1)
        for o in [kok] + teker + (kulak if i == 2 else []):
            sabitle(o, "LINEAR")
        # döngü sıçraması kadraj dışında; hareket bulanıklığı için sabit
    hedef = bagla(bpy.data.objects.new("Hedef", None))
    hedef.location = (-0.12, 0, 2.38)

    def bak(o):
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"

    for ad, yer, enerji, boyut, r in (("Anahtar", (-4, -9, 10), 2300, 2.5, (1, 0.95, 0.86)), ("Dolgu", (6, -8, 3), 600, 4, (0.85, 0.92, 1))):
        l = bpy.data.lights.new(ad, "AREA")
        l.energy, l.size, l.color = enerji, boyut, r
        o = bagla(bpy.data.objects.new(ad, l))
        o.location = yer
        bak(o)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit, cam.sensor_height, cam.lens = "VERTICAL", 36, 77
    co = bagla(bpy.data.objects.new("Kamera", cam))
    co.location = (6.0, -14.4, 3.3)
    bak(co)
    sc.camera = co

    def yerlestir(k):
        aci, eg = boyun(k / FPS)
        hayvanlar.boyun_kur(boy, bas, aci, eg)
    return sc, yerlestir


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/limbo")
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
    sc, yerlestir = sahne_kur(0.4 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    kareler = [int(k) for k in a.kareler.split(",")] if a.kareler else range(1, KARE + 1)
    for k in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"kare_{k:04d}.png"))
        if os.path.exists(yol):
            continue
        sc.render.use_motion_blur = k > K_DORUK or k < 8
        sc.frame_set(k)
        yerlestir(k - 1)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print(f"[{k}/{KARE}]", flush=True)


if __name__ == "__main__":
    main()
