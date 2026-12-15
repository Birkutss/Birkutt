"""
Pebbleton montaj: render kareleri -> 1080x1920 Shorts videosu + İngilizce altyazı + koddan sentezlenmiş ses.

Ses tamamen burada üretilir (telif riski yok):
  müzik    : Karplus-Strong ile tıngırdatılan neşeli ukulele benzeri melodi
  bip      : lamba değişimi
  fren     : lastik cıyaklaması
  scooter  : elektrikli vızıltı, soldan sağa geçer (Doppler + stereo kaydırma)
  korna    : "meep meep"
  guvercin : guruldama

Kullanım:
    python3 pebbleton/montaj.py cikti/p01 pebbleton/bolum_01.json --video videolar/pebbleton-01-acilis.mp4
"""
import argparse
import json
import os
import subprocess
import tempfile
import wave

import numpy as np

SR = 48000
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"


# ----------------------------------------------------------------------------- ses

def zarf(n, atak, sonum):
    t = np.arange(n) / SR
    return np.minimum(t / max(atak, 1e-4), 1.0) * np.exp(-t / sonum)


def pluck(frek, sure=0.9, parlaklik=0.5, tohum=0):
    """Karplus-Strong tel sesi."""
    n = int(SR * sure)
    p = max(2, int(SR / frek))
    rng = np.random.default_rng(tohum)
    buf = rng.uniform(-1, 1, p)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = parlaklik * buf[i % p] + (1 - parlaklik) * 0.996 * buf[(i + 1) % p]
    return out * zarf(n, 0.002, sure / 2.5)


def nota(ad):
    isim = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
    return 440.0 * 2 ** ((isim[ad[0]] + 12 * (int(ad[-1]) - 4)) / 12)


