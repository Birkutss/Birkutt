"""
Pebbleton #1 "The Traffic Light": açılış sahnesi (8 sn, 240 kare).

  0.0 sn  Kasaba kavşağı, kamera yavaşça içeri kayar. Lamba yeşil.
  2.0 sn  Sarı. Kuzeyden gelen mavi araba yavaşlar.
  2.8 sn  Kırmızı. Araba dur çizgisinde durur (fren: burun öne eğilir).
  3.8 sn  Nana Pearl soldan akülü scooter'ıyla girer, kırmızıda hiç yavaşlamaz.
  5.3 sn  Kavşağın ortasında kameraya döner bakar. Araba korna çalar (zıplar).
  7.2 sn  Sağdan çıkar. Güvercin Sir Reginald lambanın tepesinden başıyla onu izler.

Kullanım:
    python3 pebbleton/bolum_01.py --cikti cikti/p01 --carpan 0.25 --ornek 8 --kareler 1,120,165   # hızlı kontrol
    python3 pebbleton/bolum_01.py --cikti cikti/p01                                                 # tam render
    python3 pebbleton/montaj.py cikti/p01 pebbleton/bolum_01.json --video videolar/pebbleton-01-acilis.mp4
"""
import argparse
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sahne as S  # noqa: E402

KARE = 240
YESIL, SARI, KIRMIZI = 1, 60, 85
ARABA_DUR = 105
NANA_GIR, NANA_CIK = 112, 222
KORNA = 160


