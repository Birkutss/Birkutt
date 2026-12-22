"""
3D Shorts #21: "Şeker Küre" (hipnotik, yoğun) - 320 parlak şeker bilye dikey bir kum saati girdabında
iç içe farklı hızlarda döner (renkler karışık). Sonra alttan üste, halka halka "tık tık" yerine oturup
gökkuşağı renkli kusursuz bir küre olur. Küre son 0,35 sn'de tamamlanır (KALITE §11: doruk sonda,
kısa); döngü başında küre patlar ve bilyeler yeniden girdaba savrulur. İlk kare = son kare.

Döngü kurgusu: u_i(t) her bilyenin küre(0) / girdap(1) karışımı; u_i(0) = u_i(SURE) = 0 ve küre tam
bir tur/SURE hızla döner, yani t = SURE'de her şey t = 0'daki haline döner.

Zamanlama (8 sn):
  0,00-0,10  küre (tamam)          0,10-1,40  patlama, bilyeler girdaba savrulur
  1,40-5,90  girdap (yoğun hareket) 5,90-7,65  alttan üste oturma (yükselen arpej)
  7,65       son bilye, küre tamam (parıltı + akor)  7,65-8,00 küre

Kullanım:
    python3 -c "import bpy" && python3 blender3d/seker_kure.py --cikti cikti/seker_kure --onizleme --kareler 1,40,120,200,226,236
    python3 blender3d/seker_kure.py --cikti cikti/seker_kure --carpan 0.75 --ornek 20     (CPU)
    blender --background --python blender3d/seker_kure.py -- --cikti cikti/seker_kure --carpan 1.0 --ornek 128  (GPU)
    python3 blender3d/montaj.py cikti/seker_kure --video videolar/3d-21-seker-kure.mp4 --yazi "WAIT FOR THE\\nPERFECT SPHERE"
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

FPS = 30
SURE = 8.0
KARE = int(FPS * SURE)

N = 320
R_BILYE = 0.11
R_KURE = 1.5
OMEGA = 2 * math.pi / SURE        # kürenin dönüşü: döngüde tam bir tur

T_PATLA0, T_PATLA1 = 0.10, 1.40   # patlama
T_OTUR0, T_TAMAM = 5.90, 7.65     # ilk ve son bilyenin oturuşu
GECIS = 0.85                      # bir bilyenin girdaptan küreye uçuşu

H_GIRDAP = 3.1                    # girdap yarı yüksekliği

RENKLER = [  # üstten alta gökkuşağı (şeker tonları)
    (1.0, 0.05, 0.12),
    (1.0, 0.35, 0.02),
    (1.0, 0.75, 0.02),
    (0.35, 0.9, 0.08),
    (0.02, 0.75, 0.55),
    (0.05, 0.45, 1.0),
    (0.35, 0.15, 1.0),
    (0.9, 0.1, 0.75),
]
NOTALAR = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5]  # alttan üste pentatonik


def yumusak(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def geri_cik(u, s=1.6):
    """easeOutBack: hedefi azıcık aşıp yerine oturur (tık hissi)."""
    u = min(1.0, max(0.0, u)) - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


# ----------------------------------------------------------------- yerleşim
def fibonacci():
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(N):
        z = 1 - 2 * (i + 0.5) / N          # i=0 en üst
        r = math.sqrt(1 - z * z)
        out.append((r * math.cos(ga * i), r * math.sin(ga * i), z))
    return out


KURE = fibonacci()
RNG = random.Random(21)
_h = [-H_GIRDAP + 2 * H_GIRDAP * (j + 0.5) / N for j in range(N)]
RNG.shuffle(_h)                       # girdapta yükseklik karışık: renkler karışık görünür
GIRDAP_H = _h
GIRDAP_FAZ = [RNG.uniform(0, 2 * math.pi) for _ in range(N)]


def bant(i):
    return min(len(RENKLER) - 1, int(i * len(RENKLER) / N))


def oturus(i):
    """Alttan üste: en alttaki (i = N-1) ilk oturur, en üstteki (i = 0) T_TAMAM'da."""
    return T_OTUR0 + (T_TAMAM - T_OTUR0) * (N - 1 - i) / (N - 1)


def kalkis(i):
    """Patlama: üstten başlayarak dalga halinde."""
    return T_PATLA0 + 0.35 * i / (N - 1)


def kure_poz(i, t):
    x, y, z = KURE[i]
    a = OMEGA * t
    c, s = math.cos(a), math.sin(a)
    return (R_KURE * (c * x - s * y), R_KURE * (s * x + c * y), R_KURE * z)


