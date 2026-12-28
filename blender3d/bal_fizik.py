"""
Pankek kulesine dökülen bal: 3B MPM (MLS), yeni-Hooke esneklik + von Mises akma (Bingham) + viskozite.

Akışkanlık yüzdesi yalnız iki malzeme sayısını değiştirir: akma sınırı ve viskozite. %0'da sınır sonsuzdur (kalıp gibi durur),
%100'de sıfırdır (sıvı). Balın kuleyi nereye kadar kapladığı elle yazılmadı.
"""
import math
import os
import sys

import numpy as np
from numba import njit

FPS = 30
DX = 0.065
NX, NZ = 72, 66
OX = -NX * DX / 2
OZ = -3 * DX                      # zemin (tabak) z=0
G = 13.0
KH, MU = 900.0, 420.0             # hacim ve kayma katsayısı (yoğunluk 1)
DT = 3.2e-4
# pankekler: (merkez x, merkez y, yarıçap, alt z, kalınlık)
PAN = np.array([(0.00, 0.00, 1.16, 0.02, 0.30), (0.05, -0.02, 1.10, 0.32, 0.29), (-0.05, 0.02, 1.13, 0.61, 0.30),
                (0.03, 0.00, 1.06, 0.91, 0.29), (-0.02, 0.00, 1.02, 1.20, 0.28)])
UST = PAN[-1, 3] + PAN[-1, 4]
# akış: ağız yarıçapı, ağız yüksekliği, hız, süre
RA, ZA, VA, SA = 0.44, 3.05, 2.6, 0.70
# yüzde: (akma sınırı, viskozite)
MAL = {0: (1e9, 1.6), 25: (19.0, 0.6), 50: (7.0, 0.7), 75: (3.6, 0.9), 100: (0.45, 0.8)}


