"""
Render karelerini 1080x1920 Shorts videosuna çevirir ve telifsiz, koddan üretilmiş ses ekler.

Ses tamamen burada sentezlenir (hazır müzik yok, telif riski yok):
- Her top darbesinde pentatonik bir çan sesi + alçak "tok" vuruş
- Arkada döngüye tam oturan yumuşak bir pad (frekanslar 1/SÜRE Hz'in katları)

Kullanım:
    python3 blender3d/montaj.py cikti/dalga --video videolar/3d-01-dalga-topu.mp4 [--tur 2]
"""
import argparse
import json
import os
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isik  # noqa: E402

SR = 48000
# PIXELDROP_FONT ile değiştirilebilir (Windows: göreli yol ver, ör. cikti/font/InterDisplay-Bold.otf;
# ffmpeg süzgecinde "C:" iki noktası kaçış ister)
YAZI_FONT = os.environ.get("PIXELDROP_FONT", "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf")


def zarf(n, atak, sonum):
    t = np.arange(n) / SR
    return np.minimum(t / atak, 1.0) * np.exp(-t / sonum)


def can(frek, sure=2.5):
    n = int(SR * sure)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * frek * t)
         + 0.45 * np.sin(2 * np.pi * frek * 2.01 * t) * np.exp(-t / 0.4)
         + 0.2 * np.sin(2 * np.pi * frek * 3.98 * t) * np.exp(-t / 0.15))
    return s * zarf(n, 0.004, 0.7)


def tok(sure=0.5):
    n = int(SR * sure)
    t = np.arange(n) / SR
    f = 55 + 90 * np.exp(-t / 0.04)
    faz = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(faz) * zarf(n, 0.002, 0.12)


def vuus(sure=0.9):
    """Yükselen, filtrelenmiş gürültü: fırlatma sesi."""
    n = int(SR * sure)
    rng = np.random.default_rng(3)
    g = rng.standard_normal(n)
    # basit yükselen bant: gürültüyü yükselen frekanslı sinüsle çarp
    t = np.arange(n) / SR
    f = 300 + 2500 * (t / sure) ** 1.5
    tasiyici = np.sin(2 * np.pi * np.cumsum(f) / SR)
    yumusak = np.convolve(g, np.ones(24) / 24, mode="same")
    zarf_ = np.sin(np.pi * t / sure) ** 2
    return (0.6 * tasiyici + 0.8 * yumusak) * zarf_ * 0.6


def boing(frek, sure=0.7):
    """Jöle düşüşü: titreşen (vibratolu) ve aşağı kayan yumuşak ton."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    f = frek * (1.6 * np.exp(-t / 0.03) + 1.0) * (1 + 0.08 * np.sin(2 * np.pi * 11 * t) * np.exp(-t / 0.3))
    faz = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(faz) + 0.3 * np.sin(2 * faz)) * zarf(n, 0.003, 0.22)


def gicirti(sure=0.75):
    """Büyük küp sıkışırken: yükselen, sürtünmeli lastik sesi."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    f = 140 + 260 * (t / sure) ** 1.3
    faz = 2 * np.pi * np.cumsum(f) / SR
    testere = 2 * ((faz / (2 * np.pi)) % 1) - 1
    yumusak = np.convolve(testere, np.ones(30) / 30, mode="same")
    tit = 1 + 0.35 * np.sin(2 * np.pi * 23 * t)
    return yumusak * tit * np.sin(np.pi * t / sure) * 0.9


