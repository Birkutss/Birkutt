"""Yumuşak cisim benzetimi (Pixel Drop): içi dolu jöle top, dörtyüzlü sonlu elemanlar (XPBD, neo-Hookean).

Yumuşaklık tek sayıdır: `mu` (kayma sertliği, yoğunluk 1). Hacim korunur. Çarpışma: yatay donutlar (torus) ve bardak.
Yüzey dışarıya dörtgen ağ olarak verilir (Subdivision ile pürüzsüz görünür).
"""
import math

import numpy as np
from numba import njit


def dolu_top(n):
    """n³ hücreli küpü birim topa eşler. Dönen: noktalar, dörtyüzlüler, yüzey dörtgenleri (yalnız yüzey numaralı), yüzey noktaları."""
    g = np.linspace(-1, 1, n + 1)
    P = np.array([(a, b, c) for a in g for b in g for c in g])
    r = np.abs(P).max(axis=1)
    q = P / np.maximum(r, 1e-9)[:, None]
    x, y, z = (q ** 2).T
    k = np.stack([np.sqrt(1 - y / 2 - z / 2 + y * z / 3), np.sqrt(1 - x / 2 - z / 2 + x * z / 3), np.sqrt(1 - x / 2 - y / 2 + x * y / 3)], 1)
    P = q * k * r[:, None]

    def no(a, b, c):
        return (a * (n + 1) + b) * (n + 1) + c
    T, Q = [], []
    yol = [((1, 0, 0), (1, 1, 0)), ((1, 1, 0), (0, 1, 0)), ((0, 1, 0), (0, 1, 1)), ((0, 1, 1), (0, 0, 1)), ((0, 0, 1), (1, 0, 1)), ((1, 0, 1), (1, 0, 0))]
    for a in range(n):
        for b in range(n):
            for c in range(n):
                for u, w in yol:
                    t = [no(a, b, c), no(a + u[0], b + u[1], c + u[2]), no(a + w[0], b + w[1], c + w[2]), no(a + 1, b + 1, c + 1)]
                    p = P[t]
                    if np.linalg.det(p[1:] - p[0]) < 0:
                        t[1], t[2] = t[2], t[1]
                    T.append(t)
    for a in range(n):
        for b in range(n):
            for s in (0, n):
                for f in (lambda i, j: no(s, i, j), lambda i, j: no(i, s, j), lambda i, j: no(i, j, s)):
                    d = [f(a, b), f(a + 1, b), f(a + 1, b + 1), f(a, b + 1)]
                    p = P[d]
                    if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), p.mean(axis=0)) < 0:
                        d = d[::-1]
                    Q.append(d)
    yuzey = np.unique(np.array(Q))
    yeni = {v: i for i, v in enumerate(yuzey)}
    return P, np.array(T), np.array([[yeni[v] for v in d] for d in Q]), yuzey


