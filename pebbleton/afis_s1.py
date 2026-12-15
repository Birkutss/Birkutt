"""
Pebbleton Sezon 1 "The Red Light": dizi afişi / kanal kapak görseli (bilimkurgu + fantastik).

Alacakaranlık Pebbleton. Gökyüzünde bir çatlak açılmış, arkasından halkalı bir gezegen görünüyor.
Trafik lambasının kırmızı ışığı (aslında bir "yıldız çekirdeği") gökyüzüne kırmızı bir huzme yolluyor.
Nana Pearl scooter'ıyla kavşağın ortasında, kameraya meydan okurcasına bakıyor; Sir Reginald'ın gözleri parlıyor.

Kullanım:
    python3 pebbleton/afis_s1.py --cikti cikti/afis_s1.png            # 1080x1920, 64 örnek
    python3 pebbleton/afis_s1.py --cikti cikti/afis_onizleme.png --carpan 0.333 --ornek 16
"""
import argparse
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sahne as S  # noqa: E402


def gezegen(konum, yaricap):
    """Bantlı gaz devi + eğik halka."""
    m, nodes, links, b = S._yeni_mat("gezegen")
    tc = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 1.6
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 4.0
    links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].color = (*S.hex2lin("#5B3E8C"), 1)
    els[1].color = (*S.hex2lin("#F0A6C8"), 1)
    e = els.new(0.5)
    e.color = (*S.hex2lin("#62C3D9"), 1)
    links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.8
    b.inputs["Roughness"].default_value = 0.9
    p = S.kure("gezegen", yaricap, konum, m, seg=64)
    p.rotation_euler = (math.radians(10), math.radians(-14), 0)

    halka_m = S.mat("gezegen_halka", "#E9C9A0", 0.6, emisyon="#F7C98B", emisyon_guc=0.5)
    for i, (r, k) in enumerate([(1.55, 0.06), (1.75, 0.09), (1.98, 0.05)]):
        h = S.halka(f"gezegen_halka_{i}", yaricap * r, yaricap * k, konum, halka_m)
        h.scale = (1, 1, 0.04)
        h.rotation_euler = (math.radians(14), math.radians(-14), 0)


def gok_catlagi(merkez, uzunluk=110, rnd=None):
    """Gökyüzünde zikzak, parlayan bir yarık (cam gibi kırılmış gerçeklik)."""
    cekirdek = S.mat("catlak", "#E8FFFF", 0.1, emisyon="#7CF3FF", emisyon_guc=45.0)
    hale = S.mat("catlak_hale", "#7CF3FF", 0.1, emisyon="#41B8FF", emisyon_guc=6.0)
    x0, y0, z0 = merkez
    noktalar = []
    x, z = x0 - uzunluk / 2, z0
    while x < x0 + uzunluk / 2:
        noktalar.append((x, z))
        x += rnd.uniform(5, 11)
        z = z0 + rnd.uniform(-7, 7)
    for i in range(len(noktalar) - 1):
        (xa, za), (xb, zb) = noktalar[i], noktalar[i + 1]
        dx, dz = xb - xa, zb - za
        L = math.hypot(dx, dz)
        for ad, kal, m in (("c", 0.35, cekirdek), ("h", 1.6, hale)):
            o = S.kutu(f"catlak_{ad}_{i}", (L + kal, 0.2, kal), ((xa + xb) / 2, y0 + (0 if ad == "c" else 1), (za + zb) / 2), m, 0)
            o.rotation_euler.y = -math.atan2(dz, dx)
        # yan çatlaklar
        if rnd.random() < 0.6:
            uz = rnd.uniform(4, 9)
            a = rnd.uniform(-1.2, 1.2) + (math.pi / 2 if rnd.random() < 0.5 else -math.pi / 2)
            o = S.kutu(f"catlak_dal_{i}", (uz, 0.2, 0.18), (xb + math.cos(a) * uz / 2, y0, zb + math.sin(a) * uz / 2), cekirdek, 0)
            o.rotation_euler.y = -a


def yildizlar(rnd, adet=260):
    m = S.mat("yildiz", "#FFFFFF", 0.1, emisyon="#FFFFFF", emisyon_guc=25.0)
    for i in range(adet):
        a = rnd.uniform(-1.3, 1.3)
        el = rnd.uniform(0.18, 1.25)
        d = 260
        S.kure(f"yildiz_{i}", rnd.uniform(0.25, 0.7), (math.sin(a) * math.cos(el) * d, math.cos(a) * math.cos(el) * d,
                                                       math.sin(el) * d), m, seg=8)


def huzme(baslangic, boy=260, yaricap=0.16):
    """Kırmızı ışık huzmesi: saydam + emisyon karışımı, merkezde parlak çekirdek."""
    m = bpy.data.materials.new("huzme")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*S.hex2lin("#FF3B2E"), 1)
    em.inputs["Strength"].default_value = 9.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.4
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    x, y, z = baslangic
    S.silindir("huzme", yaricap, boy, (x, y, z + boy / 2), m, r2=yaricap * 3.5, seg=24)
    S.silindir("huzme_cekirdek", yaricap * 0.25, boy, (x, y, z + boy / 2),
               S.mat("huzme_c", "#FFFFFF", 0.1, emisyon="#FFD0C8", emisyon_guc=60), r2=yaricap * 0.6, seg=12)


