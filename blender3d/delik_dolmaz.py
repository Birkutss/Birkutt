"""
3D Shorts #19: "Hiç Dolmayan Delik" (Boşluk serisi #2, hipnotik) - elips biçimli petek tahtada
200 hücre ve ortada bir delik. Parlak cam bilyeler dıştan içe, halka halka ve spiral süpürerek
hücrelere oturur (her halka başka renk: tahta gökkuşağı elipslerle dolar). Her oturuş kısa bir cam
tıkı. Son bilye merkezdeki boş hücreye düşer ama hücre dolmaz: merkez, tahtanın içinden geçen bir
delik. Bilye delikten aşağı kaybolur, kamera da peşinden dalar ve bir alttaki aynı tahtaya iner;
o tahtada ilk bilyeler yağmaya yeni başlamıştır. İlk kare = son kare (sonsuz döngü).

Döngü kurgusu: tahtalar D aralıkla üst üste dizili (k = -1, 0, 1, 2). Tahta k'nın zamanı
τ = t - k·SURE; böylece t = SURE'de tahta 1'in durumu, t = 0'daki tahta 0'ın durumuyla aynıdır ve
kamera da tam D aşağıdadır. Her tahtanın kendi ışıkları bir üst tahtanın altında durur
(gölge/ışık düzeni her katta aynı).

Zamanlama (10 sn döngü): bilyeler -0,6..7,4 sn arası doğar (önceki turdan ilk karede düşen
bilyeler var), son bilye 8,15 sn'de merkezin üstünde belirir, 8,73 sn'de (%87) delikten geçer;
kamera 8,2-10,0 sn arasında dalar.

Kullanım (Blender içinden, GPU ile):
    blender --background --python blender3d/delik_dolmaz.py -- --cikti cikti/delik_dolmaz --onizleme --kareler 1,90,200,255,275,290
    blender --background --python blender3d/delik_dolmaz.py -- --cikti cikti/delik_dolmaz --carpan 1.0 --ornek 128
    python3 blender3d/montaj.py cikti/delik_dolmaz --video videolar/3d-19-delik-dolmaz.mp4
"""
import argparse
import json
import math
import os
import sys

import bpy
import bmesh  # noqa: E402  (bpy'den sonra yüklenmeli)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gpu_ayar  # noqa: E402
from dalga_topu import _fcurveler  # noqa: E402
from zigzag_yaris import malzeme, yumusak  # noqa: E402

FPS = 30
SURE = 10.0
KARE = int(FPS * SURE)

# Petek geometrisi
S = 0.31             # hücre (dış altıgen) çevrel yarıçapı: komşu hücreler bu sınırda birleşir
A_IC = 0.26          # cebin altıgen çevrel yarıçapı (iç yarıçap 0,225)
H_DUVAR = 0.18       # duvar yüksekliği (cebin derinliği)
T_TABAN = 0.15       # taban kalınlığı
R = 0.2              # bilye yarıçapı (delikten 0,025 payla geçer)
ELIPS = 1.8          # tahta y ekseninde bu kadar uzun (dikey kadrajı doldurur)
N_BILYE = 200

D = 16.0             # tahtalar arası düşey mesafe
G = 25.0             # bilyelerin yerçekimi (birimler büyük: hızlı ve tok düşüş)
Z_DOGUS = 3.5        # bilyenin doğduğu yükseklik (hücre tabanının üstünde)
E = 0.3              # sekme katsayısı
T_ILK, T_SON = -0.6, 7.4   # ilk ve son bilyenin doğuşu (tahta zamanı)

# Son bilye (merkeze düşen, delikten geçen)
Z_M0 = 4.0
V_LIMIT = 11.5       # delikten sonra sabit hız (izleyici takip edebilsin)
DELTA = 0.12         # t = SURE'de bilye bir alttaki deliğe bu kadar süre uzakta

# Kamera
LENS = 36
H_KAM = 13.6         # kameranın bakış noktasına uzaklığı (bekleme)
TETA0 = math.radians(30)
Y_HEDEF = -1.0       # bakış noktası tahta merkezinin biraz önünde (tahta kadrajda yukarıda)
D_MIN = 1.0          # dalıştan önce deliğin bu kadar üstünde dik bakış
T_DALIS = 8.2

