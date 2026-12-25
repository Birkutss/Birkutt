"""
3D Shorts #24: "Diyafram" (Sığacak mı? #6) - üst üste beş metal diyafram (8 kanatlı, fotoğraf makinesi
gibi). Parlak bilye en üsttekine düşer; her diyafram açılınca bir alttakine iner (ritmik tık-tık).
Dördüncüde bekler, ama en alttaki diyafram çoktan kapanmaya başlamıştır. Bilye bırakılır ve kapanan
deliğe kıl payı sığar; kanatlar arkasından şak diye kapanır (doruk 7,62 sn, KALITE §11). İlk kare =
son kare: diyaframlar başa döner, yeni bilye yukarıdan girer.

Zamanlama (8 sn): iniş 1: 0,50 · aç 1: 1,90 · iniş 2: 2,40 · aç 2: 3,40 · iniş 3: 3,90 · aç 3: 4,90 ·
iniş 4: 5,40 · alt diyafram 6,00'da kapanmaya başlar · aç 4: 7,10 · geçiş 7,62 · alt kapanır 7,85

Kullanım:
    python3 blender3d/diyafram.py --cikti cikti/diyafram --onizleme --kareler 1,16,60,175,215,227,232
    python3 blender3d/diyafram.py --cikti cikti/diyafram --carpan 0.75 --ornek 20     (CPU)
    python3 blender3d/montaj.py cikti/diyafram --video videolar/3d-24-diyafram.mp4 --yazi "WILL IT MAKE IT?"
"""
import argparse
import json
import math
import os
import sys

import bpy
import bmesh  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from seker_kure import doldur, zamanlar  # noqa: E402

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

RB = 0.27                 # bilye yarıçapı
R_ACIK = 0.40             # açık diyafram deliği
R_DIS = 0.78              # kanatların dış yarıçapı
KAL = 0.05                # kanat kalınlığı
ARA = 1.05
ZD = [2.1 - j * ARA for j in range(5)]      # diyafram yükseklikleri (üst yüzey)
G = 12.0
Z_GIRIS = 5.0

# her diyaframın (açılma başlangıcı, açık kalma, kapanma) zamanları
T_INIS = [0.55, 2.40, 3.90, 5.40]
T_AC = [1.90, 3.40, 4.90, 7.10]
AC_SURE = 0.12            # açılma (hızlı, şak)
KAPA_SURE = 0.30
ALT_AC0, ALT_AC1 = 0.8, 1.3     # en alttaki diyafram bilye üstteyken açılır
ALT_KAPA0, ALT_KAPA1 = 6.0, 7.85
KIL = (RB + 0.025) / R_ACIK     # geçiş anındaki açıklık oranı