def kutu_sesi(frek, sure=2.2):
    """Müzik kutusu tarağı: parlak çelik atak, uyumsuz üst kısmilerle (dil titreşimi), uzun yumuşak sönüm."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * frek * t) * np.exp(-t / 0.9)
         + 0.35 * np.sin(2 * np.pi * frek * 2.0 * t) * np.exp(-t / 0.35)
         + 0.25 * np.sin(2 * np.pi * frek * 5.4 * t) * np.exp(-t / 0.06)
         + 0.12 * np.sin(2 * np.pi * frek * 8.9 * t) * np.exp(-t / 0.03))
    return s * np.minimum(t / 0.0015, 1.0)


def cam_sesi(frek, sure=2.4):
    """Bardak kenarına vurulan top: saf, uzun çınlama; hafif uyumsuz üst kısmiler (cam), yumuşak tık."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    titre = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
    s = (np.sin(2 * np.pi * frek * titre * t) * np.exp(-t / 1.1)
         + 0.28 * np.sin(2 * np.pi * frek * 2.76 * t) * np.exp(-t / 0.4)
         + 0.12 * np.sin(2 * np.pi * frek * 5.4 * t) * np.exp(-t / 0.12))
    return s * np.minimum(t / 0.002, 1.0)


def bonk(sure=0.45):
    """Bloğun duvara çarpması: alçak, boğuk tok + kısa gürültü."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    f = 95 * np.exp(-t / 0.12) + 55
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09)
    g = np.random.default_rng(3).standard_normal(n) * np.exp(-t / 0.012) * 0.5
    return s + g


def tik_sesi(frek, sure=0.3):
    """Çiviye çarpma: kısa, parlak tıngırtı (kalimba benzeri)."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * frek * t) + 0.3 * np.sin(2 * np.pi * frek * 3.01 * t) * np.exp(-t / 0.02)
    return s * zarf(n, 0.0015, 0.07)


def ahsap_sesi(frek, sure=0.25):
    """Cilalı ahşap domino tıkı: çok kısa gürültü vuruşu + hızlı sönen tahta rezonansı."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    g = np.random.default_rng(int(frek)).standard_normal(n) * np.exp(-t / 0.003)
    g = np.convolve(g, np.ones(4) / 4, mode="same")
    rez = (np.sin(2 * np.pi * frek * t) * np.exp(-t / 0.035)
           + 0.5 * np.sin(2 * np.pi * frek * 2.32 * t) * np.exp(-t / 0.018)
           + 0.4 * np.sin(2 * np.pi * frek * 0.5 * t) * np.exp(-t / 0.05))
    return (0.55 * g + rez) * np.minimum(t / 0.0008, 1.0)


def cam_tik(frek, sure=0.35):
    """Cam bilyenin cam/sert yuvaya oturması: çok kısa, parlak, uyumsuz kısmili tık (ASMR)."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * frek * t) * np.exp(-t / 0.09)
         + 0.55 * np.sin(2 * np.pi * frek * 2.32 * t) * np.exp(-t / 0.045)
         + 0.3 * np.sin(2 * np.pi * frek * 4.25 * t) * np.exp(-t / 0.02)
         + 0.15 * np.sin(2 * np.pi * frek * 6.8 * t) * np.exp(-t / 0.01))
    g = np.random.default_rng(int(frek)).standard_normal(n) * np.exp(-t / 0.0015) * 0.35
    return (s + g) * np.minimum(t / 0.0007, 1.0)


def tus_sesi(frek, tik=False, sure=0.22):
    """Mekanik klavye tuşu: boğuk gövde ("thock"); tik=True ise yuvaya oturma tıkı da var."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    rng = np.random.default_rng(int(frek))
    g = np.convolve(rng.standard_normal(n), np.ones(5) / 5, mode="same") * np.exp(-t / 0.006)
    s = (0.8 * g + np.sin(2 * np.pi * frek * t) * np.exp(-t / 0.028)
         + 0.5 * np.sin(2 * np.pi * frek * 0.47 * t) * np.exp(-t / 0.04)
         + 0.3 * np.sin(2 * np.pi * frek * 2.7 * t) * np.exp(-t / 0.012))
    if tik:
        k = int(SR * 0.012)
        x = t[:n - k]
        s[k:] += 0.75 * np.sin(2 * np.pi * 3150 * x) * np.exp(-x / 0.006) + 0.5 * rng.standard_normal(n - k) * np.exp(-x / 0.0018)
    return s * np.minimum(t / 0.0007, 1.0)


def damla_sesi(frek, sure=0.35):
    """Suya düşen damla: hızla tizleşen kabarcık sesi."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    f = frek * (0.75 + 0.9 * (1 - np.exp(-t / 0.05)))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * zarf(n, 0.002, 0.06)


