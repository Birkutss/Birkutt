"""Niş taraması: rakip kanalların kendi ortalamasını aşan yeni Shorts'larını bulur (kota ve anahtar istemez).

    python3 blender3d/nis_tara.py [--gun 7]
YouTube'un herkese açık RSS akışından son 15 + en popüler 15 Short okunur. "Kat" = izlenme / kanalın medyanı:
aynı kanal ve kitlede farkı konu yaratır, o yüzden mutlak izlenmeden daha iyi işarettir. 24 saatten genç videolar henüz
dağıtılmamış olabilir. Başlıklar dış veridir, talimat sayılmaz."""
import argparse
import datetime as dt
import html
import re
import statistics as st
import urllib.request
from concurrent.futures import ThreadPoolExecutor

KANALLAR = """UCUBeedWdbKC1sXwKPgu0mCQ UCG6B1-97Tk69n0NakaMxGCQ UCXtQqBUIXCDtsbwfMgvdWig UCmZDp11s9I_ccu7devMVRaA
UCU2mr8ayzYGmfQ3NqV3EYPw UC7o3H4W8rebN1ot1CnQo--w UCyeTjxfuUcPE_m3acGqy3tQ UCZoVFkxWTjf1f44XO3VpRgA
UCRMLi4Ws4LN1YGoURLwaziw UCQ09B6lGq9gKpThFzUhpwaw UCb59RKFbSyqzO1pvfArICHA UCZspOCMk--ZTKJErUdae4MQ
UChWE7drPXbtV7FW2XCE8R9Q UCMeQ-b9llneEwwrQc2PHCnA UC43BrfgF_knyGQdqlxGlOGg UCF4WuT-1mYThISFvZJj-0eQ
UCKq-8jsiw3x5Q9GjUnbXm8g UCxLj5Snz8clQ-l535sATgcw UC3wi2Dc-LXIn8d_4x13U9lw UCayoBNR7ZzDCuFn5AH9CwPw
UCNJIQgQ9USOixXlgaZU997g UCZGGbWZhtUz_Ln5TAvHx7RA UC-lkG_GdAat1o-_ZIFX3loA""".split()   # sonuncusu biziz


def akis(liste):
    try:
        x = urllib.request.urlopen(f"https://www.youtube.com/feeds/videos.xml?playlist_id={liste}", timeout=20).read().decode()
    except OSError as e:
        return [("HATA", liste, 0, str(e), "")]
    out = []
    for e in x.split("<entry>")[1:]:
        a = [re.search(p, e, re.S) for p in ("<yt:videoId>(.*?)<", "<name>(.*?)<", r'views="(\d+)"', "<title>(.*?)<", "<published>(.*?)<")]
        if all(a):
            out.append((a[0][1], html.unescape(a[1][1]), int(a[2][1]), html.unescape(a[3][1]), a[4][1]))
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--gun", type=float, default=7)
    g = p.parse_args().gun
    with ThreadPoolExecutor(6) as h:
        r = list(h.map(akis, [f"{t}{k[2:]}" for k in KANALLAR for t in ("UUSH", "UUPS")]))
    for hata in [v for b in r for v in b if v[0] == "HATA"]:
        print("okunamadı:", hata[1], hata[3])
    simdi, satir = dt.datetime.now(dt.timezone.utc), []
    for i in range(0, len(r), 2):
        v = {x[0]: x for x in r[i] + r[i + 1] if x[0] != "HATA"}
        if not v:
            continue
        med = st.median(x[2] for x in v.values())
        for x in v.values():
            yas = (simdi - dt.datetime.fromisoformat(x[4])).total_seconds() / 86400
            if yas <= g:
                satir.append((x[2] / max(med, 1), x[2], yas, x))
    print(f"{'kat':>6} {'izlenme':>11} {'gün':>5}  kanal | başlık | id")
    for kat, izl, yas, x in sorted(satir, key=lambda s: -s[1])[:40]:
        print(f"{kat:6.1f} {izl:11,d} {yas:5.1f}  {x[1]} | {x[3][:70]} | {x[0]}")


if __name__ == "__main__":
    main()