RENKLER = [
    (1.0, 0.06, 0.1),    # kırmızı
    (1.0, 0.42, 0.0),    # turuncu
    (1.0, 0.82, 0.02),   # sarı
    (0.05, 0.85, 0.3),   # yeşil
    (0.08, 0.35, 1.0),   # mavi
]
NOTALAR = [1046.5, 1174.7, 1318.5, 1568.0, 1760.0, 2093.0, 2349.3, 2637.0, 3136.0]  # pentatonik, dıştan içe


# ----------------------------------------------------------------- yerleşim
def hucreler():
    """Merkeze elips uzaklığa göre en yakın 201 hücre; [0] merkez (delik)."""
    adim = S * math.sqrt(3)
    aday = []
    for q in range(-20, 21):
        for r in range(-20, 21):
            x = adim * (q + r / 2)
            y = 1.5 * S * r
            e = math.hypot(x, y / ELIPS)
            aday.append((round(e, 6), math.atan2(x, y), x, y))
    aday.sort(key=lambda h: (h[0], h[1]))
    return aday[:N_BILYE + 1]


HUCRE = hucreler()
MERKEZ = HUCRE[0]
DOLU = HUCRE[1:]
HALKA_ADIM = S * math.sqrt(3)


def halka(h):
    return int(round(h[0] / HALKA_ADIM))


N_HALKA = max(halka(h) for h in DOLU)
# dıştan içe, her halkada tepeden başlayıp saat yönünde süpürme (spiral)
SIRA = sorted(DOLU, key=lambda h: (-halka(h), -((h[1] + math.pi) % (2 * math.pi))))


def dogus(i):
    return T_ILK + (T_SON - T_ILK) * i / (N_BILYE - 1)


def bilye_z(tau, i):
    """Hücreye düşen bilyenin (z, ölçek) ; tahta zamanı tau, taban z=0."""
    ts = dogus(i)
    if tau < ts:
        return Z_DOGUS, 0.0
    e = tau - ts
    olcek = yumusak(e / 0.1)
    h0 = Z_DOGUS - R
    t1 = math.sqrt(2 * h0 / G)
    if e < t1:
        return Z_DOGUS - 0.5 * G * e * e, olcek
    v = G * t1 * E
    e -= t1
    for _ in range(3):
        tb = 2 * v / G
        if e < tb:
            return R + v * e - 0.5 * G * e * e, olcek
        e -= tb
        v *= E
    return R, olcek


def inis(i):
    return dogus(i) + math.sqrt(2 * (Z_DOGUS - R) / G)


T_SON_INIS = inis(N_BILYE - 1)
# son bilye: g ile hızlanır, V_LIMIT'te sabitlenir; bir alttaki deliğe SURE + DELTA'da girer
_TA = V_LIMIT / G
_ZA = 0.5 * G * _TA * _TA
_T_TAHTAYA = _TA + (Z_M0 - R - _ZA) / V_LIMIT
T_M = SURE + DELTA - _T_TAHTAYA - D / V_LIMIT   # doğuş anı
T_GECIS = T_M + _T_TAHTAYA                       # tahta 0'ın deliğinden geçiş


def son_bilye_z(t):
    """Son bilyenin (z, ölçek), dünya zamanı t (tahta 0'a göre); merkez z = R'de deliğin ağzı."""
    if t < T_M:
        return Z_M0, 0.0
    e = t - T_M
    olcek = yumusak(e / 0.12)
    if e < _TA:
        return Z_M0 - 0.5 * G * e * e, olcek
    z = Z_M0 - _ZA - V_LIMIT * (e - _TA)
    if z < -D - 1.5:
        olcek = 0.0   # bir alttaki tahtanın altına geçti: o turda yeni bilye onun yerini aldı
    return z, olcek


def parilti(tau, i):
    """Bilyenin oturduğu anda parlayıp sönen ışığı (nesne rengi alfa kanalı)."""
    d = tau - inis(i)
    if d < 0:
        return 1.0
    return 1.0 + 2.5 * math.exp(-d / 0.25)


