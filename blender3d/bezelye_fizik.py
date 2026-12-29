"""
Bezelyeden dev kabağa: eğimli olukta, küçük tümseklerin arkasında bekleyen toplar. Her top bir öncekinin 1,6 katı.

Yuvarlanan top (atalet 7/5), tümsek potansiyeli, esnek olmayan merkezi çarpışma. Zincir tek seferde SI biriminde çözülür;
topların tümseği aşıp aşmadığı hesaptan çıkar. kontrol(): bezelye doğrudan kabağa çarpsa kabak yerinden oynamaz.
"""
import math

import numpy as np
from numba import njit

ORAN = 1.6
N = 12
H = 0.008 * ORAN ** np.arange(N)          # çaplar (m): bezelye 8 mm, dev kabak 1,4 m
ALFA = math.radians(21)
CC = 5.2                                  # n. topun tepeden uzaklığı = CC * çap
TB, TG, TD = 0.120, 0.24, 0.42            # tümsek: yükseklik, genişlik, topun merkezine uzaklık (çap birimi)
E = 0.72                                  # çarpışma esnekliği
G = 9.81
SUR = 0.02                                # yuvarlanma direnci (ivme / g)


@njit(cache=True)
def egim(s, h0, n):
    """Yol yüksekliğinin s'ye göre türevi (dik doğrultuda, aşağı yön +s)."""
    d = -math.sin(ALFA)
    for i in range(n):
        h = h0 * ORAN ** i
        u = (s - (CC + TD) * h) / (TG * h)
        if abs(u) < 5:
            d += -2 * u / (TG * h) * TB * h * math.exp(-u * u)
    return d


def yol(s):
    """Tümsek yüksekliği (yol çizgisine dik)."""
    h = H[:, None]
    return (TB * h * np.exp(-((np.atleast_1d(s)[None] - (CC + TD) * h) / (TG * h)) ** 2)).sum(0)


@njit(cache=True)
def coz(s, v, m, h, n, h0, dt, adim, kayit):
    """Bütün topları birlikte ilerletir; her kayit adımda bir konumları yazar. vur[i]: i'nin ilk vurulduğu an."""
    M = len(s)
    out = np.zeros((adim // kayit + 1, M))
    vur = np.full(M, -1.0)
    hiz = np.zeros(M)
    for a in range(adim):
        if a % kayit == 0:
            out[a // kayit] = s
        for i in range(M):
            f = -5 / 7 * G * egim(s[i], h0, n)
            if abs(v[i]) > 1e-4 * math.sqrt(G * h[i]):
                f -= math.copysign(SUR * G, v[i]) + 0.25 * v[i] * math.sqrt(G / h[i])
            elif abs(f) < SUR * G:
                v[i] = 0.0
                continue
            v[i] += f * dt
        for i in range(M):
            s[i] += v[i] * dt
        for i in range(M - 1):
            ara = math.sqrt(h[i] * h[i + 1])
            if s[i + 1] - s[i] < ara and v[i] > v[i + 1]:
                b = v[i] - v[i + 1]
                if vur[i + 1] < 0:
                    vur[i + 1] = a * dt
                    hiz[i + 1] = v[i]
                p = (1 + E) * b * m[i] * m[i + 1] / (m[i] + m[i + 1])
                v[i] -= p / m[i]
                v[i + 1] += p / m[i + 1]
            if s[i + 1] - s[i] < ara:
                s[i] = s[i + 1] - ara
    return out, vur, hiz


def denge(h):
    """Tümseğin arkasındaki denge noktası (çap h)."""
    a, b = (CC - 0.6) * h, (CC + TD - 0.7071 * TG) * h
    for _ in range(80):
        c = (a + b) / 2
        if egim(c, H[0], N) < 0:
            a = c
        else:
            b = c
    return (a + b) / 2


def zincir(v0=0.55, sure=None, dt=2e-5, kayit=50):
    """v0: bezelyenin ilk hızı (kök(g h) katı). Dönüş: zaman, konum[t, top], ilk vuruş anları."""
    s = np.array([denge(h) for h in H])
    v = np.zeros(N)
    v[0] = v0 * math.sqrt(G * H[0])
    o, vur, hiz = coz(s, v, H ** 3, H, N, H[0], dt, int((sure or 12) / dt), kayit)
    return np.arange(len(o)) * dt * kayit, o, vur, hiz


def kontrol():
    """Bezelye, zincirdeki en yüksek çarpma hızının 10 katıyla doğrudan kabağa çarparsa kabak tümseği aşar mı?"""
    h = np.array([H[0], H[-1]])
    s1 = denge(H[-1])
    s = np.array([s1 - 1.05 * math.sqrt(h[0] * h[1]), s1])
    v = np.array([10 * math.sqrt(G * H[0]), 0.0])
    o, *_ = coz(s, v, h ** 3, h, N, H[0], 2e-5, 100000, 20)
    return (o[:, 1].max() - s1) / H[-1]


if __name__ == "__main__":
    z = np.array([denge(h) / h for h in H])
    print("denge", z[[0, 5, -1]].round(3))
    for v0 in (0.0, 0.1, 0.3, 0.55):
        t, o, vur, hz = zincir(v0)
        print(v0, "vuruş", vur.round(3), "aralık/kök(h/g)", (np.diff(vur[1:]) / np.sqrt(H[1:-1] / G)).round(2), "hız", (hz[1:] / np.sqrt(G * H[:-1])).round(2))
    print("sonda", (o[-1] / H).round(1), "kontrol", kontrol())
