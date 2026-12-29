"""
Render karelerini filme çevirir: orkestra müziği + ses tasarımı + film görünümü (parıltı, renk, gren).

    /opt/studyo/ortam/bin/python film/film_montaj.py cikti/tekne --video cikti/tekne.mp4 --an 2.58

--an: sürprizin olduğu saniye; müzik, sessizlik ve alçak darbe ona göre kurulur.
"""
import argparse
import glob
import subprocess

import numpy as np
import pretty_midi
import pyloudnorm
import soundfile as sf
from pedalboard import Compressor, HighpassFilter, Pedalboard, Reverb

SR, FPS = 48000, 24
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"


def muzik(sure, an, gecici):
    pm = pretty_midi.PrettyMIDI()

    def calgi(ad, notalar):
        c = pretty_midi.Instrument(pretty_midi.instrument_name_to_program(ad))
        c.notes = [pretty_midi.Note(g, pretty_midi.note_name_to_number(n), max(0, b), s) for n, b, s, g in notalar]
        pm.instruments.append(c)

    # Önce: masum, seyrek piyano + kontrbas. Sürprizden yarım saniye önce her şey susar.
    sus = an - 0.45
    calgi("Acoustic Grand Piano", [("A4", 0.10, sus, 62), ("E5", 0.62, sus, 55), ("C5", 1.14, sus, 58), ("B4", 1.66, sus, 50)])
    calgi("Contrabass", [("A1", 0.0, sus, 60)])
    # Sonra: yaylılar, koro, timpani ve bakır, hafif uyumsuz bir akor
    calgi("String Ensemble 1", [(n, an, sure, 96) for n in ("A2", "E3", "F3", "C4")] + [("G#4", an + 0.9, sure, 84)])
    calgi("Choir Aahs", [(n, an + 0.3, sure, 78) for n in ("A3", "E4", "F4")])
    calgi("Timpani", [("A2", an, an + 1.5, 120), ("A2", an + 1.35, an + 2, 85)])
    calgi("French Horn", [("A2", an + 0.05, sure, 92), ("E3", an + 0.05, sure, 80)])
    pm.write(f"{gecici}.mid")
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.6", "-r", str(SR), "-F", f"{gecici}.wav", SF2, f"{gecici}.mid"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sf.read(f"{gecici}.wav", always_2d=True)[0].astype(np.float32)


def suzgec_gurultu(n, dusuk, yuksek, tohum):
    r = np.random.default_rng(tohum)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.fft.rfft(r.standard_normal((n, 2)), axis=0)
    g *= (np.exp(-(f / yuksek) ** 2) * (1 - np.exp(-(f / dusuk) ** 2)))[:, None]
    x = np.fft.irfft(g, n, axis=0)
    return x / np.abs(x).max()


def ses(sure, an, gecici):
    n = int(sure * SR)
    t = np.arange(n) / SR
    m = muzik(sure, an, gecici)[:n]
    m = np.pad(m, ((0, n - len(m)), (0, 0)))
    m = Pedalboard([HighpassFilter(30), Reverb(room_size=0.8, wet_level=0.28, dry_level=0.8)])(m.T, SR).T
    m /= np.abs(m).max()
    # Su: yavaşça kabaran dalga sesi
    dalga = suzgec_gurultu(n, 200, 1400, 1) * (0.035 + 0.02 * np.sin(2 * np.pi * 0.42 * t))[:, None]
    # Alçak darbe: 90 Hz'den 32 Hz'e düşen sinüs
    u = np.clip(t - an, 0, None)
    faz = 2 * np.pi * np.cumsum(32 + 58 * np.exp(-u / 0.25)) / SR
    darbe = (np.sin(faz) * (t >= an) * np.minimum(u / 0.004, 1) * np.exp(-u / 0.9))[:, None]
    # Sürprize doğru yükselen hava
    yuks = suzgec_gurultu(n, 500, 5000, 2) * (np.clip(1 - (an - t) / 0.9, 0, 1) ** 3 * (t < an))[:, None] * 0.25
    x = 0.75 * m + dalga + 0.75 * darbe + yuks
    x *= np.minimum(1, (sure - t) / 0.25)[:, None]
    return bitir(x, f"{gecici}-son.wav")


def bitir(x, yol):
    """Son ses işlemi: kompresör, -14 LUFS (YouTube hedefi), tepe -2 dB'yi geçmesin."""
    x = Pedalboard([Compressor(threshold_db=-16, ratio=2.5, attack_ms=8, release_ms=160)])(x.astype(np.float32).T, SR).T
    olcer, tavan = pyloudnorm.Meter(SR), 10 ** (-2 / 20)
    for _ in range(4):
        x = x * 10 ** ((-14 - olcer.integrated_loudness(x.astype(float))) / 20)
        x = np.where(np.abs(x) > 0.6, np.sign(x) * (0.6 + (tavan - 0.6) * np.tanh((np.abs(x) - 0.6) / (tavan - 0.6))), x)
    sf.write(yol, x, SR)
    return yol


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kareler")
    p.add_argument("--video", required=True)
    p.add_argument("--an", type=float, default=2.58)
    p.add_argument("--ses", help="hazır ses dosyası; verilirse müzik üretilmez")
    a = p.parse_args()
    adet = len(glob.glob(f"{a.kareler}/k*.png"))
    wav = a.ses or ses(adet / FPS, a.an, f"{a.kareler}/ses")
    # Parıltı (parlak yerler bulanıklaşıp eklenir), sıcak ışık/soğuk gölge, köşe karartma, gren
    suz = ("[0:v]format=gbrp,scale=1080:1920:flags=lanczos,split[a][b];"
           "[b]curves=all='0/0 0.6/0 1/1',gblur=sigma=26[p];"
           "[a][p]blend=all_mode=screen:all_opacity=0.55,"
           "colorbalance=rs=-0.03:bs=0.05:rh=0.05:bh=-0.04,"
           "curves=all='0/0.012 0.25/0.23 0.75/0.79 1/1',vignette=PI/5,"
           "unsharp=5:5:0.4,tpad=stop_mode=clone:stop_duration=3,noise=alls=4:allf=t,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{a.kareler}/k%04d.png", "-i", wav,
                    "-filter_complex", suz, "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-crf", "22", "-maxrate", "18M", "-bufsize", "24M", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", a.video], check=True)
    print(a.video)


if __name__ == "__main__":
    main()