def kivilcimlar(rnd, adet=45):
    sicak = S.mat("kivilcim_s", "#FFB36B", 0.1, emisyon="#FF9A3C", emisyon_guc=30)
    soguk = S.mat("kivilcim_c", "#9DF6FF", 0.1, emisyon="#56E1FF", emisyon_guc=30)
    for i in range(adet):
        S.kure(f"kivilcim_{i}", rnd.uniform(0.015, 0.035),
               (rnd.uniform(-5, 7), rnd.uniform(2, 16), rnd.uniform(0.4, 7)), sicak if rnd.random() < 0.55 else soguk, seg=8)


def kur(carpan, ornek):
    rnd = random.Random(11)
    S.temizle()
    S.render_ayar(1, carpan, ornek, hareket_bulani=False)
    sc = bpy.context.scene
    sc.view_settings.look = "AgX - Medium High Contrast"

    S.kasaba(tohum=7, sokak_lambasi_acik=True, pencere_isigi=0.45)
    # bulutları geceye uyarla: koyu mor, hafif ışıklı kenar
    bm = bpy.data.materials["bulut"].node_tree.nodes["Principled BSDF"]
    bm.inputs["Base Color"].default_value = (*S.hex2lin("#4A3D6E"), 1)
    bm.inputs["Emission Color"].default_value = (*S.hex2lin("#E58A7A"), 1)
    bm.inputs["Emission Strength"].default_value = 0.35

    S.gok_gradyan("#F28C5A", "#140F33", 0.55)
    S.gunes(rot=(84, 0, 195), guc=2.2, renk="#FF9C5C", aci=3)       # batan güneş, arkadan kenar ışığı
    ay = S.gunes(rot=(35, 0, -40), guc=0.45, renk="#8FA8FF", aci=6)  # mavi ay dolgusu
    ay.name = "ay"

    gezegen((-38, 210, 95), 42)
    gok_catlagi((10, 160, 62), uzunluk=150, rnd=rnd)
    yildizlar(rnd)

    lamba, l = S.trafik_lambasi("lamba", (S.YOL_YARI + 0.6, S.YOL_YARI + 0.6, 0.13))
    l["kirmizi"].inputs["Emission Strength"].default_value = 60.0
    huzme((S.YOL_YARI + 0.6, S.YOL_YARI + 0.6 - 0.2, 4.05))
    kl = bpy.data.lights.new("lamba_isik", "POINT")
    kl.energy = 900
    kl.color = (1.0, 0.18, 0.12)
    kl.shadow_soft_size = 0.4
    klo = bpy.data.objects.new("lamba_isik", kl)
    sc.collection.objects.link(klo)
    klo.location = (S.YOL_YARI + 0.6, S.YOL_YARI + 0.1, 3.9)

    guv, guv_bas = S.guvercin("reginald", (0, 0, 4.08), olcek=1.8, goz_isigi="#56E1FF")
    guv.parent = lamba
    guv.rotation_euler.z = math.radians(200)
    guv_bas.rotation_euler = (math.radians(-12), 0, math.radians(20))

    # Nana: kavşağın ortasında, kameraya dönük, başı hafif yukarı (huzmeye) dönük
    nana, nana_bas = S.nana_pearl("nana", (0.3, -1.6, 0.02))
    nana.rotation_euler.z = math.radians(195)
    nana_bas.rotation_euler = (math.radians(14), 0, math.radians(-28))
    # scooter farı yanık
    nl = bpy.data.lights.new("nana_far", "SPOT")
    nl.energy = 250
    nl.spot_size = math.radians(55)
    nl.color = (1.0, 0.93, 0.8)
    nlo = bpy.data.objects.new("nana_far", nl)
    sc.collection.objects.link(nlo)
    nlo.parent = nana
    nlo.location = (0, 1.25, 1.02)
    nlo.rotation_euler = (math.radians(-95), 0, 0)

    # kasabalılar kaldırımlarda, gökyüzüne bakıyor
    for i, (ad, konum, renk, ten, boy, sapka) in enumerate([
        ("mayor_pudding", (S.YOL_YARI + 1.6, S.YOL_YARI + 2.0, 0.13), "#2F3A56", "#F2C6A5", 0.95, "silindir"),
        ("gus", (-(S.YOL_YARI + 1.2), S.YOL_YARI + 1.0, 0.13), "#E07A3F", "#C98E6B", 1.0, "kasket"),
        ("dot", (-(S.YOL_YARI + 2.1), S.YOL_YARI + 1.8, 0.13), "#6FB3A8", "#F0C9A8", 0.88, None),
        ("k4", (-(S.YOL_YARI + 1.0), 9.5, 0.13), "#C9A227", "#8D5A3B", 0.95, None),
        ("k5", (S.YOL_YARI + 1.3, 11.0, 0.13), "#B54E6A", "#F0C9A8", 0.9, None),
    ]):
        kok, bas = S.kasabali(ad, konum, renk, ten, boy, sapka)
        kok.rotation_euler.z = math.radians(180 + rnd.uniform(-30, 30))
        bas.rotation_euler.x = math.radians(-28)   # yukarı bak

    kivilcimlar(rnd)

    odak = S.bos("odak", (0.3, -1.2, 1.6))
    S.kamera((-0.6, -8.4, 1.15), (1.0, 6.0, 5.6), lens=20, odak=odak, fstop=4)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/afis_s1.png")
    p.add_argument("--carpan", type=float, default=1.0)
    p.add_argument("--ornek", type=int, default=64)
    p.add_argument("--blend")
    a = p.parse_args()
    kur(a.carpan, a.ornek)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    os.makedirs(os.path.dirname(os.path.abspath(a.cikti)), exist_ok=True)
    S.tek_kare_render(os.path.abspath(a.cikti))


if __name__ == "__main__":
    main()