@njit(cache=False)
def benzet(x0, T, mu, donut, bardak, vz0, kare, alt, g, surt, sonum):
    """donut: (z, büyük yarıçap, kalınlık) satırları. bardak: (iç yarıçap, taban z, ağız z). Dönen: kare x nokta x 3, temas."""
    n, nt = len(x0), len(T)
    dt = 1 / (30.0 * alt)
    lam = 40.0 * mu
    if lam > 4e4:
        lam = max(4e4, 4.0 * mu)
    if lam < 4e3:
        lam = 4e3
    B, V, w = np.zeros((nt, 3, 3)), np.zeros(nt), np.zeros(n)
    for t in range(nt):
        a, b, c = x0[T[t, 1]] - x0[T[t, 0]], x0[T[t, 2]] - x0[T[t, 0]], x0[T[t, 3]] - x0[T[t, 0]]
        d = a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
        V[t] = d / 6
        for i in range(3):                       # Dm^-1 satırları: çapraz çarpımlar / det
            j, k = (i + 1) % 3, (i + 2) % 3
            B[t, 0, i] = (b[j] * c[k] - b[k] * c[j]) / d
            B[t, 1, i] = (c[j] * a[k] - c[k] * a[j]) / d
            B[t, 2, i] = (a[j] * b[k] - a[k] * b[j]) / d
        for i in range(4):
            w[T[t, i]] += V[t] / 4
    w = 1 / w
    x, v = x0.copy(), np.zeros_like(x0)
    v[:, 2] = vz0
    cikti, temas = np.zeros((kare, n, 3)), np.zeros((kare, len(donut) + 1))
    F, gr = np.zeros((3, 3)), np.zeros((4, 3))
    for f in range(kare):
        cikti[f] = x
        for _ in range(alt):
            p = x.copy()
            v[:, 2] -= g * dt
            x += v * dt
            for t in range(nt):
                i0, i1, i2, i3 = T[t, 0], T[t, 1], T[t, 2], T[t, 3]
                for tur in range(2):
                    for r in range(3):
                        a, b, c = x[i1, r] - x[i0, r], x[i2, r] - x[i0, r], x[i3, r] - x[i0, r]
                        for s in range(3):
                            F[r, s] = a * B[t, 0, s] + b * B[t, 1, s] + c * B[t, 2, s]
                    if tur == 0:                 # kayma: |F|
                        C = 0.0
                        for r in range(3):
                            for s in range(3):
                                C += F[r, s] ** 2
                        C = math.sqrt(C)
                        for i in range(3):
                            for r in range(3):
                                gr[i + 1, r] = (F[r, 0] * B[t, i, 0] + F[r, 1] * B[t, i, 1] + F[r, 2] * B[t, i, 2]) / C
                        al = 1 / (mu * V[t] * dt * dt)
                    else:                        # hacim: det F
                        C = (F[0, 0] * (F[1, 1] * F[2, 2] - F[1, 2] * F[2, 1]) - F[0, 1] * (F[1, 0] * F[2, 2] - F[1, 2] * F[2, 0])
                             + F[0, 2] * (F[1, 0] * F[2, 1] - F[1, 1] * F[2, 0])) - 1 - mu / lam
                        for i in range(3):
                            for r in range(3):
                                r1, r2 = (r + 1) % 3, (r + 2) % 3
                                h = 0.0
                                for s in range(3):
                                    s1, s2 = (s + 1) % 3, (s + 2) % 3
                                    h += (F[r1, s1] * F[r2, s2] - F[r1, s2] * F[r2, s1]) * B[t, i, s]
                                gr[i + 1, r] = h
                        al = 1 / (lam * V[t] * dt * dt)
                    pay = 0.0
                    for r in range(3):
                        gr[0, r] = -gr[1, r] - gr[2, r] - gr[3, r]
                    for i in range(4):
                        pay += w[T[t, i]] * (gr[i, 0] ** 2 + gr[i, 1] ** 2 + gr[i, 2] ** 2)
                    L = -C / (pay + al)
                    for i in range(4):
                        for r in range(3):
                            x[T[t, i], r] += L * w[T[t, i]] * gr[i, r]
            for i in range(n):
                for d in range(len(donut)):
                    dz = x[i, 2] - donut[d, 0]
                    if abs(dz) > donut[d, 2]:
                        continue
                    rh = math.sqrt(x[i, 0] ** 2 + x[i, 1] ** 2) + 1e-9
                    dr = rh - donut[d, 1]
                    L = math.sqrt(dr * dr + dz * dz) + 1e-9
                    if L < donut[d, 2]:
                        nx, ny, nz = dr / L * x[i, 0] / rh, dr / L * x[i, 1] / rh, dz / L
                        s = donut[d, 2] - L
                        x[i, 0] += s * nx; x[i, 1] += s * ny; x[i, 2] += s * nz
                        tx, ty, tz = x[i, 0] - p[i, 0], x[i, 1] - p[i, 1], x[i, 2] - p[i, 2]
                        k_ = tx * nx + ty * ny + tz * nz
                        tx -= k_ * nx; ty -= k_ * ny; tz -= k_ * nz
                        o = min(1.0, surt * s / (math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-12))
                        x[i, 0] -= o * tx; x[i, 1] -= o * ty; x[i, 2] -= o * tz
                        temas[f, d] += 1
                if x[i, 2] < bardak[2]:
                    rh = math.sqrt(x[i, 0] ** 2 + x[i, 1] ** 2) + 1e-9
                    if rh > bardak[0]:
                        x[i, 0] *= bardak[0] / rh; x[i, 1] *= bardak[0] / rh
                    if x[i, 2] < bardak[1]:
                        x[i, 2] = bardak[1]
                        x[i, 0] += 0.3 * (p[i, 0] - x[i, 0]); x[i, 1] += 0.3 * (p[i, 1] - x[i, 1])
                        temas[f, len(donut)] += 1
            v = (x - p) / dt
            mv = np.zeros(3)                     # iç sürtünme: hızlar ortalamaya doğru söner
            for i in range(n):
                mv += v[i] / n
            for i in range(n):
                for a in range(3):
                    v[i, a] += (mv[a] - v[i, a]) * min(1.0, sonum * dt)
            # yüz öne baksın: topun bütün olarak dönmesi hızla söner (şekil değişimi etkilenmez)
            mx, L_, I_ = np.zeros(3), np.zeros(3), 1e-9
            for i in range(n):
                mx += x[i] / n
            for i in range(n):
                a0, a1, a2 = x[i, 0] - mx[0], x[i, 1] - mx[1], x[i, 2] - mx[2]
                L_[0] += a1 * v[i, 2] - a2 * v[i, 1]
                L_[1] += a2 * v[i, 0] - a0 * v[i, 2]
                L_[2] += a0 * v[i, 1] - a1 * v[i, 0]
                I_ += (a0 * a0 + a1 * a1 + a2 * a2) * 2 / 3
            o = L_ / I_ * min(1.0, 25.0 * dt)
            for i in range(n):
                a0, a1, a2 = x[i, 0] - mx[0], x[i, 1] - mx[1], x[i, 2] - mx[2]
                v[i, 0] -= o[1] * a2 - o[2] * a1
                v[i, 1] -= o[2] * a0 - o[0] * a2
                v[i, 2] -= o[0] * a1 - o[1] * a0
    return cikti, temas