def su_sesi(frek, sure=0.6):
    """Dökülen su: süzülmüş gürültü + rastgele kabarcıklar; frek küçüldükçe kütle büyür."""
    n = int(SR * (sure + 0.35))
    t = np.arange(n) / SR
    rng = np.random.default_rng(int(frek))
    X = np.fft.rfft(rng.standard_normal(n))
    fr = np.fft.rfftfreq(n, 1 / SR)
    g = np.fft.irfft(X / (1 + (fr / (frek * 2.2)) ** 2) * (fr / (fr + 0.3 * frek)), n)
    g /= np.max(np.abs(g)) + 1e-9
    s = 0.8 * g * np.minimum(t / 0.03, 1) * np.exp(-np.maximum(t - 0.4 * sure, 0) / (0.35 * sure))
    for _ in range(int(16 * sure) + 6):
        b = damla_sesi(frek * rng.uniform(0.5, 1.6), 0.2)
        i = int(rng.uniform(0, sure) * SR)
        b = b[:n - i]
        s[i:i + len(b)] += 0.35 * rng.uniform(0.3, 1) * b
    return s


def ses_uret(darbe_yolu, cikti_wav, baslangic=0):
    d = json.load(open(darbe_yolu))
    fps, kare = d["fps"], d["kare"]
    sure = kare / fps
    n = int(SR * sure)
    out = np.zeros(n)

    # Pad: frekanslar 1/sure'nin tam katı => başı ile sonu kusursuz birleşir
    t = np.arange(n) / SR
    taban = 1.0 / sure
    for hedef, genlik in [(110, 0.05), (164.8, 0.035), (220, 0.03), (329.6, 0.015)]:
        f = round(hedef / taban) * taban
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * taban * t * 2)
        out += genlik * lfo * np.sin(2 * np.pi * f * t)

    def ekle(parca, kare, kazanc):
        # döngü: taşan kısım başa sarılır
        idx = (int(SR * kare / fps) + np.arange(len(parca))) % n
        np.add.at(out, idx, kazanc * parca)

    if "olaylar" in d:
        for o in d["olaylar"]:
            if o["tur"] == "zip":
                ekle(can(o["nota"], 1.5), o["kare"], 0.3)
                ekle(tok(), o["kare"], 0.45)
            elif o["tur"] == "final":
                for f in (1046.5, 1318.5, 1568.0, 523.25):  # C6 E6 G6 + C5
                    ekle(can(f, 3.0), o["kare"], 0.22)
                ekle(tok(0.7), o["kare"], 0.7)
            elif o["tur"] == "nota":
                # marimba benzeri: kısa çan + yumuşak tok, uzun notada daha uzun kuyruk
                ekle(can(o["nota"], 0.6 + o.get("uzunluk", 0.5) * 1.5), o["kare"], 0.38)
                ekle(can(o["nota"] / 2, 0.8), o["kare"], 0.12)
                ekle(tok(0.25), o["kare"], 0.18)
            elif o["tur"] == "kutu":
                ekle(kutu_sesi(o["nota"], 1.2 + o.get("uzunluk", 0.5)), o["kare"], 0.42)
            elif o["tur"] == "cam":
                ekle(cam_sesi(o["nota"], 1.4 + o.get("uzunluk", 0.5)), o["kare"], 0.42)
            elif o["tur"] == "tik":
                ekle(tik_sesi(o["nota"]), o["kare"], 0.16 * o.get("guc", 1.0))
            elif o["tur"] == "ahsap":
                ekle(ahsap_sesi(o["nota"]), o["kare"], 0.5 * o.get("guc", 1.0))
            elif o["tur"] == "cam_tik":
                ekle(cam_tik(o["nota"]), o["kare"], 0.12 * o.get("guc", 1.0))
            elif o["tur"] in ("tus", "tus_tik"):
                ekle(tus_sesi(o["nota"], o["tur"] == "tus_tik"), o["kare"], 0.4 * o.get("guc", 1.0))
            elif o["tur"] == "bonk":
                ekle(bonk(), o["kare"], 0.6)
            elif o["tur"] == "jole":
                ekle(boing(o["nota"]), o["kare"], 0.55)
            elif o["tur"] == "sikis":
                ekle(gicirti(), o["kare"], 0.4)
            elif o["tur"] == "damla":
                ekle(damla_sesi(o["nota"]), o["kare"], 0.3 * o.get("guc", 1.0))
            elif o["tur"] == "su":
                ekle(su_sesi(o["nota"], o.get("uzunluk", 0.6)), o["kare"], 0.4 * o.get("guc", 1.0))
            elif o["tur"] == "firlat":
                ekle(vuus(), o["kare"], 0.35)
    else:
        notalar = [523.25, 659.25, 783.99, 587.33]  # C5 E5 G5 D5
        for i, k in enumerate(d["darbeler"]):
            ekle(can(notalar[i % len(notalar)]), k, 0.32)
            ekle(tok(), k, 0.5)

    out = out / max(1e-9, np.max(np.abs(out))) * 0.85
    out = np.roll(out, -int(SR * baslangic / fps))  # döngüyü kaydır
    sol, sag = yanki(out)
    stereo = np.stack([sol, sag], axis=1)
    stereo = seviyele(stereo)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(cikti_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return fps


def yanki(x, sure=1.4, islak=0.22):
    """Döngüye uygun (dairesel) stereo yankı: döngü sonundaki kuyruk başa sarılır, ek yeri duyulmaz.
    Sol ve sağ kanal farklı gürültü tepkisi alır: doğal genişlik."""
    n = len(x)
    m = min(n, int(SR * sure))
    t = np.arange(m) / SR
    X = np.fft.rfft(x)
    kanallar = []
    for tohum in (11, 12):
        g = np.random.default_rng(tohum).standard_normal(m) * np.exp(-t / (sure / 5.0))
        g[: int(SR * 0.012)] = 0          # ön gecikme
        g = np.convolve(g, np.ones(6) / 6, mode="same")  # tizleri yumuşat
        ir = np.zeros(n)
        ir[:m] = g / np.sqrt(np.sum(g ** 2))
        islak_sinyal = np.fft.irfft(X * np.fft.rfft(ir), n)
        kanallar.append(x + islak * islak_sinyal / max(1e-9, np.max(np.abs(islak_sinyal))) * np.max(np.abs(x)))
    return kanallar[0], kanallar[1]


def seviyele(stereo, hedef_lufs=-14.0, tavan=0.89):
    """YouTube hedefi -14 LUFS: tüm videolar aynı seste. Ölçüm ffmpeg ebur128 ile; tepe yumuşak sınırlanır."""
    import tempfile
    # Windows açık NamedTemporaryFile'ı ikinci kez açamaz: dosyayı kapatıp sonra sil
    fd, ad = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        pcm = (np.clip(stereo / max(1e-9, np.max(np.abs(stereo))) * 0.5, -1, 1) * 32767).astype(np.int16)
        with wave.open(ad, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", ad, "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True)
    finally:
        os.remove(ad)
    olcum = [l for l in r.stderr.splitlines() if l.strip().startswith("I:")]
    lufs = float(olcum[-1].split()[1])
    kazanc = 10 ** ((hedef_lufs - lufs) / 20) * 0.5 / max(1e-9, np.max(np.abs(stereo)))
    y = stereo * kazanc
    # yumuşak sınırlayıcı: tavanın üstünü tanh ile bastır (tepe ~ -1 dBFS)
    asiri = np.abs(y) > tavan
    y[asiri] = np.sign(y[asiri]) * (tavan + (1 - tavan) * np.tanh((np.abs(y[asiri]) - tavan) / (1 - tavan)))
    return y


def main():
    p = argparse.ArgumentParser()
    p.add_argument("klasor")
    p.add_argument("--video", required=True)
    p.add_argument("--tur", type=int, default=1, help="döngüyü kaç kez tekrarla")
    p.add_argument("--baslangic", type=int, default=0,
                   help="döngüye bu kareden (0 tabanlı) başla: ilk karede hareket/merak olsun diye")
    p.add_argument("--yazi", help="videonun üstünde sürekli duran soru yazısı (döngü kesintisiz kalır)")
    p.add_argument("--yazi-y", type=float, default=0.13,
                   help="yazının dikey konumu (kadraj yüksekliğinin oranı); hareketi kapatmayacak boş alana koy")
    p.add_argument("--isik", type=float, default=isik.HEDEF,
                   help="orta bölgenin hedef parlaklığı (KALITE §14); 0 = düzeltme yok")
    p.add_argument("--imza-yok", action="store_true", help="@pixeldrop.3d kanal imzasını koyma")
    a = p.parse_args()

    wav = os.path.join(a.klasor, "ses.wav")
    fps = ses_uret(os.path.join(a.klasor, "darbeler.json"), wav, a.baslangic)
    kareler = sorted(f for f in os.listdir(a.klasor) if f.startswith("kare_") and f.endswith(".png"))
    kareler = kareler[a.baslangic:] + kareler[:a.baslangic]
    liste = os.path.join(a.klasor, "kareler.txt")
    with open(liste, "w") as f:
        for k in kareler:
            yol = os.path.abspath(os.path.join(a.klasor, k)).replace("\\", "/")
            f.write(f"file '{yol}'\nduration {1 / fps}\n")
    os.makedirs(os.path.dirname(a.video) or ".", exist_ok=True)
    vf = f"fps={fps},scale=1080:1920:flags=lanczos,unsharp=5:5:0.6"
    if a.isik:
        ornek = isik.kareler(["-f", "concat", "-safe", "0", "-i", liste])
        g, wp, doy = isik.coz(ornek, a.isik)
        s = isik.suzgec(g, wp, doy)
        vf += "," + s if s else ""
        print(f"ışık: {(ornek @ isik.LUMA).mean():.3f} -> {(isik.uygula(ornek, g, wp) @ isik.LUMA).mean():.3f} (gama {g:.2f})")
    if a.yazi:
        yazi_dosya = os.path.join(a.klasor, "yazi.txt").replace("\\", "/")
        with open(yazi_dosya, "w", newline="\n") as f:  # Windows CRLF yazmasın: drawtext \r'yi satır sayar
            f.write(a.yazi.replace("\\n", "\n"))
        vf += (f",drawtext=fontfile={YAZI_FONT}:textfile={yazi_dosya}:fontsize=78:fontcolor=white"
               ":borderw=7:bordercolor=black@0.55:shadowx=0:shadowy=6:shadowcolor=black@0.35"
               f":text_align=C:x=(w-text_w)/2:y=h*{a.yazi_y}:line_spacing=14")
    if not a.imza_yok:
        # kanal imzası: sorunun hemen üstünde küçük ve yarı saydam (marka hatırlanırlığı; hareketi kapatmaz)
        imza_y = f"max(h*{a.yazi_y}-50\\,20)" if a.yazi else "h*0.05"
        vf += (f",drawtext=fontfile={YAZI_FONT}:text='@pixeldrop.3d':fontsize=34:fontcolor=white@0.72"
               f":borderw=3:bordercolor=black@0.35:x=(w-text_w)/2:y={imza_y}")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-stream_loop", str(a.tur - 1), "-f", "concat", "-safe", "0", "-i", liste,
        "-stream_loop", str(a.tur - 1), "-i", wav,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p",
        # AAC sıkıştırması tepeyi yükseltir: sınırlayıcı payı bırakır (tepe ≤ -1 dBFS)
        "-af", "lowpass=f=14000,volume=2dB,alimiter=limit=0.60:level=0:attack=1:release=25",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
        a.video,
    ]
    subprocess.run(cmd, check=True)
    print("Hazır:", a.video)


if __name__ == "__main__":
    main()
