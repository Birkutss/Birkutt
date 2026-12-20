"""
3D Shorts: "Bilye Yarışı" (Which one wins?) - 4 renkli bilye, 4 şeritte yokuş aşağı yarışır.

8 saniyelik kusursuz döngü:
  0.0-0.8 sn  bilyeler yukarıdan başlangıç kapısına düşer
  1.2 sn      kapı açılır, yarış başlar
  ~5.7 sn     foto-finiş: lider son metrelerde değişir
  6-7 sn      kazanan şerit parlar, bilyeler pistin sonundan kadraj dışına düşer
  8.0 sn      boş pist = döngünün başı

Kullanım:
    python3 blender3d/bilye_yarisi.py --cikti cikti/bilye --onizleme --kareler 1,40,120,175
    python3 blender3d/bilye_yarisi.py --cikti cikti/bilye
    python3 blender3d/montaj.py cikti/bilye --video videolar/3d-05-bilye-yarisi.mp4 --baslangic 60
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
KARE = 240

R = 0.17
SERIT = 0.5
Y_KAPI = 7.0          # başlangıç kapısı (uzak)
Y_BITIS = -1.0        # bitiş çizgisi
Y_SON = -3.4          # pistin bittiği yer (yakın)
EGIM = 0.36           # z = EGIM * (y - Y_SON)
KAPI_KARE = 36
INIS_KARE = 22

T_BITIS = 172          # kazananın bitiş çizgisini geçtiği kare (yaklaşık)

# (ad, renk, nota Hz, ana ilerlemeye göre fark: (normalize zaman, metre) noktaları)
# Lider değişimleri: Mavi önde başlar, Sarı ortada atak yapar, Mavi geri alır,
# Pembe son metrelerde sondan gelip kılpayı kazanır.
BILYELER = [
    ("Mavi", (0.25, 0.55, 1.0), 523.25, [(0, 0), (0.25, 0.3), (0.5, 0.1), (0.75, 0.25), (1, 0.02), (1.4, 0)]),
    ("Pembe", (1.0, 0.38, 0.62), 659.25, [(0, 0), (0.25, -0.15), (0.5, -0.12), (0.75, 0.0), (1, 0.1), (1.4, 0.15)]),
    ("Nane", (0.3, 0.9, 0.7), 783.99, [(0, 0), (0.25, 0.0), (0.5, 0.05), (0.75, 0.18), (1, -0.12), (1.4, -0.15)]),
    ("Sari", (1.0, 0.8, 0.25), 587.33, [(0, 0), (0.25, 0.05), (0.5, 0.35), (0.75, 0.1), (1, -0.05), (1.4, -0.1)]),
]


def serit_x(i):
    return (i - 1.5) * SERIT


def yuzey_z(y):
    z = EGIM * (y - Y_SON)
    # orta bölümde dalgalı tümsekler
    if Y_BITIS + 0.8 < y < Y_KAPI - 1.5:
        a = min(1.0, (y - Y_BITIS - 0.8) / 1.0, (Y_KAPI - 1.5 - y) / 1.0)
        z += 0.09 * a * math.sin(2 * math.pi * (y - 1.0) / 1.4)
    return z


def interp(noktalar, x):
    for (x0, y0), (x1, y1) in zip(noktalar, noktalar[1:]):
        if x0 <= x <= x1:
            u = (x - x0) / (x1 - x0)
            u = 0.5 - 0.5 * math.cos(math.pi * u)
            return y0 + (y1 - y0) * u
    return noktalar[-1][1] if x > noktalar[-1][0] else noktalar[0][1]


def mesafeler():
    """Her bilyenin kapıdan itibaren aldığı yol (kare başına): ivmeli ana ilerleme + tasarlanmış fark."""
    D = Y_KAPI + 0.35 - Y_BITIS
    T = T_BITIS - KAPI_KARE
    sonuc = []
    for _, _, _, fark in BILYELER:
        yol = []
        for t in range(KARE + 1):
            if t <= KAPI_KARE:
                yol.append(0.0)
                continue
            tau = (t - KAPI_KARE) / T
            if tau <= 1:
                g = D * (0.35 * tau * tau + 0.65 * tau)
            else:
                g = D + D * 1.35 * (tau - 1)
            yol.append(g + interp(fark, tau) * min(1.0, tau * 4))
        sonuc.append(yol)
    return sonuc


YOL = mesafeler()
BITIS_MESAFE = Y_KAPI + 0.35 - Y_BITIS


def bitis_karesi(i):
    for t, d in enumerate(YOL[i]):
        if d >= BITIS_MESAFE:
            # alt-kare hassasiyet
            d0 = YOL[i][t - 1]
            return t - 1 + (BITIS_MESAFE - d0) / (d - d0)
    return None


def bilye_konum(i, t):
    x = serit_x(i)
    if t < INIS_KARE:
        # yukarıdan düşüş (kadraj dışından)
        s = t / INIS_KARE
        y = Y_KAPI + 0.35
        z0 = yuzey_z(y) + R
        return (x, y, z0 + 6.0 * (1 - s * s)), 0.0
    if t <= KAPI_KARE:
        y = Y_KAPI + 0.35
        dt = t - INIS_KARE
        zip_ = 0.18 * abs(math.sin(dt * 0.5)) * math.exp(-dt / 4)
        return (x, y, yuzey_z(y) + R + zip_), 0.0
    d = YOL[i][t]
    y = Y_KAPI + 0.35 - d
    if y >= Y_SON:
        return (x, y, yuzey_z(y) + R), d
    # pistin sonundan uçuş: yatay hız korunur, yerçekimi
    v = YOL[i][t] - YOL[i][t - 1]
    d_son = Y_KAPI + 0.35 - Y_SON
    t_son = next(k for k, dd in enumerate(YOL[i]) if dd >= d_son)
    dt = t - t_son
    return (x, y, yuzey_z(Y_SON) + R - EGIM * v * dt - 0.012 * dt * dt), d


def kamera_y(t):
    """Kameranın baktığı pist noktası: kapı -> paketi takip -> bitiş -> hızla kapıya dönüş."""
    y_bas = Y_KAPI + 0.1
    y_bit = Y_BITIS - 0.4
    ort = lambda k: Y_KAPI + 0.35 - sum(YOL[i][k] for i in range(4)) / 4 - 0.3
    if t <= KAPI_KARE:
        return y_bas
    if t <= 205:
        return max(y_bit, min(y_bas, ort(t)))
    if t <= 232:
        return y_bit + (y_bas - y_bit) * smooth(205, 232, t)
    return y_bas


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def malzeme(ad, renk, rough=0.25, coat=0.6, emis=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Emission Color"].default_value = (*renk, 1)
    b.inputs["Emission Strength"].default_value = emis
    return m


def kutu(ad, boyut, konum, mat, egik=True, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = ad
    o.scale = boyut
    o.location = konum
    if egik:
        o.rotation_euler = (math.atan(EGIM), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("Pah", "BEVEL")
        b.width = bevel
        b.segments = 3
    o.data.materials.append(mat)
    return o


def pist_mesh(ad, x0, x1, mat, kalinlik=0.25):
    """Şerit yüzeyi: tümsekleri takip eden ince plaka."""
    ys = [Y_SON + (Y_KAPI + 1.0 - Y_SON) * k / 160 for k in range(161)]
    vs, fs = [], []
    for y in ys:
        z = yuzey_z(y)
        vs += [(x0, y, z), (x1, y, z), (x0, y, z - kalinlik), (x1, y, z - kalinlik)]
    for k in range(len(ys) - 1):
        a, b = 4 * k, 4 * (k + 1)
        fs += [(a, a + 1, b + 1, b), (a + 2, b + 2, b + 3, a + 3),
               (a, b, b + 2, a + 2), (a + 1, a + 3, b + 3, b + 1)]
    n = 4 * (len(ys) - 1)
    fs += [(0, 2, 3, 1), (n, n + 1, n + 3, n + 2)]
    me = bpy.data.meshes.new(ad)
    me.from_pydata(vs, [], fs)
    me.update()
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return o


def ray(x, mat):
    """Şerit ayırıcı: yuvarlak kenarlı alçak duvar (pist eğrisini takip eder)."""
    o = pist_mesh(f"Ray_{x:.2f}", x - 0.025, x + 0.025, mat, kalinlik=0.0)
    # yukarı kaldır: üst yüzeyi duvar yap
    for v in o.data.vertices:
        if abs(v.co.z - yuzey_z(v.co.y)) < 1e-6 and v.index % 4 in (0, 1):
            v.co.z += 0.16
    b = o.modifiers.new("Pah", "BEVEL")
    b.width = 0.02
    b.segments = 3
    return o


def anim_degeri(hedef, yol, fn, indeks=None):
    """Bir özelliği her kare için doğrudan keyframe'le."""
    for t in range(KARE + 1):
        v = fn(t)
        if indeks is None:
            setattr(hedef, yol, v)
            hedef.keyframe_insert(yol, frame=t + 1)
        else:
            getattr(hedef, yol)[indeks] = v
            hedef.keyframe_insert(yol, index=indeks, frame=t + 1)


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
    sc.render.resolution_x = int(1080 * carpan)
    sc.render.resolution_y = int(1920 * carpan)
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"

    w = bpy.data.worlds.new("Dunya")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.62, 1.0, 1)
    bg.inputs[1].default_value = 0.75
    sc.world = w

    # zemin
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -1.6))
    zemin = bpy.context.active_object
    zemin.data.materials.append(malzeme("Zemin", (0.62, 0.58, 0.95), rough=0.8, coat=0.0))

    # şeritler: her bilyenin renginin açık tonu
    bitenler = sorted(range(4), key=bitis_karesi)
    kazanan = bitenler[0]
    t_kazan = bitis_karesi(kazanan)
    for i, (ad, renk, *_r) in enumerate(BILYELER):
        acik = tuple(0.3 + 0.7 * c for c in renk)
        m = malzeme(f"Serit_{ad}", acik, rough=0.5, coat=0.2)
        pist_mesh(f"Serit_{ad}", serit_x(i) - SERIT / 2, serit_x(i) + SERIT / 2, m)
        if i == kazanan:
            sok = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            for t in range(0, KARE + 1, 2):
                a = smooth(t_kazan, t_kazan + 6, t) * (1 - smooth(KARE - 30, KARE - 6, t))
                sok.default_value = 1.2 * a * (0.8 + 0.2 * math.cos((t - t_kazan) * 0.6))
                sok.keyframe_insert("default_value", frame=t + 1)
    ray_mat = malzeme("Ray", (1.0, 1.0, 1.0), rough=0.3, coat=0.5)
    for k in range(5):
        ray(serit_x(0) - SERIT / 2 + k * SERIT, ray_mat)

    # bitiş çizgisi: dama deseni (siyah-beyaz küçük kareler)
    siyah = malzeme("Siyah", (0.03, 0.03, 0.04), rough=0.4, coat=0.0)
    beyaz = malzeme("Beyaz", (1, 1, 1), rough=0.4, coat=0.0)
    n = 16
    for k in range(n):
        for s in range(2):
            x = serit_x(0) - SERIT / 2 + (k + 0.5) * (4 * SERIT / n)
            y = Y_BITIS + (s - 0.5) * (4 * SERIT / n)
            o = kutu(f"Dama_{k}_{s}", (4 * SERIT / n, 4 * SERIT / n, 0.01),
                     (x, y, yuzey_z(y) + 0.006), siyah if (k + s) % 2 else beyaz, bevel=0)
    # bitiş kemeri
    kemer_m = malzeme("Kemer", (1, 1, 1), rough=0.3, coat=0.4)
    zb = yuzey_z(Y_BITIS)
    for xs in (-1.12, 1.12):
        kutu("Direk", (0.08, 0.08, 1.3), (xs, Y_BITIS, zb + 0.65), kemer_m, egik=False)
    kutu("Kemer", (2.32, 0.1, 0.16), (0, Y_BITIS, zb + 1.3), kemer_m, egik=False)

    # başlangıç kapısı: bilyelerin önünde bir çubuk, açılınca aşağı iner
    kapi_m = malzeme("Kapi", (1.0, 0.95, 0.9), rough=0.3, coat=0.6)
    kapi = kutu("Kapi", (2.05, 0.06, 0.18), (0, Y_KAPI, yuzey_z(Y_KAPI) + 0.12), kapi_m, egik=False)
    z_ust = yuzey_z(Y_KAPI) + 0.12

    def kapi_z(t):
        if t < KAPI_KARE:
            return z_ust
        if t < KARE - 30:
            return z_ust - 0.3 * smooth(KAPI_KARE, KAPI_KARE + 4, t)
        return z_ust - 0.3 * (1 - smooth(KARE - 30, KARE - 20, t))
    anim_degeri(kapi, "location", kapi_z, indeks=2)

    # bilyeler
    for i, (ad, renk, *_r) in enumerate(BILYELER):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=48, ring_count=24)
        b = bpy.context.active_object
        b.name = f"Bilye_{ad}"
        bpy.ops.object.shade_smooth()
        m = bpy.data.materials.new(f"Bilye_{ad}")
        m.use_nodes = True
        nt = m.node_tree
        p = nt.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*renk, 1)
        p.inputs["Roughness"].default_value = 0.08
        p.inputs["Coat Weight"].default_value = 1.0
        # dönüşü göstermek için beyaz şerit (swirl)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMath")
        mr.operation = "ABSOLUTE"
        lt = nt.nodes.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        lt.inputs[1].default_value = 0.035
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*renk, 1)
        mix.inputs["B"].default_value = (1, 1, 1, 1)
        l = nt.links
        l.new(tc.outputs["Object"], sep.inputs[0])
        l.new(sep.outputs["X"], mr.inputs[0])
        l.new(mr.outputs[0], lt.inputs[0])
        l.new(lt.outputs[0], mix.inputs["Factor"])
        l.new(mix.outputs["Result"], p.inputs["Base Color"])
        b.data.materials.append(m)
        for t in range(KARE + 1):
            konum, d = bilye_konum(i, t)
            b.location = konum
            b.rotation_euler = (-d / R, 0, 0)
            b.keyframe_insert("location", frame=t + 1)
            b.keyframe_insert("rotation_euler", index=0, frame=t + 1)

    alan = bpy.data.lights.new("Anahtar", "AREA")
    alan.energy = 1200
    alan.size = 4
    alan.color = (1.0, 0.96, 0.92)
    ao = bpy.data.objects.new("Anahtar", alan)
    ao.location = (-3.5, -2, 8)
    ao.rotation_euler = (math.radians(20), math.radians(-25), 0)
    sc.collection.objects.link(ao)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 34
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = bpy.data.objects.new("Hedef", None)
    sc.collection.objects.link(hedef)
    c = co.constraints.new("TRACK_TO")
    c.target = hedef
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    for t in range(KARE + 1):
        ty = kamera_y(t)
        co.location = (0.15, ty - 3.4, yuzey_z(ty) + 2.3)
        hedef.location = (0, ty + 0.9, yuzey_z(ty) + 0.1)
        co.keyframe_insert("location", frame=t + 1)
        hedef.keyframe_insert("location", frame=t + 1)
    return sc


