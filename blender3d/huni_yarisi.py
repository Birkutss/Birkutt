"""
3D Shorts #9: "Huni Yarışı" (Hangisi kazanır? #2) - 4 top bir huninin içinde spiral çizerek döner,
merkezdeki delikten İLK düşen kazanır.

Kurgu: her top kendi rampasından huniye girer. Topların merkeze yaklaşma ilerlemesi
gecikme eğrileriyle tasarlandı: önce Kırmızı, sonra Mavi önde; son turda Yeşil atak yapar ve
Sarı'yı bir kılpayı geçer. Kazananın rengiyle delik halkası parlar.
Döngü: toplar delikten düşer, son saniyede rampaların başına yukarıdan geri düşer;
8. saniyedeki görüntü 0. saniyedekiyle aynıdır.

Kullanım:
    python3 blender3d/huni_yarisi.py --cikti cikti/huni --onizleme --kareler 1,40,120,200
    python3 blender3d/huni_yarisi.py --cikti cikti/huni
    python3 blender3d/montaj.py cikti/huni --video videolar/3d-09-huni-yarisi.mp4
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

# Huni yüzeyi: z(r) = -A / (r + B) + C
A, B = 2.2, 0.25
R0 = 3.0          # ağız yarıçapı
RH = 0.52         # delik yarıçapı
C = A / (R0 + B)  # ağızda z = 0
RT = 0.21          # top yarıçapı

KAPI_ACILIS = 0.4
RAMPA_UZ = 1.2
V_GIRIS = 2.5
RAMPA_SURE = 2 * RAMPA_UZ / V_GIRIS   # 0.96 sn
T_GIRIS = KAPI_ACILIS + RAMPA_SURE    # huniye giriş
D = 4.3                               # gecikmesiz toplam huni süresi
W = V_GIRIS * R0 ** 0.2               # açısal hız: w = W * r^-1.2
DUSUS = 0.45
DONUS_BAS = 7.15                      # yeni toplar gökten rampalara düşer
DONUS_SON = 7.6

TOPLAR = [  # ad, renk, giriş açısı, gecikme anahtarları (zaman, gecikme sn)
    ("Kirmizi", (1.0, 0.12, 0.22), math.radians(135),
     [(T_GIRIS, 0.0), (2.4, -0.18), (3.4, -0.26), (4.4, -0.02), (6.5, 0.12)]),
    ("Yesil", (0.1, 0.85, 0.35), math.radians(225),
     [(T_GIRIS, 0.0), (2.4, 0.12), (3.4, 0.04), (4.4, -0.12), (6.5, -0.32)]),
    ("Mavi", (0.1, 0.45, 1.0), math.radians(315),
     [(T_GIRIS, 0.0), (2.4, -0.02), (3.4, -0.32), (4.4, -0.16), (6.5, 0.02)]),
    ("Sari", (1.0, 0.78, 0.05), math.radians(45),
     [(T_GIRIS, 0.0), (2.4, 0.06), (3.4, 0.12), (4.4, -0.04), (6.5, -0.24)]),
]


TEMEL = [(0.0, 0.0), (SURE, 0.0)]


def z_yuzey(r):
    return -A / (r + B) + C


def egim(r):
    return A / (r + B) ** 2


def gecikme(anahtar, t):
    if t <= anahtar[0][0]:
        return anahtar[0][1]
    for (t0, l0), (t1, l1) in zip(anahtar, anahtar[1:]):
        if t <= t1:
            s = (t - t0) / (t1 - t0)
            s = (1 - math.cos(math.pi * s)) / 2
            return l0 + (l1 - l0) * s
    return anahtar[-1][1]


def ilerleme(anahtar, t):
    """0..1 (1 = deliğe ulaştı). Başta yavaş, sonra hızlanarak içe."""
    x = (t - T_GIRIS - gecikme(anahtar, t)) / D
    x = max(0.0, min(1.0, x))
    return x ** 1.35


def yaricap(p):
    return R0 * (RH / R0) ** p


def bitis_zamani(anahtar):
    t = T_GIRIS
    while ilerleme(anahtar, t) < 1.0:
        t += 0.0005
    return t


def rampa_noktasi(aci0, s):
    """s: 0 (rampa başı) .. 1 (huni ağzı). Teğet doğrultuda, hafif eğimli rampa."""
    gx, gy = R0 * math.cos(aci0), R0 * math.sin(aci0)
    tx, ty = -math.sin(aci0), math.cos(aci0)          # +açı yönü
    d = (1 - s) * RAMPA_UZ
    return (gx - tx * d + math.cos(aci0) * 0.02, gy - ty * d + math.sin(aci0) * 0.02,
            0.55 * (1 - s) + RT + 0.03)


def yuzey_noktasi(r, th):
    m = egim(r)
    nn = math.sqrt(1 + m * m)
    rr = r - (m / nn) * RT
    z = z_yuzey(r) + RT / nn
    return (rr * math.cos(th), rr * math.sin(th), z)


def yol_hesapla():
    """Her top için her karede konum; ayrıca bitiş zamanları."""
    sonuc = {}
    dt = 1.0 / (FPS * 20)
    for ad, renk, aci0, anahtar in TOPLAR:
        bitis = bitis_zamani(anahtar)
        konumlar = []
        th_kare = {}
        th, tt = aci0, T_GIRIS
        for k in range(KARE + 1):
            hedef_t = k / FPS
            if hedef_t < T_GIRIS:
                th_kare[k] = aci0
                continue
            while tt < hedef_t:
                h = min(dt, hedef_t - tt)
                # Ortak açısal hız: toplar hep 90° arayla döner (birbirine girmez),
                # yarış merkeze yaklaşma (yarıçap) ile okunur.
                if tt < bitis + DUSUS:
                    r = yaricap(ilerleme(TEMEL, tt)) if tt < T_GIRIS + D else RH
                    th += W * r ** -1.2 * h
                tt += h
            th_kare[k] = th
        for k in range(KARE + 1):
            t = k / FPS
            if t < KAPI_ACILIS:
                p = rampa_noktasi(aci0, 0.0)
            elif t < T_GIRIS:
                s = ((t - KAPI_ACILIS) / RAMPA_SURE) ** 2
                p = rampa_noktasi(aci0, s)
            elif t < bitis:
                r = yaricap(ilerleme(anahtar, t))
                p = yuzey_noktasi(r, th_kare.get(k, aci0))
            elif t < bitis + DUSUS:
                s = (t - bitis) / DUSUS
                r = RH * (1 - 0.6 * s)
                th = th_kare.get(k, aci0)
                z = yuzey_noktasi(RH, 0)[2] - 6 * s * s
                p = (r * math.cos(th), r * math.sin(th), z)
            elif t < DONUS_BAS:
                p = (0, -40, 45)   # kamera arkasında, görünmez
            elif t < DONUS_SON:
                s = (t - DONUS_BAS) / (DONUS_SON - DONUS_BAS)
                x, y, z = rampa_noktasi(aci0, 0.0)
                p = (x, y, z + 3.2 * (1 - s * s))
            else:
                # küçük sekme ve yerleşme
                s = (t - DONUS_SON) / (SURE - DONUS_SON)
                x, y, z = rampa_noktasi(aci0, 0.0)
                p = (x, y, z + 0.22 * abs(math.sin(math.pi * 2 * s)) * (1 - s))
            konumlar.append(p)
        sonuc[ad] = (konumlar, bitis)
    return sonuc


def malzeme(ad, renk, rough=0.3, coat=0.5, emis=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    if emis:
        b.inputs["Emission Color"].default_value = (*renk, 1)
        b.inputs["Emission Strength"].default_value = emis
    return m


def malzeme_huni():
    m = bpy.data.materials.new("Huni")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    dalga = n.new("ShaderNodeTexWave")
    dalga.wave_type = "RINGS"
    dalga.rings_direction = "SPHERICAL"
    dalga.inputs["Scale"].default_value = 1.6
    dalga.inputs["Distortion"].default_value = 0.0
    koord = n.new("ShaderNodeTexCoord")
    l.new(koord.outputs["Object"], dalga.inputs["Vector"])
    rampa = n.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].color = (1.0, 0.82, 0.92, 1)
    rampa.color_ramp.elements[1].color = (0.62, 0.52, 1.0, 1)
    rampa.color_ramp.elements[0].position = 0.45
    rampa.color_ramp.elements[1].position = 0.55
    l.new(dalga.outputs["Fac"], rampa.inputs["Fac"])
    l.new(rampa.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.6
    return m


def huni_mesh():
    halka, dilim = 90, 160
    vs, fs = [], []
    for i in range(halka + 1):
        u = i / halka
        r = RH * (R0 / RH) ** u   # merkeze doğru sık halka
        z = z_yuzey(r)
        for j in range(dilim):
            a = 2 * math.pi * j / dilim
            vs.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(halka):
        for j in range(dilim):
            a0 = i * dilim + j
            a1 = i * dilim + (j + 1) % dilim
            fs.append((a0, a1, a1 + dilim, a0 + dilim))
    me = bpy.data.meshes.new("Huni")
    me.from_pydata(vs, [], fs)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    return me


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


def sahne_kur(carpan, ornek, yollar):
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
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.16, 0.2, 0.42, 1)
    bg.inputs[1].default_value = 0.6
    sc.world = w

    zamanlar = [k / FPS for k in range(KARE + 1)]

    # Huni
    huni = bpy.data.objects.new("Huni", huni_mesh())
    sc.collection.objects.link(huni)
    huni.data.materials.append(malzeme_huni())
    kal = huni.modifiers.new("Kalinlik", "SOLIDIFY")
    kal.thickness = 0.06
    # Ağız halkası
    bpy.ops.mesh.primitive_torus_add(major_radius=R0 + 0.02, minor_radius=0.09, major_segments=160,
                                     minor_segments=16, location=(0, 0, 0.0))
    agiz = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    agiz.data.materials.append(malzeme("Agiz", (1.0, 0.6, 0.78), rough=0.25, coat=0.8))
    # Ayak / gövde: huniyi taşıyan kaide
    bpy.ops.mesh.primitive_cylinder_add(radius=3.3, depth=0.3, vertices=128, location=(0, 0, -4.3))
    kaide = bpy.context.active_object
    kaide.data.materials.append(malzeme("Kaide", (0.3, 0.32, 0.62), rough=0.5, coat=0.1))
    kaide.hide_render = True
    # Delik tüpü (içi koyu)
    zh = z_yuzey(RH)
    bpy.ops.mesh.primitive_cylinder_add(radius=RH + 0.01, depth=4.0, vertices=64, end_fill_type="NOTHING",
                                        location=(0, 0, zh - 2.0))
    tup = bpy.context.active_object
    # Delik halkası: kazananın rengiyle parlar
    bpy.ops.mesh.primitive_torus_add(major_radius=RH + 0.07, minor_radius=0.075, major_segments=64,
                                     minor_segments=12, location=(0, 0, zh + 0.07))
    dh = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("DelikHalka")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    info = n.new("ShaderNodeObjectInfo")
    carp = n.new("ShaderNodeMath")
    carp.operation = "MULTIPLY"
    carp.inputs[1].default_value = 14.0
    l.new(info.outputs["Color"], b.inputs["Base Color"])
    l.new(info.outputs["Color"], b.inputs["Emission Color"])
    l.new(info.outputs["Alpha"], carp.inputs[0])
    l.new(carp.outputs[0], b.inputs["Emission Strength"])
    dh.data.materials.append(m)
    mt = m.copy()
    mt.name = "TupIc"
    bt = mt.node_tree.nodes["Principled BSDF"]
    for lk in list(mt.node_tree.links):
        if lk.to_socket == bt.inputs["Base Color"]:
            mt.node_tree.links.remove(lk)
    bt.inputs["Base Color"].default_value = (0.04, 0.03, 0.08, 1)
    tup.data.materials.append(mt)

    kazanan = min(TOPLAR, key=lambda tp: yollar[tp[0]][1])
    t_kaz = yollar[kazanan[0]][1]
    dh.color = (*kazanan[1], 0)
    dh.keyframe_insert("color", frame=1)

    def kaz_parlama(T):
        if T < t_kaz:
            return 0.0
        if T < DONUS_BAS:
            return 0.55 + 0.45 * math.exp(-(T - t_kaz) / 0.4)
        return 0.55 * max(0.0, 1 - (T - DONUS_BAS) / 0.5)
    fc_doldur(dh, "color", 3, [kaz_parlama(T) for T in zamanlar])
    tup.color = (*kazanan[1], 0)
    tup.keyframe_insert("color", frame=1)
    fc_doldur(tup, "color", 3, [0.25 * kaz_parlama(T) for T in zamanlar])

    # Rampalar ve kapılar
    for ad, renk, aci0, _ in TOPLAR:
        p0 = rampa_noktasi(aci0, 0.0)
        p1 = rampa_noktasi(aci0, 1.0)
        orta = [(a + b) / 2 for a, b in zip(p0, p1)]
        uz = math.dist(p0, p1)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(orta[0], orta[1], orta[2] - RT - 0.06))
        r = bpy.context.active_object
        r.scale = (uz + 0.35, 0.42, 0.1)
        egim_ = math.atan2(p0[2] - p1[2], math.dist(p0[:2], p1[:2]))
        r.rotation_euler = (0, egim_, aci0 + math.pi / 2)
        bev = r.modifiers.new("Pah", "BEVEL")
        bev.width = 0.04
        bev.segments = 3
        r.data.materials.append(malzeme(f"Rampa_{ad}", tuple(0.55 + 0.45 * c for c in renk), rough=0.35))
        # yan korkuluklar
        for yan in (-1, 1):
            nx, ny = math.cos(aci0) * 0.2 * yan, math.sin(aci0) * 0.2 * yan
            bpy.ops.mesh.primitive_cube_add(size=1, location=(orta[0] + nx, orta[1] + ny, orta[2] - RT + 0.02))
            k = bpy.context.active_object
            k.scale = (uz + 0.35, 0.04, 0.14)
            k.rotation_euler = (0, egim_, aci0 + math.pi / 2)
            k.data.materials.append(r.data.materials[0])
        # kapı: önde, düşer
        tx, ty = -math.sin(aci0), math.cos(aci0)
        kx, ky, kz = p0[0] + tx * (RT + 0.06), p0[1] + ty * (RT + 0.06), p0[2]
        bpy.ops.mesh.primitive_cube_add(size=1, location=(kx, ky, kz))
        kapi = bpy.context.active_object
        kapi.scale = (0.05, 0.42, 0.36)
        kapi.rotation_euler = (0, 0, aci0 + math.pi / 2)
        kapi.data.materials.append(malzeme(f"Kapi_{ad}", (1.0, 1.0, 1.0), rough=0.3))
        kapi.keyframe_insert("location", index=2, frame=1)

        def kapi_z(T, kz=kz):
            if T < KAPI_ACILIS:
                return kz
            if T < KAPI_ACILIS + 0.15:
                return kz - 0.45 * (T - KAPI_ACILIS) / 0.15
            if T < 6.9:
                return kz - 0.45
            if T < 7.05:
                return kz - 0.45 + 0.45 * (T - 6.9) / 0.15
            return kz
        fc_doldur(kapi, "location", 2, [kapi_z(T) for T in zamanlar])

    # Toplar
    for ad, renk, aci0, _ in TOPLAR:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=RT, segments=48, ring_count=24)
        top = bpy.context.active_object
        top.name = ad
        bpy.ops.object.shade_smooth()
        top.data.materials.append(malzeme(ad, renk, rough=0.08, coat=1.0, emis=0.6))
        konumlar, _ = yollar[ad]
        top.keyframe_insert("location", frame=1)
        for i in range(3):
            fc_doldur(top, "location", i, [p[i] for p in konumlar])

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 22
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.0, -4.3, 7.6)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    hedef.location = (0.0, 0.3, -1.1)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"

    isik = bpy.data.lights.new("Anahtar", "AREA")
    isik.energy = 900
    isik.size = 6
    io = bpy.data.objects.new("Anahtar", isik)
    io.location = (-3.5, -3.0, 6.5)
    io.rotation_euler = (math.radians(35), math.radians(-25), 0)
    sc.collection.objects.link(io)
    ust = bpy.data.lights.new("Ust", "SUN")
    ust.energy = 1.4
    ust.angle = math.radians(20)
    uo = bpy.data.objects.new("Ust", ust)
    uo.rotation_euler = (math.radians(15), math.radians(-10), 0)
    sc.collection.objects.link(uo)
    return sc


def olaylar(yollar):
    o = [{"kare": round(KAPI_ACILIS * FPS), "tur": "firlat"}]
    sirali = sorted(TOPLAR, key=lambda tp: yollar[tp[0]][1])
    perdeler = [1046.5, 880.0, 783.99, 659.25]
    for i, tp in enumerate(sirali):
        k = round(yollar[tp[0]][1] * FPS)
        if i == 0:
            o.append({"kare": k, "tur": "final"})
        else:
            o.append({"kare": k, "tur": "nota", "nota": perdeler[i], "uzunluk": 0.3})
    for tp in TOPLAR:
        o.append({"kare": round(T_GIRIS * FPS), "tur": "zip", "nota": 523.25})
    o.append({"kare": round(DONUS_SON * FPS), "tur": "jole", "nota": 330.0})
    return o


def kontrol(yollar):
    """Topların birbirinin içine girip girmediği ve sıralama."""
    adlar = [tp[0] for tp in TOPLAR]
    en_az = 9.0
    for k in range(KARE + 1):
        for i in range(4):
            for j in range(i + 1, 4):
                a = yollar[adlar[i]][0][k]
                b = yollar[adlar[j]][0][k]
                if a[2] > 30 or b[2] > 30:
                    continue
                en_az = min(en_az, math.dist(a, b))
    print("en yakın iki top arası:", round(en_az, 3), "(çap", 2 * RT, ")")
    for ad in sorted(adlar, key=lambda a: yollar[a][1]):
        print(f"  {ad}: deliğe {yollar[ad][1]:.3f} sn (kare {yollar[ad][1] * FPS:.1f})")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/huni")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.5)
    p.add_argument("--blend")
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    yollar = yol_hesapla()
    kontrol(yollar)
    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek, yollar)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar(yollar)}, f)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.render_yok:
        return
    kareler = range(1, KARE + 1)
    if a.kareler:
        if "-" in a.kareler:
            b, s = a.kareler.split("-")
            kareler = range(int(b), int(s) + 1)
        else:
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