def yumusak(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def dusus(z0, z1):
    return math.sqrt(2 * (z0 - z1) / G)


def acik_oran(j, t):
    """Diyafram j'nin açıklık oranı (0 kapalı, 1 = R_ACIK)."""
    if j < 4:
        a = T_AC[j]
        b = a + AC_SURE + dusus(ZD[j] + RB, ZD[j] - RB) + 0.18   # bilye geçince kapanmaya başlar
        if t < a:
            return 0.0
        if t < a + AC_SURE:
            return yumusak((t - a) / AC_SURE)
        if t < b:
            return 1.0
        return 1.0 - yumusak((t - b) / KAPA_SURE)
    if t < ALT_AC0:
        return 0.0
    if t < ALT_AC1:
        return yumusak((t - ALT_AC0) / (ALT_AC1 - ALT_AC0))
    if t < ALT_KAPA0:
        return 1.0
    if t < T_GECIS:             # bekleyişte yavaş yavaş daralır, geçişte bilyeden kıl payı geniş
        return 1.0 - (1.0 - KIL) * ((t - ALT_KAPA0) / (T_GECIS - ALT_KAPA0)) ** 1.3
    return KIL * (1.0 - yumusak((t - T_GECIS) / (ALT_KAPA1 - T_GECIS)))   # arkasından şak diye kapanır


def delik(j, t):
    return R_ACIK * acik_oran(j, t)


def birakis(j):
    """Bilyenin diyafram j'den düşmeye başladığı an (delik bilye çapını geçtiğinde)."""
    return T_AC[j] + AC_SURE * 0.55


def bilye_z(t):
    """Bilyenin merkez yüksekliği; t'nin döngü dışı değerleri için de tanımlı (hareket bulanıklığı)."""
    if t < T_INIS[0]:
        z1 = ZD[0] + RB
        d = T_INIS[0] - t
        return z1 + 0.5 * G * d * d          # yukarıdan düşerek gelir (t<0'da daha yukarıda)
    for j in range(4):
        z_dur = ZD[j] + RB
        t_b = birakis(j)
        if t < t_b:
            d = t - T_INIS[j]
            return z_dur + 0.06 * math.exp(-d / 0.06) * abs(math.sin(d * 30))   # küçük sekme
        z_sonraki = ZD[j + 1] + RB if j < 3 else -20.0
        d = t - t_b
        z = z_dur - 0.5 * G * d * d
        if j < 3:
            t_in = T_INIS[j + 1]
            if t < t_in:
                return z
            continue
        return z
    return -20.0


for _j in range(3):
    T_INIS[_j + 1] = birakis(_j) + dusus(ZD[_j] + RB, ZD[_j + 1] + RB)


def gecis_ani():
    """Bilye merkezinin alt diyaframın düzleminden geçtiği an."""
    z_dur = ZD[3] + RB
    return birakis(3) + dusus(z_dur, ZD[4] - KAL / 2)


T_GECIS = gecis_ani()


# ----------------------------------------------------------------- Blender
def kanat_mesh(ad, k):
    """8 kanatlı diyaframın k. kanadı: halka dilimi; şekil anahtarı 'Acik' iç kenarı R_ACIK'a taşır."""
    me = bpy.data.meshes.new(ad)
    bm = bmesh.new()
    n = 8
    bosluk = math.radians(1.2)
    a0 = k * 2 * math.pi / n + bosluk / 2
    a1 = (k + 1) * 2 * math.pi / n - bosluk / 2
    adim = 8
    ic_alt, ic_ust, dis_alt, dis_ust = [], [], [], []
    for s in range(adim + 1):
        a = a0 + (a1 - a0) * s / adim
        c, si = math.cos(a), math.sin(a)
        ic_alt.append(bm.verts.new((0.004 * c, 0.004 * si, -KAL / 2)))
        ic_ust.append(bm.verts.new((0.004 * c, 0.004 * si, KAL / 2)))
        dis_alt.append(bm.verts.new((R_DIS * c, R_DIS * si, -KAL / 2)))
        dis_ust.append(bm.verts.new((R_DIS * c, R_DIS * si, KAL / 2)))
    for s in range(adim):
        bm.faces.new([ic_ust[s], dis_ust[s], dis_ust[s + 1], ic_ust[s + 1]])
        bm.faces.new([ic_alt[s + 1], dis_alt[s + 1], dis_alt[s], ic_alt[s]])
        bm.faces.new([ic_alt[s], ic_alt[s + 1], ic_ust[s + 1], ic_ust[s]])
        bm.faces.new([dis_alt[s + 1], dis_alt[s], dis_ust[s], dis_ust[s + 1]])
    bm.faces.new([ic_alt[0], ic_ust[0], dis_ust[0], dis_alt[0]])
    bm.faces.new([ic_alt[-1], dis_alt[-1], dis_ust[-1], ic_ust[-1]])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    o.shape_key_add(name="Basis")
    sk = o.shape_key_add(name="Acik")
    for v in sk.data:
        x, y, z = v.co
        r = math.hypot(x, y)
        if r < 0.01:
            a = math.atan2(y, x)
            v.co = (R_ACIK * math.cos(a), R_ACIK * math.sin(a), z)
    return o


def malz(ad, renk, metal=1.0, puruz=0.25, coat=0.0):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = puruz
    b.inputs["Coat Weight"].default_value = coat
    return m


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
    sc.cycles.glossy_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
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
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.06, 0.03, 0.16, 1)
    sc.world = w

    renkler = [(1.0, 0.03, 0.10), (1.0, 0.26, 0.01), (0.02, 0.75, 0.16), (0.01, 0.30, 1.0), (1.0, 0.62, 0.01)]
    kasa = malz("Kasa", (0.05, 0.05, 0.07), 0.0, 0.35, 1.0)
    TT = zamanlar()
    for j, z in enumerate(ZD):
        km = malz(f"Kanat{j}", renkler[j], 0.1, 0.3, 0.6)
        km2 = malz(f"KanatKoyu{j}", tuple(0.6 * c for c in renkler[j]), 0.1, 0.36, 0.6)
        piv = bpy.data.objects.new(f"Diyafram{j}", None)
        sc.collection.objects.link(piv)
        piv.location = (0, 0, z - KAL / 2)
        for k in range(8):
            o = kanat_mesh(f"Kanat{j}_{k}", k)
            o.data.materials.append(km if k % 2 == 0 else km2)
            o.parent = piv
            o.location = (0, 0, 0.004 * (k % 2))
            key = o.data.shape_keys
            kb = key.key_blocks["Acik"]
            kb.slider_max = 1.0
            kb.keyframe_insert("value", frame=1)
            doldur(key, 'key_blocks["Acik"].value', 0, [acik_oran(j, t % SURE) for t in TT])
        # diyafram kapanırken hafifçe döner (mekanik his)
        piv.keyframe_insert("rotation_euler", frame=1)
        doldur(piv, "rotation_euler", 2, [math.radians(25) * (1 - acik_oran(j, t % SURE)) for t in TT])
        # kasa halkası
        bpy.ops.mesh.primitive_cylinder_add(radius=R_DIS + 0.1, depth=0.16, vertices=64, location=(0, 0, z - KAL / 2))
        h = bpy.context.active_object
        bpy.ops.mesh.primitive_cylinder_add(radius=R_DIS - 0.02, depth=0.3, vertices=64, location=(0, 0, z - KAL / 2))
        ic = bpy.context.active_object
        mod = h.modifiers.new("Oyuk", "BOOLEAN")
        mod.object = ic
        mod.operation = "DIFFERENCE"
        bpy.context.view_layer.objects.active = h
        bpy.ops.object.modifier_apply(modifier="Oyuk")
        bpy.data.objects.remove(ic)
        h.data.materials.append(kasa)
        bpy.ops.object.shade_smooth()

    # bilye
    bpy.ops.mesh.primitive_uv_sphere_add(radius=RB, segments=48, ring_count=24, location=(0, 0, 5))
    b = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    inci = malz("Inci", (1.0, 0.95, 0.88), 0.0, 0.12, 1.0)     # parlak inci: koyu zeminde de okunur
    pb = inci.node_tree.nodes["Principled BSDF"]
    pb.inputs["Emission Color"].default_value = (1.0, 0.85, 0.65, 1)
    pb.inputs["Emission Strength"].default_value = 0.35
    b.data.materials.append(inci)
    b.keyframe_insert("location", frame=1)
    doldur(b, "location", 2, [bilye_z(t) for t in TT])   # döngü sarması yok: kare dışı konumlar kadraj dışında

    for ad, en, boy, konum, rot, renk in [
        ("Anahtar", 1300, 4.0, (-4.0, -5.0, 5.0), (55, 0, -38), (1.0, 0.94, 0.88)),
        ("Dolgu", 500, 5.0, (5.0, -4.0, 0.0), (85, 0, 50), (0.85, 0.9, 1.0)),
        ("Arka", 600, 4.0, (0.0, 5.0, 3.0), (-60, 0, 180), (0.7, 0.75, 1.0)),
        ("Alt", 200, 4.0, (0.0, -2.0, -5.0), (160, 0, 0), (1.0, 0.85, 0.75)),
    ]:
        li = bpy.data.lights.new(ad, "AREA")
        li.energy, li.size, li.color = en, boy, renk
        lo = bpy.data.objects.new(ad, li)
        lo.location = konum
        lo.rotation_euler = tuple(math.radians(v) for v in rot)
        lo.visible_camera = False
        sc.collection.objects.link(lo)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 55               # üstte tek satır yazıya boşluk kalır
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    hedef = (0.0, 0.0, ZD[2] + 0.15)
    co.location = (0.0, -8.8, hedef[2] + 3.6)
    dd = [hedef[k] - co.location[k] for k in range(3)]
    co.rotation_euler = (math.atan2(math.hypot(dd[0], dd[1]), -dd[2]), 0, 0)
    return sc


