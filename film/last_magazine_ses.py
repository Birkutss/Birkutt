"""
Last Magazine açılış sahnesinin sesi: karanlık uğultu, servo, lamba, kapı darbeleri, alçak yaylılar.

    /opt/studyo/ortam/bin/python film/last_magazine_ses.py cikti/lm.wav
"""
import subprocess
import sys

import numpy as np
import pretty_midi
import soundfile as sf
from pedalboard import HighpassFilter, LowpassFilter, Pedalboard, Reverb

from bw01_ses import ekle, patlama
from film_montaj import SF2, SR, bitir, suzgec_gurultu

# Zamanlar film/last_magazine.py ile aynı kareler
GOZ, KALK, LAMBA, DON, DARBE = 22 / 24, (44 / 24, 70 / 24), 84 / 24, (120 / 24, 144 / 24), (170 / 24, 206 / 24)
SURE = 10.0


def muzik(gecici):
    pm = pretty_midi.PrettyMIDI()
    ad = pretty_midi.instrument_name_to_program

    def calgi(prog, notalar):
        c = pretty_midi.Instrument(prog)
        c.notes = [pretty_midi.Note(g, pretty_midi.note_name_to_number(n), b, s) for n, b, s, g in notalar]
        pm.instruments.append(c)
    # Hüzünlü iki-üç nota (robotun teması), sonra darbeyle bakır üflemeliler
    calgi(ad("Contrabass"), [("D1", 0.0, 7.0, 62), ("D2", 3.4, 7.0, 66), ("C#1", DARBE[0], DARBE[1], 104), ("C1", DARBE[1], SURE, 116)])
    calgi(ad("Cello"), [("A2", 3.5, 5.0, 74), ("F2", 5.0, 6.2, 78), ("E2", 6.2, 7.05, 84)])
    calgi(ad("Electric Piano 1"), [("A4", 1.0, 2.6, 46), ("F5", 1.45, 3.0, 40), ("E5", 2.5, 4.2, 42)])
    calgi(ad("Trombone"), [("D2", DARBE[0], DARBE[0] + 1.2, 108), ("G#2", DARBE[0], DARBE[0] + 1.2, 100), ("C2", DARBE[1], SURE, 122), ("F#2", DARBE[1], SURE, 118), ("C3", DARBE[1], SURE, 112)])
    calgi(ad("Taiko Drum"), [("A1", d + q, d + q + 0.5, v) for d in DARBE for q, v in ((0, 127),)] + [("D2", DARBE[1] + 0.75 + 0.375 * i, DARBE[1] + 1 + 0.375 * i, 88 + 10 * i) for i in range(3)])
    pm.write(f"{gecici}.mid")
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.6", "-r", str(SR), "-F", f"{gecici}.wav", SF2, f"{gecici}.mid"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sf.read(f"{gecici}.wav", always_2d=True)[0]


def zarf(n, atak, birak):
    t = np.arange(n) / SR
    return np.minimum(1, t / atak) * np.minimum(1, (n / SR - t) / birak)


def servo(sure, f0, f1):
    """Paslı motor: yükselip alçalan vızıltı, üstünde sürtünme."""
    n = int(sure * SR)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * np.sin(np.pi * t / sure) ** 0.7
    faz = 2 * np.pi * np.cumsum(f) / SR
    s = sum(np.sin(faz * h) / h ** 1.2 for h in (1, 2, 3, 5)) * (0.75 + 0.25 * np.sin(2 * np.pi * 31 * t))
    surt = suzgec_gurultu(n, 900, 4200, 21)[:, 0] * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t))
    return (0.6 * s + 0.3 * surt) * zarf(n, 0.05, 0.12)


def metal(frek, sure, sonum=1.0):
    t = np.arange(int(sure * SR)) / SR
    return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t / (sonum * s)) * a for i, (f, s, a) in enumerate(frek))