def delik_isigi(tau):
    """Merkez deliğin çerçeve ışığı: tahta doldukça güçlenir, son bilye geçince parlar."""
    dolu = min(1.0, max(0.0, (tau - T_ILK) / (T_SON_INIS - T_ILK)))
    p = 0.6 + 1.6 * dolu ** 2
    if tau >= T_GECIS:
        p += 4.0 * math.exp(-(tau - T_GECIS) / 0.3)
    if tau > SURE:
        p = 0.6
    return p


# ----------------------------------------------------------------- kamera
def kamera_poz(t):
    """((x, y, z), θ): kamera, bakış noktasına göre küresel koordinat; dünya koordinatı."""
    if t <= T_DALIS:
        sal = 0.3 * math.sin(math.pi * t / T_DALIS) ** 2
        d, teta, hy, hz = H_KAM, TETA0, Y_HEDEF, 0.0
        x = sal
    else:
        u = (t - T_DALIS) / (SURE - T_DALIS)
        p = u * u * (3 - 2 * u)
        pa = (H_KAM - D_MIN) / D       # A ve B bölümlerinde hız eşit
        x = 0.0
        if p <= pa:
            a = p / pa
            d = H_KAM + (D_MIN - H_KAM) * a
            teta = TETA0 * (1 - a)
            hy, hz = Y_HEDEF * (1 - a), 0.0
        else:
            b = (p - pa) / (1 - pa)
            d0 = D + D_MIN
            d = d0 + (H_KAM - d0) * b
            b_gec = (D_MIN + 1.5) / (d0 - H_KAM)   # tahta 0'ın altına inince eğilmeye başla
            f = yumusak((b - b_gec) / (1 - b_gec)) if b > b_gec else 0.0
            teta = TETA0 * f
            hy, hz = Y_HEDEF * f, -D
    return (x, hy - d * math.sin(teta), hz + d * math.cos(teta)), teta


def kadraj_tahtada(t):
    """Kadrajın dört köşesinden çıkan ışınlar tahta 0'ın üst yüzüne, elips sınırın içinde mi çarpıyor?
    (Tahta ve kadraj dışbükey: köşeler içerdeyse bütün kadraj tahta 0'la kaplı, alttaki tahta görünmez.)"""
    (cx, cy, cz), teta = kamera_poz(t)
    if cz <= H_DUVAR + 0.02:
        return True
    yv = 36 / 2 / LENS             # dikey yarım açının tanjantı (sensör 36 mm, dikey sığdırma)
    xv = yv * 9 / 16
    e_max = max(h[0] for h in HUCRE) - 0.6 * S
    for u in (-1, 1):
        for v in (-1, 1):
            x, y, z = u * xv, v * yv, -1.0
            y, z = y * math.cos(teta) - z * math.sin(teta), y * math.sin(teta) + z * math.cos(teta)
            if z >= 0:
                return False
            s_ = (H_DUVAR - cz) / z
            px, py = cx + s_ * x, cy + s_ * y
            if math.hypot(px, py / ELIPS) > e_max:
                return False
    return True


def _t_acilis():
    adim = 1.0 / (FPS * 4)
    t = T_DALIS
    while t < SURE:
        if kadraj_tahtada(t):
            return t
        t += adim
    raise AssertionError("kadraj tahtayla hiç kaplanmıyor")


T_ACILIS = _t_acilis()   # alttaki tahta bu andan sonra kameraya görünür


def kameraya_acik(tau):
    """Tahta k'nın kamera görünürlüğü, tahta zamanı τ'ya bağlı (döngüde k+1 @SURE = k @0)."""
    return tau >= T_ACILIS - SURE


# ----------------------------------------------------------------- Blender yardımcıları
def doldur(obj, yol, indeks, degerler):
    """degerler[j] -> kare j (kare 0 = t -1/FPS); hareket bulanıklığı döngü ekinde de doğru olsun."""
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
    return [(j - 1) / FPS for j in range(KARE + 2)]   # kare 0 .. KARE+1


def altigen(cx, cy, r, z, aci0=math.pi / 6):
    return [(cx + r * math.cos(aci0 + k * math.pi / 3), cy + r * math.sin(aci0 + k * math.pi / 3), z)
            for k in range(6)]