def muzik(sure):
    """120 BPM, C majör, zıplayan basit melodi + bas. Süreye kadar döner."""
    bpm = 120
    vurus = 60 / bpm / 2  # sekizlik
    melodi = ["E5", "G5", "C5", "G5", "A5", "G5", "E5", "D5",
              "C5", "E5", "G4", "E5", "F5", "E5", "D5", "G4"]
    bas = ["C3", "C3", "A2", "A2", "F2", "F2", "G2", "G2"]
    n = int(SR * sure)
    L = np.zeros(n)
    i = 0
    t = 0.0
    while t < sure:
        f = nota(melodi[i % len(melodi)])
        s = pluck(f, 0.5, 0.45, tohum=i)
        a = int(t * SR)
        L[a:a + len(s)] += 0.22 * s[: max(0, n - a)]
        if i % 4 == 0:
            b = pluck(nota(bas[(i // 4) % len(bas)]) * 2, 1.0, 0.6, tohum=100 + i)
            L[a:a + len(b)] += 0.28 * b[: max(0, n - a)]
        i += 1
        t += vurus
    return L


def bip(frek):
    n = int(SR * 0.14)
    t = np.arange(n) / SR
    return 0.35 * np.sin(2 * np.pi * frek * t) * zarf(n, 0.003, 0.06)


def fren():
    n = int(SR * 0.7)
    t = np.arange(n) / SR
    f = 1900 + 120 * np.sin(2 * np.pi * 23 * t) - 500 * t
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    g = np.random.default_rng(1).standard_normal(n) * 0.3
    return 0.18 * (s + g) * np.sin(np.pi * t / 0.7) ** 0.5


def korna():
    def bir(n_sure):
        n = int(SR * n_sure)
        t = np.arange(n) / SR
        s = np.sign(np.sin(2 * np.pi * 415 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 523 * t)) * 0.5
        s = np.convolve(s, np.ones(12) / 12, mode="same")
        return s * zarf(n, 0.005, 1.0) * np.minimum(1, (n_sure - t) / 0.02)
    a, b = bir(0.16), bir(0.22)
    bosluk = np.zeros(int(SR * 0.06))
    return 0.22 * np.concatenate([a, bosluk, b])


def guvercin():
    n = int(SR * 0.9)
    t = np.arange(n) / SR
    f = 320 - 60 * t
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t))
    return 0.3 * s * np.sin(np.pi * t / 0.9) ** 2


def scooter(sure):
    """Stereo vızıltı, soldan sağa (Doppler)."""
    n = int(SR * sure)
    t = np.arange(n) / SR
    x = -1 + 2 * t / sure                          # -1 sol ... +1 sağ
    yakin = np.exp(-(x / 0.35) ** 2)
    f = 180 * (1 + 0.12 * -np.tanh(x * 3))         # yaklaşırken tiz, uzaklaşırken pes
    faz = 2 * np.pi * np.cumsum(f) / SR
    s = (2 * ((faz / (2 * np.pi)) % 1) - 1) * 0.5 + 0.5 * np.sin(2 * faz)
    s = np.convolve(s, np.ones(20) / 20, mode="same")
    genlik = 0.05 + 0.22 * yakin
    sol = s * genlik * np.sqrt((1 - x) / 2)
    sag = s * genlik * np.sqrt((1 + x) / 2)
    return np.stack([sol, sag], axis=1)


def ses_uret(olay_yolu, sure, cikti):
    d = json.load(open(olay_yolu))
    fps = d["fps"]
    n = int(SR * sure)
    st = np.zeros((n, 2))
    m = muzik(sure) * 0.8
    st[:, 0] += m
    st[:, 1] += m

    def ekle(sinyal, kare):
        a = int(kare / fps * SR)
        if a >= n:
            return
        if sinyal.ndim == 1:
            sinyal = np.stack([sinyal, sinyal], axis=1)
        b = min(n, a + len(sinyal))
        st[a:b] += sinyal[: b - a]

    for o in d["olaylar"]:
        s = o["ses"]
        if s == "bip":
            ekle(bip(o["frek"]), o["kare"])
        elif s == "fren":
            ekle(fren(), o["kare"])
        elif s == "korna":
            ekle(korna(), o["kare"])
        elif s == "guvercin":
            ekle(guvercin(), o["kare"])
        elif s == "scooter":
            ekle(scooter((o["bitis"] - o["kare"]) / fps), o["kare"])

    # yumuşak giriş/çıkış, tavan
    sol = int(0.05 * SR)
    st[:sol] *= np.linspace(0, 1, sol)[:, None]
    st[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
    st /= max(1.0, np.abs(st).max() / 0.9)
    with wave.open(cikti, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


# ----------------------------------------------------------------------------- altyazı

def _kacis(m):
    return m.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def altyazi_filtresi(altyazilar):
    """Her satır ayrı drawtext; 'vurgu' satırı sarı. Giriş anında küçük 'pop' büyümesi."""
    f = []
    for a in altyazilar:
        bas, bit = a["bas"], a["bit"]
        satirlar = a["satirlar"]
        y0 = 1420 - (len(satirlar) - 1) * 55
        for i, satir in enumerate(satirlar):
            vurgu = i in a.get("vurgu", [])
            boy = int(min(84 if vurgu else 64, 940 / (0.66 * max(1, len(satir)))))
            pop = f"{boy}*(1+0.18*max(0\\,1-(t-{bas})/0.12))"
            f.append(
                "drawtext=fontfile={font}:text='{txt}':fontcolor={renk}:fontsize='{pop}'"
                ":borderw=9:bordercolor=0x111111:shadowx=0:shadowy=6:shadowcolor=0x00000088"
                ":x=(w-text_w)/2:y={y}-text_h/2:enable='between(t\\,{a}\\,{b})'".format(
                    font=FONT, txt=_kacis(satir), renk="0xFFD23F" if vurgu else "white",
                    pop=pop, y=y0 + i * 110, a=bas, b=bit)
            )
    return ",".join(f)


def etiket_filtresi(etiket):
    """Sol üstte dizi etiketi: 'PEBBLETON · S1E1' (yarı saydam kutu)."""
    if not etiket:
        return ""
    return ("drawtext=fontfile={f}:text='{t}':fontcolor=white:fontsize=38:box=1:boxcolor=0x111111AA:boxborderw=18"
            ":x=48:y=150,").format(f=FONT, t=_kacis(etiket))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kareler")
    p.add_argument("bolum_json", help="altyazılar ve başlık bilgisi")
    p.add_argument("--video", required=True)
    a = p.parse_args()

    bolum = json.load(open(a.bolum_json))
    olay = os.path.join(a.kareler, "olaylar.json")
    fps = json.load(open(olay))["fps"]
    adet = len([f for f in os.listdir(a.kareler) if f.startswith("k") and f.endswith(".png")])
    sure = adet / fps

    os.makedirs(os.path.dirname(os.path.abspath(a.video)), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "ses.wav")
        ses_uret(olay, sure, wav)
        fc = (
            "[0:v]scale=1080:1920:flags=lanczos,split[a][b];"
            "[b]curves=all='0/0 0.62/0 1/1',gblur=sigma=22[g];"
            "[a][g]blend=all_mode=screen:all_opacity=0.32,"
            "eq=saturation=1.07:contrast=1.03,vignette=angle=PI/5.5,"
            + etiket_filtresi(bolum.get("etiket"))
            + altyazi_filtresi(bolum["altyazilar"]) + "[v]"
        )
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", os.path.join(a.kareler, "k%04d.png"),
            "-i", wav,
            "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            a.video,
        ], check=True)
    print("yazıldı:", a.video, f"({sure:.1f} sn)")


if __name__ == "__main__":
    main()