def kur(carpan, ornek):
    S.temizle()
    S.render_ayar(KARE, carpan, ornek)
    S.kasaba()
    S.isik_ve_dunya()

    # iki lamba: biri kameraya (güneye), biri kuzeyden gelen arabaya bakar
    lamba_on, l1 = S.trafik_lambasi("lamba_on", (S.YOL_YARI + 0.6, S.YOL_YARI + 0.6, 0.13))
    _, l2 = S.trafik_lambasi("lamba_arka", (-(S.YOL_YARI + 0.6), S.YOL_YARI + 0.6, 0.13), yon_z=math.pi)
    for lamba in (l1, l2):
        S.lamba_anahtar(lamba, YESIL, "yesil")
        S.lamba_anahtar(lamba, SARI, "sari")
        S.lamba_anahtar(lamba, KIRMIZI, "kirmizi")
        for b in lamba.values():
            S.sabit_enterpolasyon(b.id_data)

    # Sir Reginald lambanın tepesinde, kameraya bakar
    guv, guv_bas = S.guvercin("reginald", (0, 0, 4.08), olcek=1.7)
    guv.parent = lamba_on
    guv.rotation_euler.z = math.pi
    S.anahtar(guv_bas, 1, rotation_euler=(0, 0, math.radians(-15)))
    S.anahtar(guv_bas, NANA_GIR + 5, rotation_euler=(0, 0, math.radians(-15)))
    S.anahtar(guv_bas, NANA_GIR + 12, rotation_euler=(0, 0, math.radians(-65)))
    S.anahtar(guv_bas, NANA_CIK - 10, rotation_euler=(0, 0, math.radians(65)))
    S.anahtar(guv_bas, KARE, rotation_euler=(0, 0, math.radians(70)))

    # mavi araba: kuzeyden güneye (-Y), şeridi x=-1.3
    araba, govde = S.araba("araba_mavi", "#4C7BD9", (-1.3, 34, 0), yon_z=math.pi)
    dur_y = S.YOL_YARI + 3.0 + 1.9
    S.anahtar(araba, 1, location=(-1.3, 34, 0))
    S.anahtar(araba, 55, location=(-1.3, 18, 0))
    S.anahtar(araba, ARABA_DUR, location=(-1.3, dur_y, 0))
    for fc in S.fcurveler(araba):
        kps = fc.keyframe_points
        kps[0].interpolation = "LINEAR"
        kps[1].interpolation = "BEZIER"
    S.anahtar(govde, ARABA_DUR - 6, rotation_euler=(0, 0, 0), scale=(1, 1, 1))
    S.anahtar(govde, ARABA_DUR + 2, rotation_euler=(math.radians(-5), 0, 0))
    S.anahtar(govde, ARABA_DUR + 10, rotation_euler=(math.radians(1.5), 0, 0))
    S.anahtar(govde, ARABA_DUR + 16, rotation_euler=(0, 0, 0))
    # korna: gövde zıplar
    S.anahtar(govde, KORNA - 2, scale=(1, 1, 1), location=(0, 0, 0))
    S.anahtar(govde, KORNA + 2, scale=(1.06, 1.06, 0.88), location=(0, 0, 0))
    S.anahtar(govde, KORNA + 6, scale=(0.97, 0.97, 1.08), location=(0, 0, 0.12))
    S.anahtar(govde, KORNA + 11, scale=(1, 1, 1), location=(0, 0, 0))

    # arkasından gelen turuncu araba da durur
    araba2, _ = S.araba("araba_turuncu", "#E8832E", (-1.3, 44, 0), yon_z=math.pi)
    S.anahtar(araba2, 1, location=(-1.3, 44, 0))
    S.anahtar(araba2, 70, location=(-1.3, 26, 0))
    S.anahtar(araba2, ARABA_DUR + 12, location=(-1.3, dur_y + 4.6, 0))

    # Nana Pearl: batıdan doğuya (+X), şeridi y=-1.3, kırmızıda geçer
    nana, nana_bas = S.nana_pearl("nana", (-13, -1.3, 0.02))
    nana.rotation_euler.z = math.radians(-90)
    S.anahtar(nana, NANA_GIR, location=(-13, -1.3, 0.02))
    S.anahtar(nana, NANA_CIK, location=(13, -1.3, 0.02))
    for fc in S.fcurveler(nana):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    # scooter titreşimi
    for f in range(NANA_GIR, NANA_CIK + 1, 4):
        nana.rotation_euler.x = 0
        nana.keyframe_insert("rotation_euler", index=0, frame=f)
        nana.rotation_euler.x = math.radians(1.2 if (f // 4) % 2 else -1.2)
        nana.keyframe_insert("rotation_euler", index=0, frame=f + 2)
    # kameraya dönüp bakar (kendi sağına = -Z dönüş)
    S.anahtar(nana_bas, NANA_GIR, rotation_euler=(0, 0, 0))
    S.anahtar(nana_bas, KORNA - 12, rotation_euler=(0, 0, 0))
    S.anahtar(nana_bas, KORNA - 4, rotation_euler=(math.radians(-6), 0, math.radians(-75)))
    S.anahtar(nana_bas, KORNA + 22, rotation_euler=(math.radians(-6), 0, math.radians(-75)))
    S.anahtar(nana_bas, KORNA + 32, rotation_euler=(0, 0, 0))

    # kasabalılar: arka kaldırımda izleyenler + belediye başkanı
    izleyenler = [
        ("mayor_pudding", (S.YOL_YARI + 1.3, S.YOL_YARI + 0.9, 0.13), "#2F3A56", "#F2C6A5", 0.9, "silindir"),
        ("gus", (-(S.YOL_YARI + 1.0), S.YOL_YARI + 0.8, 0.13), "#E07A3F", "#C98E6B", 1.0, "kasket"),
        ("dot", (-(S.YOL_YARI + 1.8), S.YOL_YARI + 1.3, 0.13), "#6FB3A8", "#F0C9A8", 0.85, None),
    ]
    for i, (ad, konum, renk, ten, boy, sapka) in enumerate(izleyenler):
        kok, bas = S.kasabali(ad, konum, renk, ten, boy, sapka)
        kok.rotation_euler.z = math.pi
        for f in range(1, KARE + 1, 20):
            S.anahtar(kok, f + i * 6, scale=(boy, boy, boy))
            S.anahtar(kok, f + i * 6 + 10, scale=(boy * 1.02, boy * 1.02, boy * 0.97))
        # Nana geçerken hepsi ona döner
        S.anahtar(bas, NANA_GIR + 8, rotation_euler=(0, 0, 0))
        S.anahtar(bas, NANA_GIR + 18 + i * 3, rotation_euler=(0, 0, math.radians(35)))
        S.anahtar(bas, NANA_CIK - 25, rotation_euler=(0, 0, math.radians(-40)))

    # kamera: yavaş içeri kayış
    odak = S.bos("odak", (0, 1.0, 1.0))
    kam, hedef = S.kamera((1.0, -9.6, 3.7), (0.9, 4.0, 2.0), lens=24, odak=odak, fstop=8)
    S.anahtar(kam, 1, location=(1.0, -9.6, 3.7))
    S.anahtar(kam, KARE, location=(0.9, -7.6, 3.1))
    S.anahtar(hedef, 1, location=(0.9, 4.0, 2.0))
    S.anahtar(hedef, KARE, location=(0.9, 2.4, 1.7))
    for o in (kam, hedef):
        for fc in S.fcurveler(o):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def ses_olaylari():
    """montaj.py için: hangi karede hangi ses."""
    return {
        "fps": S.FPS, "kare": KARE,
        "olaylar": [
            {"kare": SARI, "ses": "bip", "frek": 880},
            {"kare": KIRMIZI, "ses": "bip", "frek": 660},
            {"kare": ARABA_DUR - 10, "ses": "fren"},
            {"kare": NANA_GIR, "ses": "scooter", "bitis": NANA_CIK},
            {"kare": KORNA, "ses": "korna"},
            {"kare": NANA_CIK - 12, "ses": "guvercin"},
        ],
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="cikti/p01")
    p.add_argument("--carpan", type=float, default=0.667)
    p.add_argument("--ornek", type=int, default=48)
    p.add_argument("--kareler", help="ör. 1-60 veya 1,90,180")
    p.add_argument("--blend")
    p.add_argument("--render-yok", action="store_true")
    a = p.parse_args(argv)

    kur(a.carpan, a.ornek)
    os.makedirs(a.cikti, exist_ok=True)
    json.dump(ses_olaylari(), open(os.path.join(a.cikti, "olaylar.json"), "w"), indent=1)
    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.render_yok:
        return

    if a.kareler:
        if "-" in a.kareler:
            b, s = map(int, a.kareler.split("-"))
            kareler = range(b, s + 1)
        else:
            kareler = [int(x) for x in a.kareler.split(",")]
    else:
        kareler = range(1, KARE + 1)
    sc = bpy.context.scene
    for f in kareler:
        yol = os.path.abspath(os.path.join(a.cikti, f"k{f:04d}.png"))
        if os.path.exists(yol) and not a.kareler:
            continue
        sc.frame_set(f)
        sc.render.filepath = yol
        bpy.ops.render.render(write_still=True)
        print("kare", f, flush=True)


if __name__ == "__main__":
    main()