# ----------------------------------------------------------------- ses
def olaylar():
    k = lambda t: round((t % SURE) * FPS) % KARE  # noqa: E731
    notalar = [392.0, 440.0, 523.25, 587.33]
    out = []
    for j in range(4):
        out.append({"kare": k(T_INIS[j]), "tur": "kutu", "nota": notalar[j], "uzunluk": 0.3})
        out.append({"kare": k(T_AC[j]), "tur": "tik", "nota": 1568.0, "guc": 1.0})
        kapa = T_AC[j] + AC_SURE + dusus(ZD[j] + RB, ZD[j] - RB) + 0.18 + KAPA_SURE
        out.append({"kare": k(kapa), "tur": "tik", "nota": 1046.5, "guc": 0.6})
    out.append({"kare": k(ALT_AC1), "tur": "tik", "nota": 1318.5, "guc": 0.6})
    # alt diyafram kapanırken hızlanan tikler (gerilim)
    t, ara = ALT_KAPA0, 0.32
    while t < T_GECIS - 0.08:
        out.append({"kare": k(t), "tur": "tik", "nota": 2093.0, "guc": 0.5})
        t += ara
        ara = max(0.09, ara * 0.82)
    out.append({"kare": k(T_GECIS), "tur": "final"})
    out.append({"kare": k(ALT_KAPA1), "tur": "bonk"})
    return sorted(out, key=lambda o: o["kare"])