def olaylar():
    o = []
    for i, (_, _, nota, _) in enumerate(BILYELER):
        o.append({"kare": INIS_KARE, "tur": "zip", "nota": nota})
    o.append({"kare": KAPI_KARE, "tur": "firlat"})
    sira = sorted(range(4), key=bitis_karesi)
    o.append({"kare": round(bitis_karesi(sira[0])), "tur": "final"})
    for i in sira[1:]:
        o.append({"kare": round(bitis_karesi(i)), "tur": "nota", "nota": BILYELER[i][2], "uzunluk": 0.2})
    return o


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/bilye")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=20)
    p.add_argument("--carpan", type=float, default=0.5)
    p.add_argument("--blend")
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--kareler")
    p.add_argument("--rapor", action="store_true", help="sadece bitiş sırasını yaz")
    a = p.parse_args(gpu_ayar.argv())

    if a.rapor:
        for i in sorted(range(4), key=bitis_karesi):
            print(BILYELER[i][0], round(bitis_karesi(i), 2))
        for t in range(KAPI_KARE, KARE, 15):
            lider = max(range(4), key=lambda i: YOL[i][t])
            print(t, BILYELER[lider][0], [round(YOL[i][t], 2) for i in range(4)])
        return

    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 8 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": olaylar()}, f)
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
