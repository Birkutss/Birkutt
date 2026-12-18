"""Koddan üretilen telifsiz ses: hafif lo-fi ritim + efektler.

muzik_olustur(sure, olaylar, yol) -> WAV yazar.
olaylar: [(saniye, "pop" | "whoosh"), ...]
"""
import wave

import numpy as np

SR = 44100
BPM = 100
BEAT = 60 / BPM


def _env(n, atk=0.005, rel=0.2):
    t = np.arange(n) / SR
    a = np.clip(t / atk, 0, 1)
    r = np.exp(-t / rel)
    return a * r


def _kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 18) + 45
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9) * 0.9


def _hat(rng):
    n = int(0.05 * SR)
    x = rng.standard_normal(n)
    x = np.diff(x, prepend=0)          # yüksek geçiren
    return x * np.exp(-np.arange(n) / SR * 80) * 0.12


def _pad(freqs, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) for f in freqs)
    env = np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 0.4)
    return s / len(freqs) * env * 0.16


def _pop():
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 500
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45) * 0.35


def _whoosh(rng):
    n = int(0.35 * SR)
    x = rng.standard_normal(n)
    # yumuşatılmış gürültü, yükselip alçalan
    k = np.ones(30) / 30
    x = np.convolve(x, k, mode="same")
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return x * env * 0.5


def _add(buf, sig, at):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def muzik_olustur(sure, olaylar, yol, tohum=7):
    rng = np.random.default_rng(tohum)
    n = int(sure * SR) + SR
    mus = np.zeros(n)
    # Akorlar: Am - F - C - G (her biri 2 ölçü = 8 vuruş)
    akorlar = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63),
               (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]
    bar = 4 * BEAT
    t, k = 0.0, 0
    while t < sure:
        _add(mus, _pad(akorlar[k % 4], 2 * bar), t)
        t += 2 * bar
        k += 1
    kick, b = _kick(), 0
    t = 0.0
    while t < sure:
        if b % 4 in (0, 2):
            _add(mus, kick, t)
        _add(mus, _hat(rng), t + BEAT / 2)
        t += BEAT
        b += 1
    sfx = np.zeros(n)
    for at, kind in olaylar:
        _add(sfx, _pop() if kind == "pop" else _whoosh(rng), at)
    out = mus[: int(sure * SR)] * 0.55 + sfx[: int(sure * SR)]
    # son 0.6 sn sönsün
    fo = int(0.6 * SR)
    out[-fo:] *= np.linspace(1, 0, fo)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.89
    pcm = (out * 32767).astype(np.int16)
    st = np.stack([pcm, pcm], axis=1)
    with wave.open(str(yol), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(st.tobytes())