def girdap_poz(i, t):
    h = GIRDAP_H[i]
    rho = 0.55 + 0.42 * abs(h) ** 1.15
    w = 3.2 / (0.55 + 0.75 * abs(h))         # iç (dar) kısım daha hızlı döner
    a = GIRDAP_FAZ[i] + w * t
    return (rho * math.cos(a), rho * math.sin(a), h + 0.06 * math.sin(2.3 * t + GIRDAP_FAZ[i]))


def karisim(i, t):
    """0 = küre, 1 = girdap; uçuşta 'geri_cik' ile hedefe oturur."""
    t0 = kalkis(i)
    t2 = oturus(i)
    t1 = t2 - GECIS
    if t < t0 or t >= t2:
        return 0.0
    if t < t0 + 1.0:
        return yumusak((t - t0) / 1.0)
    if t < t1:
        return 1.0
    return 1.0 - geri_cik((t - t1) / GECIS)


def silindirik(p):
    x, y, z = p
    return math.hypot(x, y), math.atan2(y, x), z


def poz(i, t):
    u = karisim(i, t)
    k = kure_poz(i, t)
    if u == 0.0:
        return k
    g = girdap_poz(i, t)
    r1, a1, z1 = silindirik(k)
    r2, a2, z2 = silindirik(g)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    da += 2 * math.pi * (1 if da >= 0 else -1) * 0.5   # yolda ek yarım tur: girdap hissi
    r = r1 + (r2 - r1) * u
    a = a1 + da * u
    z = z1 + (z2 - z1) * u
    r += 0.5 * math.sin(math.pi * min(1.0, max(0.0, u)))   # dışa savrularak uç
    return (r * math.cos(a), r * math.sin(a), z)


def parilti(i, t):
    """Oturunca kısa parlama; küre tamamlanınca hepsi birlikte parlar (sönüş döngü başına taşar)."""
    p = 1.0
    for d in (t - oturus(i), t + SURE - oturus(i)):
        if 0 <= d < 1.5:
            p += 1.6 * math.exp(-d / 0.18)
    for d in (t - T_TAMAM, t + SURE - T_TAMAM):
        if 0 <= d < 1.5:
            p += 1.0 * math.exp(-d / 0.22)
    return p


# ----------------------------------------------------------------- Blender
def doldur(obj, yol, indeks, degerler):
    fc = [f for f in _fcurveler(obj) if f.data_path == yol and f.array_index == indeks][0]
    v = []
    for j, d in enumerate(degerler):
        v += [j, d]
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(degerler))
    fc.keyframe_points.foreach_set("co", v)
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
    fc.update()


def zamanlar():
    return [(j - 1) / FPS for j in range(KARE + 2)]   # kare 0 .. KARE+1 (hareket bulanıklığı için)