# ----------------------------------------------------------------- denetim
def denetle():
    for j in range(5):
        assert abs(acik_oran(j, 0.0) - acik_oran(j, SURE)) < 1e-9, j
    # bilye her duraktan, delik bilye çapını geçtiğinde düşer
    for j in range(4):
        assert delik(j, birakis(j)) < RB * 1.3
        # geçerken delik bilyeden geniş
        tm = birakis(j) + dusus(ZD[j] + RB, ZD[j] - KAL / 2)
        assert delik(j, tm) > RB + 0.02, (j, delik(j, tm))
    # alt diyafram: geçişte delik bilyeden kıl payı geniş, sonra kapanır
    dg = delik(4, T_GECIS)
    assert RB + 0.005 < dg < RB + 0.06, (T_GECIS, dg)
    assert 0.3 <= SURE - T_GECIS <= 0.6, T_GECIS
    # sıradaki duraklara inişler tutarlı
    for j in range(3):
        t_in = birakis(j) + dusus(ZD[j] + RB, ZD[j + 1] + RB)
        assert abs(t_in - T_INIS[j + 1]) < 0.06, (j, t_in, T_INIS[j + 1])
    # döngü: bilye t=0'da kadrajın üstünde, t=SURE'de altında
    assert bilye_z(0.0) > 4.0 and bilye_z(SURE) < -4.5, (bilye_z(0.0), bilye_z(SURE))
    ola = olaylar()
    kl = sorted({o["kare"] for o in ola})
    araliklar = [b - a for a, b in zip(kl, kl[1:])] + [kl[0] + KARE - kl[-1]]
    assert max(araliklar) <= FPS, araliklar
    print(f"  geçiş {T_GECIS:.2f} sn, delik {dg:.3f} (bilye {RB}), olay {len(ola)}, en uzun sessizlik {max(araliklar)}")
    return ola


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/diyafram")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=128)
    p.add_argument("--carpan", type=float, default=1.0)
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())
    ola = denetle()
    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 12 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": ola}, f)
    kareler = range(1, KARE + 1)
    if a.kareler:
        kareler = [int(x) for x in a.kareler.split(",")]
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