def tahta_mesh(ad):
    """Her hücre ayrı bir altıgen kap (dış prizma, iç cep); merkezde tabandan geçen delik."""
    me = bpy.data.meshes.new(ad)
    bm = bmesh.new()
    for h in HUCRE:
        _, _, x, y = h
        delik = h is MERKEZ
        db = [bm.verts.new(v) for v in altigen(x, y, S, -T_TABAN)]
        du = [bm.verts.new(v) for v in altigen(x, y, S, H_DUVAR)]
        iu = [bm.verts.new(v) for v in altigen(x, y, A_IC, H_DUVAR)]
        ib = [bm.verts.new(v) for v in altigen(x, y, A_IC, -T_TABAN if delik else 0.0)]
        for k in range(6):
            n = (k + 1) % 6
            bm.faces.new([db[k], db[n], du[n], du[k]])        # dış yan
            bm.faces.new([du[k], du[n], iu[n], iu[k]])        # üst kenar
            bm.faces.new([iu[k], iu[n], ib[n], ib[k]])        # iç yan
        if delik:
            for k in range(6):
                n = (k + 1) % 6
                bm.faces.new([ib[k], ib[n], db[n], db[k]])    # alt kenar halkası
        else:
            bm.faces.new(ib)                                      # cep tabanı
            bm.faces.new(list(reversed(db)))                      # alt yüz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    b = o.modifiers.new("Pah", "BEVEL")
    b.width = 0.012
    b.segments = 2
    b.limit_method = "ANGLE"
    b.harden_normals = False
    return o