def _sdf():
    """Düğümlerde kuleye uzaklık (negatif: içeride) ve normal."""
    x = OX + np.arange(NX) * DX
    z = OZ + np.arange(NZ) * DX
    X, Y, Z = np.meshgrid(x, x, z, indexing="ij")
    D = Z.copy()                                            # tabak
    for cx, cy, r, z0, h in PAN:
        q = np.hypot(X - cx, Y - cy) - (r - h / 2)
        w = np.abs(Z - z0 - h / 2)
        d = np.hypot(np.maximum(q, 0), w) - h / 2           # yuvarlak kenarlı disk
        D = np.minimum(D, d)
    N = np.stack(np.gradient(D, DX), -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    return D, N


@njit(cache=True, fastmath=True)
def adimla(x, v, C, b, J, n, hac, akma, visk, D, N, adet, kay):
    m = np.zeros((NX, NX, NZ))
    p = np.zeros((NX, NX, NZ, 3))
    w = np.zeros((3, 3))
    inv = 1.0 / DX
    A = np.zeros((3, 3))
    t = np.zeros((3, 3))
    bas = np.zeros(3, np.int64)
    fx = np.zeros(3)
    for _ in range(adet):
        m[:] = 0
        p[:] = 0
        for q in range(n):
            for a in range(3):
                g = (x[q, a] - (OZ if a == 2 else OX)) * inv
                bas[a] = int(g - 0.5)
                fx[a] = g - bas[a]
                w[0, a] = 0.5 * (1.5 - fx[a]) ** 2
                w[1, a] = 0.75 - (fx[a] - 1) ** 2
                w[2, a] = 0.5 * (fx[a] - 0.5) ** 2
            # Kirchhoff gerilmesi
            iz = (b[q, 0, 0] + b[q, 1, 1] + b[q, 2, 2]) / 3
            pr = KH * 0.5 * (J[q] * J[q] - 1)
            if pr > 4.0 and akma < 1e8:                                    # bal kopabilir: çekme sınırlı
                pr = 4.0
            di = (C[q, 0, 0] + C[q, 1, 1] + C[q, 2, 2]) / 3
            k = -DT * hac * 4 * inv * inv
            for a in range(3):
                for c in range(3):
                    s = MU * (b[q, a, c] - (iz if a == c else 0)) + (pr if a == c else 0)
                    s += visk * (C[q, a, c] + C[q, c, a] - (2 * di if a == c else 0))
                    A[a, c] = k * s + hac * C[q, a, c]
            for i in range(3):
                for j in range(3):
                    wij = w[i, 0] * w[j, 1]
                    d0, d1 = (i - fx[0]) * DX, (j - fx[1]) * DX
                    for l in range(3):
                        ww = wij * w[l, 2]
                        d2 = (l - fx[2]) * DX
                        I, Jj, L = bas[0] + i, bas[1] + j, bas[2] + l
                        m[I, Jj, L] += ww * hac
                        for a in range(3):
                            p[I, Jj, L, a] += ww * (hac * v[q, a] + A[a, 0] * d0 + A[a, 1] * d1 + A[a, 2] * d2)
        for i in range(NX):
            for j in range(NX):
                for l in range(NZ):
                    if m[i, j, l] <= 0:
                        continue
                    im = 1 / m[i, j, l]
                    v0, v1, v2 = p[i, j, l, 0] * im, p[i, j, l, 1] * im, p[i, j, l, 2] * im - DT * G
                    d = D[i, j, l]
                    if d < 0.5 * DX:
                        n0, n1, n2 = N[i, j, l, 0], N[i, j, l, 1], N[i, j, l, 2]
                        vn = v0 * n0 + v1 * n1 + v2 * n2
                        # yapışkan yüzey: dik hız gider (ayrılma da zor), teğet hız sönümlenir
                        kes = vn if vn < 0 or akma > 1e8 else 0.5 * vn
                        v0, v1, v2 = v0 - kes * n0, v1 - kes * n1, v2 - kes * n2
                        s = math.exp(-DT * kay)
                        v0, v1, v2 = v0 * s, v1 * s, v2 * s
                    if i < 3 or i > NX - 4:
                        v0 = 0.0
                    if j < 3 or j > NX - 4:
                        v1 = 0.0
                    if l < 3 and v2 < 0:
                        v2 = 0.0
                    p[i, j, l, 0], p[i, j, l, 1], p[i, j, l, 2] = v0, v1, v2
        for q in range(n):
            for a in range(3):
                g = (x[q, a] - (OZ if a == 2 else OX)) * inv
                bas[a] = int(g - 0.5)
                fx[a] = g - bas[a]
                w[0, a] = 0.5 * (1.5 - fx[a]) ** 2
                w[1, a] = 0.75 - (fx[a] - 1) ** 2
                w[2, a] = 0.5 * (fx[a] - 0.5) ** 2
                v[q, a] = 0
                for c in range(3):
                    C[q, a, c] = 0
            for i in range(3):
                for j in range(3):
                    wij = w[i, 0] * w[j, 1]
                    for l in range(3):
                        ww = wij * w[l, 2]
                        I, Jj, L = bas[0] + i, bas[1] + j, bas[2] + l
                        for a in range(3):
                            g = p[I, Jj, L, a] * ww
                            v[q, a] += g
                            C[q, a, 0] += 4 * inv * g * (i - fx[0])
                            C[q, a, 1] += 4 * inv * g * (j - fx[1])
                            C[q, a, 2] += 4 * inv * g * (l - fx[2])
            for a in range(3):
                x[q, a] += DT * v[q, a]
                lo = (OZ if a == 2 else OX) + 2.1 * DX
                hi = (OZ + NZ * DX if a == 2 else OX + NX * DX) - 2.1 * DX
                x[q, a] = min(hi, max(lo, x[q, a]))
            # f = I + dt C; b̄ güncelle, akma için ışınsal dönüş
            det = 1 + DT * (C[q, 0, 0] + C[q, 1, 1] + C[q, 2, 2])
            J[q] = min(1.02 if akma < 1e8 else 1.5, max(0.6, J[q] * det))
            c3 = (1 / det) ** (2 / 3)
            for a in range(3):
                for c in range(3):
                    s = b[q, a, c]
                    for e in range(3):
                        s += DT * (C[q, a, e] * b[q, e, c] + b[q, a, e] * C[q, c, e])
                    t[a, c] = s * c3
            iz = (t[0, 0] + t[1, 1] + t[2, 2]) / 3
            nr = 0.0
            for a in range(3):
                for c in range(3):
                    s = t[a, c] - (iz if a == c else 0)
                    nr += s * s
            nr = MU * math.sqrt(nr)
            lim = 0.8165 * akma
            o = 1.0 if nr <= lim else lim / nr
            for a in range(3):
                for c in range(3):
                    b[q, a, c] = (t[a, c] - (iz if a == c else 0)) * o + (iz if a == c else 0)
            if akma <= 0:
                for a in range(3):
                    for c in range(3):
                        b[q, a, c] = 1.0 if a == c else 0.0


def benzet(yuzde, sure, kay=10.0, adim=0.44):
    akma, visk = MAL[yuzde]
    D, N = _sdf()
    h = DX * adim
    nd = int(math.pi * RA * RA / (h * h))
    i = np.arange(nd) + 0.5                                  # ayçiçeği dizilimi: düzgün yoğunluk, hizalı sıra yok
    disk = np.column_stack([RA * np.sqrt(i / nd) * np.cos(2.39996 * i), RA * np.sqrt(i / nd) * np.sin(2.39996 * i)])
    kat = int(round(VA * SA / h))
    n0 = len(disk) * kat
    rng = np.random.default_rng(1)
    # bütün parçacıklar baştan ağzın üstünde sıra bekler, ağızdan geçince canlanır
    don = [np.array([[math.cos(k), -math.sin(k)], [math.sin(k), math.cos(k)]]) for k in 1.7 * np.arange(kat)]
    X = np.concatenate([np.column_stack([disk @ don[k], np.full(len(disk), ZA + (k + 0.5) * h)]) for k in range(kat)])
    X[:, :2] += rng.uniform(-0.2, 0.2, (n0, 2)) * h
    X[:, 0] += PAN[-1, 0]
    sars = rng.uniform(-0.3, 0.3, n0) * h
    v = np.zeros((n0, 3))
    v[:, 2] = -VA
    C = np.zeros((n0, 3, 3))
    b = np.tile(np.eye(3), (n0, 1, 1))
    J = np.ones(n0)
    kareler = []
    alt = max(1, round(1 / FPS / DT))
    n = 0
    for k in range(round(sure * FPS)):
        kareler.append(X[:n].astype(np.float32).copy())
        for _ in range(8):
            t = (k + _ / 8) / FPS
            yeni = min(kat, int(VA * t / h) + 1)
            if yeni * len(disk) > n:                        # yeni katmanlar ağız yüksekliğinde girer
                a, c = n, yeni * len(disk)
                X[a:c, 2] = ZA + (np.arange(a, c) // len(disk) + 0.5) * h - VA * t + sars[a:c]
                n = c
            adimla(X, v, C, b, J, n, h ** 3, akma, visk, D, N, max(1, round(alt / 8)), kay)
    return kareler, D


def kaplama(P):
    """Her pankek katının yan yüzünün ne kadarı ballı (48 dilim)."""
    out = []
    for cx, cy, r, z0, h in PAN:
        s = P[(P[:, 2] > z0 + 0.05) & (P[:, 2] < z0 + h - 0.05)]
        s = s[np.hypot(s[:, 0] - cx, s[:, 1] - cy) > r - 0.12] if len(s) else s
        out.append(len(set((np.arctan2(s[:, 1], s[:, 0]) / math.pi * 24).astype(int) + 24)) / 48 if len(s) else 0.0)
    return out


if __name__ == "__main__":
    import time
    hed = sys.argv[1]
    os.makedirs(hed, exist_ok=True)
    for y in [int(a) for a in sys.argv[2].split(",")]:
        t = time.time()
        ks, _ = benzet(y, float(sys.argv[3]))
        np.savez_compressed(f"{hed}/bal{y}.npz", *ks)
        P = ks[-1]
        print(y, len(P), f"{time.time() - t:.0f} sn", "kaplama alttan üste", [round(a, 2) for a in kaplama(P)], "z", P[:, 2].min().round(2), P[:, 2].max().round(2), flush=True)
