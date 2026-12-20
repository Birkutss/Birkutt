"""
3D Shorts #11: "Zig-Zag Kule Yarışı" (Hangisi kazanır #3) - dört kule, her birinde farklı sayıda
zig-zag rampa (4, 8, 5, 6). Az rampalı kule dik ama her dönüşte çok hız kaybeder; çok rampalı kule
yavaş başlar ama dönüşlerde hızını korur. Kapılar açılır, toplar yuvarlanır; ilk düşen kazanır.

Fizik: her rampada a = 5/7 * g * sinθ (yuvarlanan dolu küre), her dönüşte hız r katsayısıyla azalır.
Liderlik yarış boyunca el değiştirir (4'lü önde başlar, 8'li sondan gelip kazanır).
Döngü: kazanandan sonra toplar kovalarda küçülerek kaybolur, yenileri tepede belirir, kapılar kalkar;
kare 1 ile kare 241 aynıdır.

Kullanım:
    python3 blender3d/zigzag_yaris.py --cikti cikti/zigzag --onizleme --kareler 1,60,140,180,236
    python3 blender3d/zigzag_yaris.py --cikti cikti/zigzag
    python3 blender3d/montaj.py cikti/zigzag --video videolar/3d-11-zigzag-yaris.mp4
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dalga_topu import _fcurveler  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

G = 1.6            # yarış döngünün tamamına yayılır (sonuçtan sonra ölü süre bırakma)
H = 7.0            # toplam iniş
W = 0.9            # rampanın yatay açıklığı
Z_UST = 7.6        # ilk rampanın tepe yüksekliği
RT = 0.155
KOLON = 1.12       # kolon aralığı
T_KAPI = 0.5       # kapılar iner
T_KAYBOL = (7.2, 7.5)
T_BELIR = (7.55, 7.95)
T_KAPI_KALK = (7.45, 7.85)

# (ad, renk, rampa sayısı, dönüş hız katsayısı, kolon sırası)
TOPLAR = [
    ("Kirmizi", (1.0, 0.12, 0.15), 4, 0.33, 0),
    ("Sari", (1.0, 0.75, 0.05), 8, 0.875, 1),
    ("Mavi", (0.1, 0.4, 1.0), 5, 0.54, 2),
    ("Yesil", (0.15, 0.85, 0.25), 6, 0.66, 3),
]


def kolon_x(sira):
    return (sira - 1.5) * KOLON


def rampalar(n, sira):
    """Rampa uç noktaları [(x0,z0,x1,z1)], kolonun ortasına göre."""
    xc = kolon_x(sira)
    h = H / n
    out = []
    for i in range(n):
        sag = (i % 2 == 0)
        x0 = xc - W / 2 if sag else xc + W / 2
        x1 = xc + W / 2 if sag else xc - W / 2
        z0 = Z_UST - i * h
        out.append((x0, z0, x0 + (x1 - x0), z0 - h))
    return out


def simule(n, r, dt=1e-4):
    """Rampa boyunca kat edilen yol s(t) (t: kapı açılışından itibaren) için örnekler + bitiş zamanı."""
    h = H / n
    L = math.hypot(W, h)
    a = 5 / 7 * G * h / L
    t, v, s_top = 0.0, 0.0, 0.0
    ornek = [(0.0, 0.0, 0.0)]   # (t, s, v)
    for i in range(n):
        s = 0.0
        while s < L:
            v += a * dt
            s += v * dt
            t += dt
            if len(ornek) == 0 or t - ornek[-1][0] >= 1 / 600:
                ornek.append((t, s_top + min(s, L), v))
        s_top += L
        if i < n - 1:
            v *= r
    ornek.append((t, s_top, v))
    return ornek, t


def yol_konum(n, sira, s):
    """Toplam yol s'deki top merkezinin (x, z) konumu ve hareket yönü işareti."""
    h = H / n
    L = math.hypot(W, h)
    rp = rampalar(n, sira)
    i = min(int(s // L), n - 1)
    u = min(1.0, (s - i * L) / L)
    x0, z0, x1, z1 = rp[i]
    x = x0 + (x1 - x0) * u
    z = z0 + (z1 - z0) * u
    # rampanın üst yüzü normali
    dx, dz = (x1 - x0) / L, (z1 - z0) / L
    nx, nz = -dz, dx
    if nz < 0:
        nx, nz = -nx, -nz
    return x + nx * (RT + 0.03), z + nz * (RT + 0.03), (1 if x1 > x0 else -1)


def s_at(ornek, t):
    if t <= 0:
        return 0.0
    if t >= ornek[-1][0]:
        return ornek[-1][1]
    lo, hi = 0, len(ornek) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if ornek[m][0] <= t:
            lo = m
        else:
            hi = m
    t0, s0, _ = ornek[lo]
    t1, s1, _ = ornek[hi]
    return s0 + (s1 - s0) * (t - t0) / max(1e-9, t1 - t0)


def yumusak(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def hesapla():
    """Her top için kare başına (x, z, rot_y, ölçek) ve bitiş zamanları."""
    sonuc = {}
    for ad, _, n, r, sira in TOPLAR:
        ornek, tb = simule(n, r)
        bitis = T_KAPI + tb
        x_son, z_son, yon_son = yol_konum(n, sira, ornek[-1][1])
        kova_z = 0.18
        kova_x = kolon_x(sira)
        kareler = []
        aci = 0.0
        onceki = None
        for k in range(KARE + 1):
            T = k / FPS
            olc = 1.0
            if T < T_KAPI:
                x, z, _ = yol_konum(n, sira, 0.0)
            elif T < bitis:
                s = s_at(ornek, T - T_KAPI)
                x, z, _ = yol_konum(n, sira, s)
            else:
                # son rampanın ucundan kovaya serbest düşüş
                dt = T - bitis
                vx = yon_son * 0.9
                x = x_son + vx * min(dt, 0.3) * (1 - min(dt, 0.3) / 0.6)
                x = min(max(x, kova_x - 0.4), kova_x + 0.4)
                z = max(kova_z + RT, z_son - 0.5 * 9.8 * dt * dt)
            if T >= T_BELIR[0]:
                x, z, _ = yol_konum(n, sira, 0.0)
                olc = yumusak((T - T_BELIR[0]) / (T_BELIR[1] - T_BELIR[0]))
            elif T >= T_KAYBOL[0]:
                olc = 1 - yumusak((T - T_KAYBOL[0]) / (T_KAYBOL[1] - T_KAYBOL[0]))
            if onceki is not None and T < T_KAYBOL[0]:
                d = math.hypot(x - onceki[0], z - onceki[1])
                yon = 1 if x >= onceki[0] else -1
                aci += yon * d / RT
            onceki = (x, z)
            if T >= T_BELIR[0]:
                aci_k = 0.0
            else:
                aci_k = aci
            kareler.append((x, z, aci_k, olc))
        sonuc[ad] = (kareler, bitis)
    return sonuc


def malzeme(ad, renk, rough=0.3, coat=0.5, emis=0.0, alfa_emis=False, carpan=6.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    nd, l = m.node_tree.nodes, m.node_tree.links
    b = nd["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    if emis:
        b.inputs["Emission Color"].default_value = (*renk, 1)
        b.inputs["Emission Strength"].default_value = emis
    if alfa_emis:
        info = nd.new("ShaderNodeObjectInfo")
        c = nd.new("ShaderNodeMath")
        c.operation = "MULTIPLY"
        c.inputs[1].default_value = carpan
        l.new(info.outputs["Alpha"], c.inputs[0])
        l.new(c.outputs[0], b.inputs["Emission Strength"])
        l.new(info.outputs["Color"], b.inputs["Emission Color"])
    return m


def malzeme_top(ad, renk):
    """İki tonlu top: yuvarlanma görünsün diye bir yarısı açık renk."""
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    nd, l = m.node_tree.nodes, m.node_tree.links
    b = nd["Principled BSDF"]
    tc = nd.new("ShaderNodeTexCoord")
    ayir = nd.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], ayir.inputs[0])
    esik = nd.new("ShaderNodeMath")
    esik.operation = "GREATER_THAN"
    esik.inputs[1].default_value = 0.0
    l.new(ayir.outputs["X"], esik.inputs[0])
    karis = nd.new("ShaderNodeMix")
    karis.data_type = "RGBA"
    karis.inputs["A"].default_value = (*renk, 1)
    acik = tuple(0.55 * c + 0.45 for c in renk)
    karis.inputs["B"].default_value = (*acik, 1)
    l.new(esik.outputs[0], karis.inputs["Factor"])
    l.new(karis.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.1
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*renk, 1)
    b.inputs["Emission Strength"].default_value = 0.4
    return m


def fc_doldur(obj, yol, indeks, degerler):
    fc = [f for f in _fcurveler(obj) if f.data_path == yol and f.array_index == indeks][0]
    v = []
    for t, d in enumerate(degerler):
        v += [t + 1, d]
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(degerler))
    fc.keyframe_points.foreach_set("co", v)
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
    fc.update()


def kutu(ad, konum, olcek, mat, rot_y=0.0, pah=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=konum)
    o = bpy.context.active_object
    o.name = ad
    o.scale = olcek
    o.rotation_euler = (0, rot_y, 0)
    if pah:
        b = o.modifiers.new("Pah", "BEVEL")
        b.width = pah
        b.segments = 3
    o.data.materials.append(mat)
    return o


def sahne_kur(carpan, ornek_sayi, veri):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek_sayi
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 3
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.02, 0.05, 0.09, 1)
    bg.inputs[1].default_value = 0.5
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]
    kazanan = min(veri, key=lambda a: veri[a][1])
    t_kaz = veri[kazanan][1]

    # Arka duvar ve zemin
    duvar = malzeme("Duvar", (0.025, 0.03, 0.09), rough=0.6, coat=0.0)
    kutu("Duvar", (0, 0.35, 4.0), (KOLON * 4 + 0.6, 0.1, 9.5), duvar, pah=0.0)
    kutu("Zemin", (0, 0, -0.1), (KOLON * 4 + 0.6, 1.2, 0.2), malzeme("Zemin", (0.08, 0.1, 0.16), rough=0.5),
         pah=0.04)
    ayrac = malzeme("Ayrac", (0.75, 0.8, 0.9), rough=0.2, coat=0.6)
    for i in range(5):
        x = (i - 2) * KOLON
        kutu(f"Ayrac_{i}", (x, 0.05, Z_UST / 2 + 0.2), (0.05, 0.5, Z_UST + 0.6), ayrac)

    for ad, renk, n, r, sira in TOPLAR:
        rm = malzeme(f"Rampa_{ad}", renk, rough=0.25, coat=0.8, emis=0.5)
        for i, (x0, z0, x1, z1) in enumerate(rampalar(n, sira)):
            L = math.hypot(x1 - x0, z1 - z0)
            aci = math.atan2(z1 - z0, x1 - x0)
            kutu(f"Rampa_{ad}_{i}", ((x0 + x1) / 2, 0.0, (z0 + z1) / 2), (L + 0.08, 0.36, 0.08), rm,
                 rot_y=-aci, pah=0.015)
        # Kova
        xc = kolon_x(sira)
        km = malzeme(f"Kova_{ad}", tuple(0.35 * c for c in renk), rough=0.2, coat=0.8, alfa_emis=True, carpan=8.0)
        kova = kutu(f"Kova_{ad}", (xc, 0.0, 0.04), (KOLON - 0.12, 0.45, 0.08), km, pah=0.02)
        for dx in (-1, 1):
            kutu(f"KovaKenar_{ad}_{dx}", (xc + dx * (KOLON - 0.16) / 2, 0.0, 0.18), (0.04, 0.45, 0.28), km)
        kova.color = (*renk, 0)
        kova.keyframe_insert("color", frame=1)
        par = []
        for T in zamanlar:
            if ad == kazanan and t_kaz <= T < T_KAYBOL[1]:
                p = 1.0 if T < T_KAYBOL[0] else 1 - yumusak((T - T_KAYBOL[0]) / (T_KAYBOL[1] - T_KAYBOL[0]))
                p *= 1 + 0.6 * math.exp(-(T - t_kaz) / 0.3)
            else:
                p = 0.0
            par.append(p)
        fc_doldur(kova, "color", 3, par)
        # Kapı
        x0, z0, _, _ = rampalar(n, sira)[0]
        kapi = kutu(f"Kapi_{ad}", (x0 + 0.3, 0.0, z0), (0.05, 0.38, 0.42), ayrac)
        kapi.keyframe_insert("location", frame=1)
        kz = []
        for T in zamanlar:
            if T < T_KAPI:
                u = 0.0
            elif T < T_KAPI_KALK[0]:
                u = yumusak((T - T_KAPI) / 0.2)
            else:
                u = 1 - yumusak((T - T_KAPI_KALK[0]) / (T_KAPI_KALK[1] - T_KAPI_KALK[0]))
            kz.append(z0 + 0.2 - 0.55 * u)
        fc_doldur(kapi, "location", 2, kz)

        # Top
        bpy.ops.mesh.primitive_uv_sphere_add(radius=RT, segments=40, ring_count=20)
        top = bpy.context.active_object
        top.name = f"Top_{ad}"
        bpy.ops.object.shade_smooth()
        top.data.materials.append(malzeme_top(f"Top_{ad}", renk))
        kareler = veri[ad][0]
        top.keyframe_insert("location", frame=1)
        top.keyframe_insert("rotation_euler", frame=1)
        top.keyframe_insert("scale", frame=1)
        fc_doldur(top, "location", 0, [p[0] for p in kareler])
        fc_doldur(top, "location", 1, [-0.02] * len(kareler))
        fc_doldur(top, "location", 2, [p[1] for p in kareler])
        fc_doldur(top, "rotation_euler", 1, [p[2] for p in kareler])
        for j in range(3):
            fc_doldur(top, "scale", j, [p[3] for p in kareler])

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 56
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -16.0, 5.0)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.0, 4.4)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    isik = bpy.data.lights.new("Anahtar", "AREA")
    isik.energy = 3200
    isik.size = 8
    io = bpy.data.objects.new("Anahtar", isik)
    io.location = (-4.0, -8.0, 9.0)
    io.rotation_euler = (math.radians(50), math.radians(-25), 0)
    sc.collection.objects.link(io)
    dolgu = bpy.data.lights.new("Dolgu", "AREA")
    dolgu.energy = 900
    dolgu.size = 8
    do = bpy.data.objects.new("Dolgu", dolgu)
    do.location = (5.0, -7.0, 2.0)
    do.rotation_euler = (math.radians(75), math.radians(30), 0)
    sc.collection.objects.link(do)
    return sc