def cerceve_mesh(ad, r_ic, r_dis, kal):
    me = bpy.data.meshes.new(ad)
    bm = bmesh.new()
    ia = [bm.verts.new(v) for v in altigen(0, 0, r_ic, 0)]
    iu = [bm.verts.new(v) for v in altigen(0, 0, r_ic, kal)]
    da = [bm.verts.new(v) for v in altigen(0, 0, r_dis, 0)]
    du = [bm.verts.new(v) for v in altigen(0, 0, r_dis, kal)]
    for k in range(6):
        n = (k + 1) % 6
        bm.faces.new([iu[k], iu[n], du[n], du[k]])
        bm.faces.new([ia[n], ia[k], da[k], da[n]])
        bm.faces.new([da[k], da[n], du[n], du[k]])
        bm.faces.new([ia[k], ia[n], iu[n], iu[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(ad, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def malzeme_cam(ad, renk, isik=0.55):
    """Cam bilye: renkli cam + bakan yüzde içten gelen ışık (nesne rengi alfası parıltıyı çarpar)."""
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    nd, l = m.node_tree.nodes, m.node_tree.links
    b = nd["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*renk, 1)
    # gerçek geçirgen cam 200 bilyede kare başı ~4 dk sürüyordu: cam görünümü kaplama + iç ışıkla
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["IOR"].default_value = 1.5
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Coat IOR"].default_value = 1.6
    b.inputs["Emission Color"].default_value = (*renk, 1)
    lw = nd.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    ters = nd.new("ShaderNodeMath")
    ters.operation = "SUBTRACT"
    ters.inputs[0].default_value = 1.0
    l.new(lw.outputs["Facing"], ters.inputs[1])
    kare_ = nd.new("ShaderNodeMath")
    kare_.operation = "POWER"
    kare_.inputs[1].default_value = 2.0
    l.new(ters.outputs[0], kare_.inputs[0])
    info = nd.new("ShaderNodeObjectInfo")
    c1 = nd.new("ShaderNodeMath")
    c1.operation = "MULTIPLY"
    l.new(kare_.outputs[0], c1.inputs[0])
    l.new(info.outputs["Alpha"], c1.inputs[1])
    c2 = nd.new("ShaderNodeMath")
    c2.operation = "MULTIPLY"
    c2.inputs[1].default_value = isik
    l.new(c1.outputs[0], c2.inputs[0])
    l.new(c2.outputs[0], b.inputs["Emission Strength"])
    m.cycles.emission_sampling = "NONE"   # 200 bilyenin üçgenleri ışık ağacına girmesin (yalnız kendi parlaklığı)
    return m


# ----------------------------------------------------------------- sahne
def sahne_kur(carpan, ornek_sayi):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, KARE
    sc.render.fps = FPS
    sc.render.engine = "CYCLES"
    gpu_ayar.cihaz(sc)
    sc.cycles.samples = ornek_sayi
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4
    sc.cycles.transmission_bounces = 2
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
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.02, 0.02, 0.045, 1)
    bg.inputs[1].default_value = 1.0
    sc.world = w
    TT = zamanlar()

    tahta_m = malzeme("Tahta", (0.035, 0.035, 0.07), rough=0.3, coat=0.7)
    cerceve_m = malzeme("DelikCerceve", (1.0, 0.85, 0.6), rough=0.3, coat=0, alfa_emis=True, carpan=4.0)
    cerceve_m.cycles.emission_sampling = "NONE"
    cam_m = [malzeme_cam(f"Cam{i}", c) for i, c in enumerate(RENKLER)]
    son_m = malzeme_cam("CamSon", (1.0, 0.95, 0.85), isik=2.5)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=40, ring_count=20, location=(0, 0, -100))
    kure = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    kure_me = kure.data
    bpy.data.objects.remove(kure)

    for k in (-1, 0, 1, 2):
        zk = -k * D
        t_ = tahta_mesh(f"Tahta{k}")
        t_.location = (0, 0, zk)
        t_.data.materials.append(tahta_m)
        cv = cerceve_mesh(f"Cerceve{k}", A_IC + 0.005, S - 0.01, 0.012)
        cv.location = (0, 0, zk + H_DUVAR + 0.001)
        cv.data.materials.append(cerceve_m)
        cv.color = (1.0, 0.85, 0.6, 1.0)
        cv.keyframe_insert("color", frame=1)
        doldur(cv, "color", 3, [delik_isigi(t - k * SURE) for t in TT])
        gorunurluk(t_, k)
        gorunurluk(cv, k)
        isiklar(sc, zk)

        # bilyeler: tahta 0 hepsi; tahta 1 yalnız t < SURE'de doğanlar; -1 ve 2 kamera görmez
        if k == 0:
            liste = range(N_BILYE)
        elif k == 1:
            liste = [i for i in range(N_BILYE) if dogus(i) < 0]
        else:
            liste = []
        for i in liste:
            h = SIRA[i]
            _, _, x, y = h
            b_ = bpy.data.objects.new(f"Bilye{k}_{i}", kure_me)
            sc.collection.objects.link(b_)
            b_.location = (x, y, zk + Z_DOGUS)
            b_.color = (1, 1, 1, 1)
            _bagla(b_, cam_m[halka(h) % len(RENKLER)])
            b_.keyframe_insert("location", frame=1)
            b_.keyframe_insert("scale", frame=1)
            b_.keyframe_insert("color", frame=1)
            zs, ss, ps = [], [], []
            for t in TT:
                tau = t - k * SURE
                z, o = bilye_z(tau, i)
                zs.append(zk + z)
                ss.append(max(0.001, o))
                ps.append(parilti(tau, i))
            doldur(b_, "location", 2, zs)
            for j in range(3):
                doldur(b_, "scale", j, ss)
            doldur(b_, "color", 3, ps)
            gorunurluk(b_, k)

    # son bilye (bu tur) ve bir önceki turun son bilyesi (ilk karelerde deliğe giriyor)
    for ad_, kaydir in (("SonBilye", 0.0), ("OncekiSon", SURE)):
        b_ = bpy.data.objects.new(ad_, kure_me)
        sc.collection.objects.link(b_)
        _bagla(b_, son_m)
        b_.color = (1, 1, 1, 1)
        b_.location = (0, 0, Z_M0)
        b_.keyframe_insert("location", frame=1)
        b_.keyframe_insert("scale", frame=1)
        zs, ss = [], []
        for t in TT:
            z, o = son_bilye_z(t + kaydir)
            zs.append(z + (D if kaydir else 0.0))
            ss.append(max(0.001, o))
        doldur(b_, "location", 2, zs)
        for j in range(3):
            doldur(b_, "scale", j, ss)

    cam = bpy.data.cameras.new("Kamera")
    cam.lens = LENS
    cam.clip_start = 0.02
    cam.clip_end = 200
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    co.keyframe_insert("location", frame=1)
    co.keyframe_insert("rotation_euler", frame=1)
    poz = [kamera_poz(t) for t in TT]
    for j in range(3):
        doldur(co, "location", j, [p[0][j] for p in poz])
    doldur(co, "rotation_euler", 0, [p[1] for p in poz])
    doldur(co, "rotation_euler", 1, [0.0] * len(poz))
    doldur(co, "rotation_euler", 2, [0.0] * len(poz))
    return sc


def gorunurluk(obj, k):
    """Tahta k kameraya yalnız kameraya_acik(τ) iken görünür (alttaki tahta kenardan sızmasın)."""
    degerler = [kameraya_acik(t - k * SURE) for t in zamanlar()]
    if all(degerler):
        return
    obj.visible_camera = False
    if not any(degerler):
        return
    j = degerler.index(True)
    assert all(degerler[j:])
    obj.keyframe_insert("visible_camera", frame=j - 1)
    obj.visible_camera = True
    obj.keyframe_insert("visible_camera", frame=j)
    for fc in _fcurveler(obj):
        if fc.data_path == "visible_camera":
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def _bagla(obj, mat):
    """Paylaşılan küre ağında malzemeyi nesneye bağla (her bilye kendi rengini alsın)."""
    if not obj.data.materials:
        obj.data.materials.append(None)
    obj.material_slots[0].link = "OBJECT"
    obj.material_slots[0].material = mat


def isiklar(sc, zk):
    """Tahta başına ışık takımı (bir üstteki tahtanın altında; kameraya görünmez)."""
    for ad_, en, boy, konum, rot, renk in [
        ("Anahtar", 1400, 5.0, (-5.5, -6.5, 9.0), (38, 0, -40), (1.0, 0.93, 0.86)),
        ("Dolgu", 600, 5.0, (6.5, -3.0, 6.0), (55, 0, 55), (0.9, 0.92, 1.0)),
        ("Arka", 900, 4.0, (0.0, 8.5, 5.5), (-55, 0, 180), (0.75, 0.82, 1.0)),
    ]:
        isik = bpy.data.lights.new(f"{ad_}{zk}", "AREA")
        isik.energy = en
        isik.size = boy
        isik.color = renk
        io = bpy.data.objects.new(f"{ad_}{zk}", isik)
        io.location = (konum[0], konum[1], konum[2] + zk)
        io.rotation_euler = tuple(math.radians(v) for v in rot)
        io.visible_camera = False
        sc.collection.objects.link(io)


# ----------------------------------------------------------------- ses
def olaylar():
    k = lambda t: round((t % SURE) * FPS) % KARE  # noqa: E731
    out = []
    for i in range(N_BILYE):
        hl = halka(SIRA[i])
        nota = NOTALAR[min(len(NOTALAR) - 1, N_HALKA - hl)]
        out.append({"kare": k(inis(i)), "tur": "cam_tik", "nota": nota, "guc": 0.8 + 0.3 * (i % 3 == 0)})
    out.append({"kare": k(T_M), "tur": "zip", "nota": 2093.0})
    out.append({"kare": k(T_GECIS), "tur": "final"})
    out.append({"kare": k(T_DALIS + 0.25), "tur": "firlat"})
    # kamera tahtanın içinden geçerken
    gec = [t for t in [T_DALIS + j / 300 for j in range(int((SURE - T_DALIS) * 300))]
           if kamera_poz(t)[0][2] < H_DUVAR][0]
    out.append({"kare": k(gec), "tur": "zip", "nota": 1046.5})
    out.append({"kare": k(SURE + DELTA), "tur": "tik", "nota": 1568.0, "guc": 1.0})
    return sorted(out, key=lambda o: o["kare"]), gec


# ----------------------------------------------------------------- denetim
def denetle():
    ola, gec = olaylar()
    print(f"  hücre {len(HUCRE)} (bilye {len(DOLU)}), halka {N_HALKA + 1}, tahta {2 * max(abs(h[2]) for h in HUCRE):.2f}"
          f" x {2 * max(abs(h[3]) for h in HUCRE):.2f}")
    print(f"  son iniş {T_SON_INIS:.2f}  son bilye doğuş {T_M:.2f}  delikten geçiş {T_GECIS:.2f}"
          f" (%{100 * T_GECIS / SURE:.0f})  alt tahta açılış {T_ACILIS:.2f}  kamera tahtadan geçiş {gec:.2f}")
    assert len(DOLU) == N_BILYE
    assert abs(MERKEZ[2]) < 1e-9 and abs(MERKEZ[3]) < 1e-9
    assert A_IC * math.sqrt(3) / 2 > R, "bilye delikten geçmeli"
    assert 0.8 <= T_GECIS / SURE <= 0.95
    assert T_SON_INIS < T_M + 0.3, "son bilye tahta dolmadan doğmasın"
    # döngü: ilk kare = son kare (tahta 1'in SURE'deki hali = tahta 0'ın 0'daki hali, D aşağıda)
    (x0, y0, z0), a0 = kamera_poz(0.0)
    (x1, y1, z1), a1 = kamera_poz(SURE)
    assert max(abs(x0 - x1), abs(y0 - y1), abs(z0 - (z1 + D)), abs(a0 - a1)) < 1e-9, ((x0, y0, z0), (x1, y1, z1))
    # bilyeler: tahta k'nın durumu yalnız τ = t - k·SURE'ye bağlı, yani tahta 1 @SURE = tahta 0 @0;
    # tahta 0 SURE'de dolu ve sakin (kameranın üstünde kalır)
    for i in range(N_BILYE):
        assert bilye_z(SURE, i) == (R, 1.0), "tahta 0 SURE'de dolu"
        assert parilti(SURE, i) < 1.01
    # son bilye: bu turunki SURE'de tahta 1'e göre, öncekininki 0'da tahta 0'a göre aynı yerde
    zs, os_ = son_bilye_z(SURE)
    zo, oo = son_bilye_z(0.0 + SURE)
    assert (zs, os_) == (zo, oo) and son_bilye_z(0.0)[1] == 0.0
    assert R < (zs + D) < 3.0, "ilk karede önceki son bilye deliğin hemen üstünde"
    assert abs(delik_isigi(SURE - SURE) - delik_isigi(0.0)) < 1e-12
    # kamera dalarken deliğin içinden geçer (tahta kalınlığında yatay sapma yok)
    for j in range(2000):
        t = T_DALIS + (SURE - T_DALIS) * j / 2000
        (x, y, z), _ = kamera_poz(t)
        if -T_TABAN - 0.05 <= z <= H_DUVAR + 0.05:
            assert math.hypot(x, y) < 0.05, (t, x, y, z)
    # kamera her zaman bir üstteki tahtanın altında ve ışıklar tahtalar arasında
    assert kamera_poz(0.0)[0][2] < D - 2
    # alttaki tahta, kadraj tahta 0'la tamamen kaplıyken açılır ve kamera geçene kadar kaplı kalır
    assert T_DALIS < T_ACILIS < gec, (T_ACILIS, gec)
    assert all(kadraj_tahtada(T_ACILIS + (gec - T_ACILIS) * j / 200) for j in range(201))
    assert kameraya_acik(SURE - SURE) and not kameraya_acik(0.0 - SURE)
    # ölü an yok
    kl = sorted({o["kare"] for o in ola})
    araliklar = [b - a_ for a_, b in zip(kl, kl[1:])] + [kl[0] + KARE - kl[-1]]
    assert max(araliklar) <= FPS, araliklar
    return ola


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/delik_dolmaz")
    p.add_argument("--onizleme", action="store_true")
    p.add_argument("--ornek", type=int, default=128)
    p.add_argument("--carpan", type=float, default=1.0)
    p.add_argument("--render-yok", action="store_true")
    p.add_argument("--blend")
    p.add_argument("--kareler")
    a = p.parse_args(gpu_ayar.argv())

    ola = denetle()
    sc = sahne_kur(0.25 if a.onizleme else a.carpan, 16 if a.onizleme else a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    with open(os.path.join(a.cikti, "darbeler.json"), "w") as f:
        json.dump({"fps": FPS, "kare": KARE, "olaylar": ola}, f)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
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