def seker(ad, renk):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    nd, l = m.node_tree.nodes, m.node_tree.links
    b = nd["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.03
    b.inputs["Emission Color"].default_value = (*renk, 1)
    info = nd.new("ShaderNodeObjectInfo")
    eks = nd.new("ShaderNodeMath")
    eks.operation = "SUBTRACT"
    eks.inputs[1].default_value = 1.0
    l.new(info.outputs["Alpha"], eks.inputs[0])
    c = nd.new("ShaderNodeMath")
    c.operation = "MULTIPLY"
    c.inputs[1].default_value = 1.0
    l.new(eks.outputs[0], c.inputs[0])
    l.new(c.outputs[0], b.inputs["Emission Strength"])
    m.cycles.emission_sampling = "NONE"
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
    sc.cycles.transmission_bounces = 1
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
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.02, 0.06, 1)
    sc.world = w

    # zemin: koyu parlak (yansımalar yoğunluğu ikiye katlar)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -H_GIRDAP - 0.45))
    zemin = bpy.context.active_object
    zm = bpy.data.materials.new("Zemin")
    zm.use_nodes = True
    zb = zm.node_tree.nodes["Principled BSDF"]
    zb.inputs["Base Color"].default_value = (0.03, 0.025, 0.06, 1)
    zb.inputs["Roughness"].default_value = 0.12
    zemin.data.materials.append(zm)

    mats = [seker(f"Seker{k}", c) for k, c in enumerate(RENKLER)]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R_BILYE, segments=32, ring_count=16, location=(0, 0, -100))
    kure = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    me = kure.data
    bpy.data.objects.remove(kure)

    TT = zamanlar()
    for i in range(N):
        o = bpy.data.objects.new(f"Bilye{i}", me)
        sc.collection.objects.link(o)
        if not o.data.materials:
            o.data.materials.append(None)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mats[bant(i)]
        o.color = (1, 1, 1, 1)
        o.keyframe_insert("location", frame=1)
        o.keyframe_insert("color", frame=1)
        ps = [poz(i, t) for t in TT]
        for j in range(3):
            doldur(o, "location", j, [p[j] for p in ps])
        doldur(o, "color", 3, [parilti(i, t) for t in TT])

    for ad, en, boy, konum, rot, renk in [
        ("Anahtar", 900, 4.0, (-4.5, -6.0, 5.0), (60, 0, -35), (1.0, 0.94, 0.88)),
        ("Dolgu", 350, 5.0, (5.5, -4.0, 1.0), (80, 0, 55), (0.85, 0.9, 1.0)),
        ("Arka", 700, 3.0, (0.0, 6.0, 5.0), (-50, 0, 180), (0.8, 0.75, 1.0)),
        ("Ust", 300, 3.0, (0.0, 0.0, 7.0), (0, 0, 0), (1.0, 1.0, 1.0)),
    ]:
        li = bpy.data.lights.new(ad, "AREA")
        li.energy, li.size, li.color = en, boy, renk
        lo = bpy.data.objects.new(ad, li)
        lo.location = konum
        lo.rotation_euler = tuple(math.radians(v) for v in rot)
        lo.visible_camera = False
        sc.collection.objects.link(lo)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 50
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = (0, -10.6, 1.6)
    co.rotation_euler = (math.radians(81.5), 0, 0)
    return sc


# ----------------------------------------------------------------- ses
def olaylar():
    k = lambda t: round((t % SURE) * FPS) % KARE  # noqa: E731
    out = []
    for i in range(N):
        if i % 2 == 0 or i == 0:   # 160 tık: yoğun ama çamurlaşmayan
            out.append({"kare": k(oturus(i)), "tur": "cam_tik", "nota": NOTALAR[len(NOTALAR) - 1 - bant(i)] * 2,
                        "guc": 0.7})
    out.append({"kare": k(T_TAMAM), "tur": "final"})
    out.append({"kare": k(T_PATLA0 + 0.05), "tur": "firlat"})
    # girdap boyunca hafif müzik kutusu nabzı (ölü an olmasın)
    for j, t in enumerate([0.9 + 0.5 * n for n in range(10)]):
        out.append({"kare": k(t), "tur": "tik", "nota": NOTALAR[(j * 3) % len(NOTALAR)] * 2, "guc": 0.8})
    return sorted(out, key=lambda o: o["kare"])


# ----------------------------------------------------------------- denetim
def denetle():
    # döngü: her bilye t=0 ve t=SURE'de aynı yerde, küre halinde
    for i in range(N):
        a, b = poz(i, 0.0), poz(i, SURE)
        assert max(abs(x - y) for x, y in zip(a, b)) < 1e-9, (i, a, b)
        assert karisim(i, 0.0) == 0.0 and karisim(i, SURE - 0.34) == 0.0
        assert abs(parilti(i, 0.0) - parilti(i, SURE)) < 0.05, (i, parilti(i, 0.0), parilti(i, SURE))
    assert 0.3 <= SURE - T_TAMAM <= 0.6, "doruk son 0,3-0,6 sn'de"
    # girdap evresinde kadraj içinde mi (kabaca: |x| < 2.1, -3.6 < z < 3.6)
    for t in [2.0, 3.5, 5.0]:
        for i in range(N):
            x, y, z = poz(i, t)
            assert abs(x) < 2.3 and abs(z) < 3.6, (i, t, x, z)
    # bilyeler küre halinde birbirine girmesin
    pts = KURE
    dmin = min(math.dist(pts[a], pts[b]) for a in range(N) for b in range(a + 1, N)) * R_KURE
    assert dmin > 2 * R_BILYE, dmin
    ola = olaylar()
    kl = sorted({o["kare"] for o in ola})
    araliklar = [b - a for a, b in zip(kl, kl[1:])] + [kl[0] + KARE - kl[-1]]
    assert max(araliklar) <= FPS, araliklar
    print(f"  bilye {N}, küre min aralık {dmin:.3f}, olay {len(ola)}, en uzun sessizlik {max(araliklar)} kare")
    return ola


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/seker_kure")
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