def olaylar(veri):
    o = [{"kare": round(T_KAPI * FPS), "tur": "firlat"}]
    perde = {"Kirmizi": 523.25, "Sari": 783.99, "Mavi": 659.25, "Yesil": 587.33}
    for ad, _, n, r, sira in TOPLAR:
        ornek, tb = simule(n, r)
        h = H / n
        L = math.hypot(W, h)
        for i in range(1, n):   # dönüşler
            t = next(tt for tt, s, _ in ornek if s >= i * L)
            o.append({"kare": round((T_KAPI + t) * FPS) % KARE, "tur": "nota", "nota": perde[ad] * 2,
                      "uzunluk": 0.05})
    sirali = sorted(veri, key=lambda a: veri[a][1])
    for i, ad in enumerate(sirali):
        k = round(veri[ad][1] * FPS)
        if i == 0:
            o.append({"kare": k, "tur": "final"})
        else:
            o.append({"kare": k, "tur": "nota", "nota": [0, 880.0, 783.99, 659.25][i], "uzunluk": 0.3})
    o.append({"kare": round(T_BELIR[0] * FPS), "tur": "zip", "nota": 523.25})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/zigzag")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.75)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    veri = hesapla()
    for ad in sorted(veri, key=lambda a: veri[a][1]):
        print(f"  {ad}: bitiş {veri[ad][1]:.3f} sn (kare {veri[ad][1] * FPS:.1f})")
    for ad, kar in veri.items():
        a0, a1 = kar[0][0], kar[0][KARE]
        assert max(abs(a0[i] - a1[i]) for i in (0, 1, 3)) < 1e-6, ad   # döngü kontrolü

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek, veri)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar(veri)}, f)
    if a.render_yok:
        return
    kareler = range(1, KARE + 1)
    if a.kareler:
        kareler = [int(k) for k in a.kareler.split(",")]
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
