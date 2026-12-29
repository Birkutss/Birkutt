"""
Burn Window, Bölüm 1 deneme sahnesinin sesi: aksiyon müziği, motor, lazer, patlama, kapı.

    /opt/studyo/ortam/bin/python film/bw01_ses.py cikti/bw01.wav
"""
import subprocess
import sys

import numpy as np
import pretty_midi
import soundfile as sf
from pedalboard import HighpassFilter, Pedalboard, Reverb

from film_montaj import SF2, SR, bitir, suzgec_gurultu

FPS, KARE, KESME, KAPI_KARE = 24, 100, 46, 88
ISABET = [9, 17, 25, 33, 41, 52, 61, 70, 79]   # bw01_kovalamaca.VURUS ile aynı
KUYRUK = 0.9                                    # son karede donup sesin sönmesi için
SURE = KARE / FPS + KUYRUK
KAPAN = (KAPI_KARE + 3) / FPS


def muzik(gecici):
    pm = pretty_midi.PrettyMIDI()

    def calgi(prog, notalar, davul=False):
        c = pretty_midi.Instrument(prog, is_drum=davul)
        c.notes = [pretty_midi.Note(int(g), n if isinstance(n, int) else pretty_midi.note_name_to_number(n), b, s) for n, b, s, g in notalar]
        pm.instruments.append(c)

    ad = pretty_midi.instrument_name_to_program
    v = 60 / 150 / 4   # 150 BPM, onaltılık
    n = int(KAPAN / v)
    dizi = ["D3", "D3", "F3", "D3", "D3", "A3", "D3", "G3", "D3", "D3", "F3", "D3", "Bb3", "A3", "F3", "E3"]
    calgi(ad("String Ensemble 1"), [(dizi[i % 16], i * v, i * v + v * 0.7, 88 + 22 * (i % 4 == 0)) for i in range(n)])
    calgi(ad("Cello"), [(dizi[i % 16].replace("3", "2"), i * v, i * v + v * 0.8, 105) for i in range(n)])
    calgi(ad("Taiko Drum"), [("D2" if i % 8 else "A1", i * v, i * v + 0.4, 124 if i % 8 == 0 else 96) for i in range(n) if i % 16 in (0, 3, 6, 8, 11, 14)])
    calgi(ad("French Horn"), [("D3", KESME / FPS, KAPAN, 112), ("A3", KESME / FPS, KAPAN, 104), ("Bb3", KESME / FPS + 0.8, KAPAN, 108)])
    calgi(ad("Trombone"), [("D2", KESME / FPS, KAPAN, 110)])
    calgi(ad("Contrabass"), [("D1", KAPAN + 0.1, SURE, 100)])
    pm.write(f"{gecici}.mid")
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.6", "-r", str(SR), "-F", f"{gecici}.wav", SF2, f"{gecici}.mid"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sf.read(f"{gecici}.wav", always_2d=True)[0]


def ekle(x, s, an, guc, pan=0.0):
    i = int(an * SR)
    s = s[: len(x) - i]
    x[i:i + len(s), 0] += s * guc * np.sqrt((1 - pan) / 2) * 1.41
    x[i:i + len(s), 1] += s * guc * np.sqrt((1 + pan) / 2) * 1.41


def lazer():
    t = np.arange(int(0.28 * SR)) / SR
    f = 260 + 2600 * np.exp(-t / 0.05)
    faz = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(faz) + 0.5 * np.sign(np.sin(faz * 0.5))) * np.exp(-t / 0.09)


def patlama(tohum, sure=0.9):
    n = int(sure * SR)
    t = np.arange(n) / SR
    g = suzgec_gurultu(n, 40, 2600, tohum)[:, 0] * np.exp(-t / 0.16)
    return 1.3 * g + np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t / 0.05)) / SR) * np.exp(-t / 0.22)


def main(cikti):
    n = int(SURE * SR)
    t = np.arange(n) / SR
    m = muzik(cikti[:-4] + "-muzik")[:n]
    m = np.pad(m, ((0, n - len(m)), (0, 0)))
    m *= np.where(t < KAPAN, 1, np.exp(-(t - KAPAN) / 0.25))[:, None] / np.abs(m).max()
    x = 0.8 * m
    # Motor: devri değişen testere dişi + rüzgâr; kapı kapanınca kesilir
    acik = np.where(t < KAPAN, 1, np.exp(-(t - KAPAN) / 0.05))
    f = 95 + 12 * np.sin(3.1 * t) + 25 * (t > KESME / FPS)
    faz = np.cumsum(f) / SR
    motor = sum(np.sin(2 * np.pi * faz * h) / h for h in range(1, 9)) * 0.055
    x += (motor * acik)[:, None] + suzgec_gurultu(n, 300, 3000, 5) * (0.10 * acik)[:, None]
    r = np.random.default_rng(4)
    for i, k in enumerate(ISABET):
        pan = -0.6 if i % 2 == 0 else 0.6
        ekle(x, lazer(), (k - 6) / FPS, 0.20, -pan)
        ekle(x, patlama(int(r.integers(1000))), k / FPS, 0.42, pan)
    # Kapı: alçak, metalik ve uzun
    tk = np.arange(int(1.6 * SR)) / SR
    metal = sum(np.sin(2 * np.pi * fr * tk) * np.exp(-tk / s) for fr, s in ((61, .7), (143, .5), (227, .4), (391, .25), (633, .15)))
    ekle(x, 0.45 * metal + 1.1 * patlama(77, 1.6), KAPAN, 0.85)
    x = Pedalboard([HighpassFilter(28), Reverb(room_size=0.55, wet_level=0.14, dry_level=0.9)])(x.astype(np.float32).T, SR).T
    x = x * np.minimum(1, (SURE - t) / 0.2)[:, None]
    print(bitir(x, cikti))


if __name__ == "__main__":
    main(sys.argv[1])
