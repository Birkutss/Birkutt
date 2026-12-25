"""
3D Shorts: "Yüzde Kaç Zıplak?" (E4: uzun, tırmanan karşılaştırma) - duvarı hangi top aşar?

Altı deneme, tek değişken: topun geri sıçrama oranı (%0, 25, 50, 75, 100 ve sürpriz %85).
%75 duvara takılır, %100 duvarı aşar ama bardağın kenarından seker, %85 tam içine girer (doruk, sonda).
Hareket 2B fizikle hesaplanır (yerçekimi + geri sıçrama katsayısı); elle ayarlanmış yörünge yoktur.

Kullanım:
    python3 blender3d/ziplama_yuzde.py --cikti cikti/ziplama --onizleme --kareler 1,40,100
    python3 blender3d/ziplama_yuzde.py --cikti cikti/ziplama --carpan 0.75 --ornek 20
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
from dalga_topu import _fcurveler  # noqa: E402
from halka_atma import malzeme  # noqa: E402

FPS = 30
G = 9.8
R = 0.23
H = 4.0                      # düşüş yüksekliği (merkez)
VX = 1.2
AGIZ_X, BORU_Z = -1.9, R + H
DUVAR_X, DUVAR_W, DUVAR_H = 0.10, 0.16, 2.6
BARDAK_R, BARDAK_H = 0.31, 0.6
SEKME_X = AGIZ_X + VX * math.sqrt(2 * H / G)

# (oran, süre, renk)
DENEME = [
    (0.00, 2.00, (0.95, 0.10, 0.16)),
    (0.25, 2.30, (1.00, 0.38, 0.04)),
    (0.50, 2.30, (1.00, 0.78, 0.05)),
    (0.75, 2.60, (0.12, 0.80, 0.25)),
    (1.00, 2.80, (0.10, 0.40, 1.00)),
    (0.85, 3.00, (0.70, 0.15, 1.00)),
]
BAS = [sum(d[1] for d in DENEME[:i]) for i in range(len(DENEME) + 1)]
SURE = BAS[-1]
KARE = round(SURE * FPS)


def bardak_x():
    v = 0.85 * math.sqrt(2 * G * H)
    return SEKME_X + VX * (v + math.sqrt(v * v - 2 * G * (BARDAK_H - R))) / G


BX = bardak_x()


def benzet(e, sure, son):
    """Bir denemeyi benzet: her kare için (x, z), temas listesi [(t, tür, hız)]."""
    dt = 1 / 2400
    x, z, vx, vz = AGIZ_X, BORU_Z, VX, 0.0
    yol, temas = [], []
    zemin_var, icerde = True, False
    toplam = sure + 0.8      # sonraki denemede kapaktan düşüş de görünür
    for n in range(int(toplam / dt) + 1):
        t = n * dt
        if n % round(1 / FPS / dt) == 0:
            yol.append((x, z))
        if not son and t >= sure:
            zemin_var = False
        vz -= G * dt
        x += vx * dt
        z += vz * dt
        if zemin_var and x < DUVAR_X and z < R and vz < 0:
            z = R
            hiz = -vz
            vz = hiz * e if hiz * e > 0.35 else 0.0
            if hiz > 0.5:
                temas.append((t, "zemin", hiz))
            if vz == 0.0:
                vx *= 1 - 3.0 * dt
        # duvar (yan yüz)
        if vx > 0 and x < DUVAR_X and x + R > DUVAR_X - DUVAR_W / 2 and z < DUVAR_H:
            x = DUVAR_X - DUVAR_W / 2 - R
            if vx > 0.25:
                temas.append((t, "duvar", vx))
            vx = -vx * max(0.25, 0.6 * e)
        # bardağın kenarları
        for kx in (BX - BARDAK_R, BX + BARDAK_R):
            dx, dz = x - kx, z - BARDAK_H
            m = math.hypot(dx, dz)
            if m < R and not icerde and x > DUVAR_X:
                nx, nz = dx / m, dz / m
                vn = vx * nx + vz * nz
                if vn < 0:
                    vx -= (1 + 0.7 * e) * vn * nx
                    vz -= (1 + 0.7 * e) * vn * nz
                    temas.append((t, "kenar", -vn))
                x, z = kx + nx * R, BARDAK_H + nz * R
        if not icerde and abs(x - BX) < BARDAK_R - R * 0.6 and z < BARDAK_H:
            icerde = True
            temas.append((t, "bardak", -vz))
        if icerde:
            x += (BX - x) * 12 * dt
    return yol, temas


SIM = [benzet(d[0], d[1], i == len(DENEME) - 1) for i, d in enumerate(DENEME)]


def denetle():
    turler = [[c[1] for c in s[1]] for s in SIM]
    for i in range(3):
        assert "bardak" not in turler[i] and "kenar" not in turler[i], turler[i]
        assert max(p[0] for p in SIM[i][0]) < DUVAR_X
    assert "duvar" in turler[3] and "bardak" not in turler[3], turler[3]
    assert "kenar" in turler[4] and "bardak" not in turler[4], turler[4]
    assert turler[5][-1] == "bardak" and "kenar" not in turler[5] and "duvar" not in turler[5], turler[5]
    t_son = BAS[5] + SIM[5][1][-1][0]
    assert 0.25 <= SURE - t_son <= 0.65, SURE - t_son
    ks = sorted({o["kare"] for o in olaylar()})
    ara = max(b - a for a, b in zip(ks, ks[1:] + [ks[0] + KARE]))
    assert ara <= FPS, ara
    print(f"[denetim] {KARE} kare, doruk {t_son:.2f}/{SURE:.2f} sn, en uzun sessizlik {ara} kare,",
          [t[-1] for t in turler])


def olaylar():
    nota = [130.8, 164.8, 196.0, 261.6, 392.0, 329.6]
    o = []
    for i, (e, sure, _) in enumerate(DENEME):
        o.append({"kare": round(BAS[i] * FPS), "tur": "tik", "nota": 523.25 + 90 * i, "guc": 1.4})
        if i:
            o.append({"kare": round(BAS[i] * FPS) + 2, "tur": "ahsap", "nota": 330})
        for t, tur, hiz in SIM[i][1]:
            k = round((BAS[i] + t) * FPS) % KARE
            if t > sure + 0.3:
                continue
            if tur == "zemin":
                if hiz > 5:
                    o.append({"kare": k, "tur": "jole", "nota": nota[i]})
                else:
                    o.append({"kare": k, "tur": "tik", "nota": nota[i] * 3, "guc": min(1.5, hiz / 2)})
            elif tur == "duvar":
                o.append({"kare": k, "tur": "bonk"})
            elif tur == "kenar":
                o.append({"kare": k, "tur": "cam", "nota": 987.8, "uzunluk": 0.5})
            else:
                o.append({"kare": k, "tur": "final"})
        # uçuş: ilk sekmeden sonra yükselen küçük notalar (gerilim), sessizlik kalmasın
        ilk = next(c[0] for c in SIM[i][1] if c[1] == "zemin")
        sonraki = [c[0] for c in SIM[i][1] if c[0] > ilk + 0.05] + [sure]
        n = int((sonraki[0] - ilk) / 0.24)
        for j in range(1, n + 1):
            if ilk + 0.24 * j < sonraki[0] - 0.1:
                o.append({"kare": round((BAS[i] + ilk + 0.24 * j) * FPS) % KARE, "tur": "tik",
                          "nota": nota[i] * 2 * 2 ** (j * 2 / 12), "guc": 0.7})
    return sorted(o, key=lambda a: a["kare"])


def ezilme(i, t):
    """Temas sonrası yassılma: oran düşükse derin ve kalıcı, yüksekse kısa ve yaylı."""
    e = DENEME[i][0]
    s = 0.0
    for tc, tur, hiz in SIM[i][1]:
        if tur == "zemin" and t >= tc:
            d = t - tc
            guc = min(1.0, hiz / 8)
            s = max(s, (0.20 + 0.35 * (1 - e)) * guc * math.exp(-d / 0.07))
            if e == 0:
                s = max(s, 0.45 * guc)
    return s


def kapak_aci(t):
    """Zemin kapağı: her yeni denemenin başında açılıp önceki topu bırakır."""
    for i in range(1, len(DENEME)):
        d = t - BAS[i]
        if 0 <= d < 0.72:
            if d < 0.2:
                return 1.35 * (d / 0.2) ** 1.5
            if d < 0.42:
                return 1.35
            u = (d - 0.42) / 0.30
            return 1.35 * (1 - u * u * (3 - 2 * u))
    return 0.0


def kutu(ad, boyut, yer, mat, pah=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=yer)
    o = bpy.context.active_object
    o.name = ad
    o.scale = boyut
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new("Pah", "BEVEL")
    b.width, b.segments = pah, 3
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o


def tup(ad, ic, dis, boy, mat):
    """Ucu açık kalın boru (z ekseni boyunca, 0..boy)."""
    n = 96
    v, f = [], []
    for r, z in ((dis, 0), (dis, boy), (ic, boy), (ic, 0)):
        v += [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    for h in range(4):
        a, b = h * n, ((h + 1) % 4) * n
        f += [(a + k, a + (k + 1) % n, b + (k + 1) % n, b + k) for k in range(n)]
    m = bpy.data.meshes.new(ad)
    m.from_pydata(v, [], f)
    m.update()
    o = bpy.data.objects.new(ad, m)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    b = o.modifiers.new("Pah", "BEVEL")
    b.width, b.segments, b.limit_method = 0.02, 3, "ANGLE"
    return o


def sabitle(obj, tur):
    for fc in _fcurveler(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = tur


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
    sc.render.motion_blur_shutter = 0.4
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.20, 0.18, 0.40, 1)
    bg.inputs[1].default_value = 0.35
    sc.world = w

    # arka duvar
    # arka duvar: mat yuvarlak karolar (parlak yansıma yok, sahneye doku verir)
    kutu("Arka", (12, 0.2, 14), (0, 2.1, 2), malzeme("Arka", (0.012, 0.008, 0.04), rough=0.9, coat=0.0))
    karo = [malzeme(f"Karo{j}", c, rough=0.75, coat=0.0)
            for j, c in enumerate([(0.040, 0.022, 0.13), (0.055, 0.028, 0.17), (0.030, 0.020, 0.105)])]
    ilk = [kutu(f"K{j}", (0.46, 0.2, 0.46), (0, 1.95, -50), m, 0.06) for j, m in enumerate(karo)]
    for a in range(-7, 8):
        for b in range(-6, 15):
            o = ilk[(a * 7 + b * 5 + a * b) % 3].copy()
            o.location = (a * 0.5, 1.95, b * 0.5)
            sc.collection.objects.link(o)

    # zemin kapağı: sol ucundan menteşeli
    sol = -2.35
    uz = DUVAR_X - DUVAR_W / 2 - 0.02 - sol
    zemin = kutu("Zemin", (uz, 1.3, 0.16), (sol + uz / 2, 0, -0.08),
                 malzeme("Zemin", (0.62, 0.62, 0.75), rough=0.3))
    mentese = bpy.data.objects.new("Mentese", None)
    mentese.location = (sol, 0, -0.08)
    sc.collection.objects.link(mentese)
    bpy.context.view_layer.update()
    zemin.parent = mentese
    zemin.matrix_parent_inverse = mentese.matrix_world.inverted()
    for k in range(KARE + 1):
        mentese.rotation_euler = (0, kapak_aci((k % KARE) / FPS), 0)
        mentese.keyframe_insert("rotation_euler", index=1, frame=k + 1)
    sabitle(mentese, "LINEAR")

    # duvar: şeker tuğlalar (3 sütun derinlik, 10 sıra) + alt gövde
    sira = 10
    th = DUVAR_H / sira
    tonlar = [malzeme(f"Tugla{j}", c, rough=0.18, coat=1.0)
              for j, c in enumerate([(0.85, 0.03, 0.16), (1.0, 0.16, 0.36)])]
    for r in range(sira):
        for s in range(4):
            kutu(f"T{r}_{s}", (DUVAR_W, 0.31, th - 0.012), (DUVAR_X, -0.48 + 0.32 * s, th * (r + 0.5)),
                 tonlar[(r + s) % 2], 0.025)
    kutu("DuvarAlt", (DUVAR_W, 1.28, 4), (DUVAR_X, 0, -2.01), tonlar[0])

    # bardak + ayağı
    altin = malzeme("Altin", (1.0, 0.45, 0.02), rough=0.15, coat=1.0, emis=0.1)
    tup("Bardak", BARDAK_R, BARDAK_R + 0.06, BARDAK_H + 3.6, altin).location = (BX, 0, -3.6)

    # doruk: bardak parlar, ağzından konfeti fışkırır (son karede kaybolur)
    t_gol = BAS[5] + SIM[5][1][-1][0]
    sok = altin.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for t, v in ((0, 0.1), (t_gol - 0.03, 0.1), (t_gol + 0.07, 2.2), (SURE, 0.1)):
        sok.default_value = v
        sok.keyframe_insert("default_value", frame=t * FPS + 1)
    rng = random.Random(7)
    for n in range(70):
        o = kutu(f"Konfeti{n}", (0.085, 0.085, 0.03), (0, 0, -50), bpy.data.materials.get(f"Kn{n % 6}") or
                 malzeme(f"Kn{n % 6}", DENEME[n % 6][2], rough=0.3, emis=0.4), 0.008)
        aci, yat, dik = rng.uniform(0, 6.28), rng.uniform(0.3, 1.9), rng.uniform(3.0, 7.0)
        don = [rng.uniform(-9, 9) for _ in range(3)]
        k0, k1 = int(t_gol * FPS), KARE
        for k in range(k0 - 1, k1 + 1):
            d = max(0.0, k / FPS - t_gol)
            o.location = (BX + yat * math.cos(aci) * d, 0.7 * yat * math.sin(aci) * d,
                          BARDAK_H - 0.1 + dik * d - 0.5 * G * d * d)
            o.rotation_euler = [q * d for q in don]
            b = 0.001 if d <= 0 else min(1.0, (SURE - k / FPS) / 0.15)
            o.scale = (max(b, 0.001),) * 3
            for yol in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(yol, frame=k + 1)
        sabitle(o, "LINEAR")

    # besleme borusu
    boru = tup("Boru", R + 0.04, R + 0.11, 1.6, malzeme("Boru", (0.10, 0.75, 0.80), rough=0.2, coat=1.0))
    boru.rotation_euler = (0, math.radians(90), 0)
    boru.location = (AGIZ_X - 1.6, 0, BORU_Z)

    # toplar
    for i, (e, sure, renk) in enumerate(DENEME):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=64, ring_count=32)
        o = bpy.context.active_object
        o.name = f"Top{i}"
        bpy.ops.object.shade_smooth()
        o.data.materials.append(malzeme(f"Top{i}", renk, rough=0.12, coat=1.0, emis=0.12))
        yol = SIM[i][0]
        b = round(BAS[i] * FPS)
        for k in range(-3, len(yol)):
            kare = b + k + 1
            if kare > KARE + 1:
                break
            x, z = yol[max(0, k)]
            if k < 0:
                x += VX * k / FPS
            s = ezilme(i, max(0, k) / FPS)
            o.location = (x, 0, z - R * s)
            o.scale = (1 + 0.55 * s, 1 + 0.55 * s, 1 - s)
            o.keyframe_insert("location", frame=kare)
            o.keyframe_insert("scale", frame=kare)
        sabitle(o, "LINEAR")
        # görünürlük
        for kare, gizli in ((-5, True), (b - 2, False), (b + len(yol) - 1, True)):
            o.hide_render = gizli
            o.keyframe_insert("hide_render", frame=kare)

        # yüzde yazısı
        c = bpy.data.curves.new(f"Y{i}", "FONT")
        c.body = f"{round(e * 100)}%"
        c.size, c.extrude, c.bevel_depth = 1.25, 0.06, 0.012
        c.align_x, c.align_y = "CENTER", "CENTER"
        c.font = bpy.data.fonts.load("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", check_existing=True)
        y = bpy.data.objects.new(f"Yuzde{i}", c)
        y.rotation_euler = (math.radians(90), 0, 0)
        y.location = (0.05, 1.6, 3.75)
        sc.collection.objects.link(y)
        c.materials.append(malzeme(f"Ym{i}", renk, rough=0.4, coat=0.0, emis=0.9))
        son = round(BAS[i + 1] * FPS)
        for kare, gizli in ((-5, True), (b + 1, False), (son + 1, True)):
            y.hide_render = gizli
            y.keyframe_insert("hide_render", frame=kare)
        for d, s in ((0, 1.25), (5, 1.0)):        # küçük "pop"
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
    hedef.location = (0, 0, 1.85)
    sc.collection.objects.link(hedef)
    isik("Anahtar", (-3.5, -5, 7), 850, 3.5, (1, 0.96, 0.92), hedef)
    isik("Dolgu", (4, -4, 1), 300, 3, (0.6, 0.7, 1), hedef)
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    cam.lens = 50
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.35, -10.4, 2.9)
    sc.collection.objects.link(co)
    c = co.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = hedef, "TRACK_NEGATIVE_Z", "UP_Y"
    sc.camera = co
    return sc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/ziplama")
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