def main(cikti):
    n = int(SURE * SR)
    t = np.arange(n) / SR
    m = muzik(cikti[:-4] + "-muzik")[:n]
    m = np.pad(m, ((0, n - len(m)), (0, 0)))
    x = 0.55 * m / np.abs(m).max()
    # Oda uğultusu ve uzak rüzgâr
    x += suzgec_gurultu(n, 30, 140, 3) * 0.16 + suzgec_gurultu(n, 250, 900, 4) * (0.022 + 0.012 * np.sin(1.3 * t))[:, None]
    # Göz: iki elektrik cızırtısı, sonra yükselen ton
    for a, s, g in ((GOZ, 0.08, 0.20), (GOZ + 5 / 24, 0.06, 0.15), (GOZ + 9 / 24, 0.12, 0.2)):
        k = int(s * SR)
        ekle(x, np.sign(np.sin(2 * np.pi * 100 * np.arange(k) / SR)) * suzgec_gurultu(k, 1500, 8000, 9)[:, 0] * zarf(k, 0.003, 0.03), a, g, 0.2)
    k = int(1.1 * SR)
    tt = np.arange(k) / SR
    ekle(x, np.sin(2 * np.pi * np.cumsum(180 + 420 * (1 - np.exp(-tt / 0.35))) / SR) * zarf(k, 0.25, 0.7), GOZ + 9 / 24, 0.05, 0.2)
    ekle(x, servo(KALK[1] - KALK[0], 95, 190), KALK[0], 0.13, 0.1)
    ekle(x, metal(((410, .05, 1), (1130, .03, .6)), 0.3), KALK[1], 0.16, 0.1)
    # Lamba: şalter, sonra şebeke vınlaması
    for a, g in ((0, 0.24), (4 / 24, 0.15), (6 / 24, 0.19)):
        ekle(x, metal(((96, .22, 1), (233, .10, .7), (1460, .03, .5)), 0.7), LAMBA + a, g, -0.3)
    ac = np.clip((t - LAMBA - 0.25) / 0.05, 0, 1) * (1 - np.clip((t - DARBE[0]) / 0.05, 0, 1))
    x += (0.013 * ac * (np.sin(2 * np.pi * 100 * t) + 0.6 * np.sin(2 * np.pi * 200 * t) + 0.3 * np.sin(2 * np.pi * 300 * t)))[:, None]
    ekle(x, servo(DON[1] - DON[0], 80, 150), DON[0], 0.11, 0.0)
    # Darbeden önce kısa sessizlik: gerilim
    x *= (1 - 0.8 * np.clip((t - (DARBE[0] - 0.42)) / 0.2, 0, 1) * (t < DARBE[0]))[:, None]
    # Kapı
    kapi = ((41, .9, 1.0), (58, .7, .9), (97, .6, .6), (151, .5, .45), (239, .4, .3), (377, .28, .2), (611, .2, .12))
    for d, g in zip(DARBE, (0.62, 0.95)):
        ekle(x, metal(kapi, 2.6, 1.0 if g < 0.9 else 1.3), d, 0.55 * g)
        ekle(x, patlama(int(d * 100), 1.8), d, 0.95 * g)
        k = int(1.5 * SR)
        ekle(x, suzgec_gurultu(k, 60, 1800, int(d * 9))[:, 0] * np.exp(-np.arange(k) / SR / 0.5), d + 0.02, 0.32 * g, -0.4)
        r = np.random.default_rng(int(d * 10))
        for _ in range(int(60 * g)):   # dökülen moloz ve zıplayan kovanlar
            f = r.uniform(2300, 6800)
            ekle(x, metal(((f, .035, 1), (f * 1.51, .02, .5)), 0.16), d + 0.12 + r.gamma(2.0, 0.24), r.uniform(0.008, 0.035), r.uniform(-0.8, 0.8))
    # Bükülen metal iniltisi ve dışarıdaki ateş
    k = int((SURE - DARBE[1] - 0.25) * SR)
    tt = np.arange(k) / SR
    f = 150 + 70 * np.sin(5.0 * tt) * np.exp(-tt / 0.8) - 38 * tt
    ekle(x, sum(np.sin(2 * np.pi * h * np.cumsum(f) / SR) / h for h in (1, 2, 3, 4, 6)) * zarf(k, 0.12, 0.6), DARBE[1] + 0.22, 0.085, -0.3)
    ates = np.clip((t - DARBE[0]) / 0.1, 0, 1) * (0.05 + 0.09 * (t > DARBE[1]))
    x += suzgec_gurultu(n, 80, 1100, 14) * ates[:, None]
    x = Pedalboard([HighpassFilter(26), LowpassFilter(14000), Reverb(room_size=0.8, damping=0.5, wet_level=0.2, dry_level=0.85)])(x.astype(np.float32).T, SR).T
    x = x * np.minimum(1, (SURE - t) / 0.12)[:, None]
    print(bitir(x, cikti))


if __name__ == "__main__":
    main(sys.argv[1])
