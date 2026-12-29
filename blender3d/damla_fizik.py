"""
Damladan havuza: her kap dolunca devrilir ve 1,6 kat büyüğüne dökülür. 3B MPM su (yoğunluktan basınç, akma yok).

Birim sistem: etkin kap B (boyu 1, tabanı sıfırda). A bir öncekidir, C bir sonraki. Her tur sonunda C yeni B olur:
parçacıklar 1/ORAN ölçeklenir, seyreltilir, taze %72 dolu bir C eklenir. Böylece bütün zincir tek kesintisiz benzetimdir.
Kapların dönüşü yazılıdır (devrilen ölçü kovası); suyun nereye gittiği hesaptan gelir. y=0 düzleminde simetri kullanılır.
"""
import math
import sys
import time

import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter

ORAN = 1.6
AX, AZ = 1.27, -1.95              # C'nin B'ye göre yeri
PX, PZ = 0.30, 0.38               # dönme ekseni (B birimi)
RB, RT, ZB, KAL = 0.33, 0.47, 0.06, 0.085   # orta çizgi: taban, ağız yarıçapı, taban yüksekliği, et kalınlığı
DOLU = 0.72                       # beklerken doluluk
DX = 0.04
H = DX / 2                        # parçacık aralığı (hücrede 8)
O = np.array([-1.7, -3 * DX, -2.55])
N = np.array([132, 42, 120])
G = 22.0
K = 620.0
DT = 4.4e-4
HAV = np.array([0.62, 2.42, 0.74, AZ, AZ + 0.32])     # havuz: x0, x1, y yarı, taban, kenar
HSU = 0.17                        # havuzdaki ilk su derinliği
T_DEV, T_BEK, T_DON, TH = 0.46, 0.92, 1.30, math.radians(118)


def aci(t):
    """Devrilmeye başladıktan t sonra kabın açısı (rad, sağa)."""
    if t <= 0:
        return 0.0
    if t < T_DEV:
        u = t / T_DEV
        return TH * u * u * (2.2 - 1.2 * u)
    if t < T_BEK:
        u = t - T_DEV
        return TH - 0.10 * math.sin(u * 22) * math.exp(-u * 7)
    if t < T_DON:
        u = (t - T_BEK) / (T_DON - T_BEK)
        return TH * (1 - u * u * (3 - 2 * u))
    u = t - T_DON
    return -0.05 * math.sin(u * 20) * math.exp(-u * 8)


def kaplar(t):
    """t anında A, B, C: (taban merkezi x, z, ölçek, açı, açısal hız)."""
    e = 1e-3
    y = []
    for x, z, s, f in ((-AX / ORAN, -AZ / ORAN, 1 / ORAN, t + 1), (0, 0, 1, t), (AX, AZ, ORAN, t - 1)):
        y.append((x, z, s, aci(f), (aci(f + e) - aci(f - e)) / (2 * e)))
    return np.array(y)


def ic_hacim(d=1.0):
    """Kabın iç hacmi (boyu 1), yüksekliğin d oranına kadar."""
    z = np.linspace(ZB + KAL / 2, ZB + KAL / 2 + (1 - ZB - KAL / 2) * d, 400)
    r = RB + (RT - RB) * (z - ZB) / (1 - ZB) - KAL / 2
    return float(np.trapezoid(math.pi * r * r, z))


@njit(cache=True, fastmath=True)
def kabuk(x, y, z, kp):
    """Kabın etine uzaklık ve dünya normali."""
    s = kp[2]
    c, q = math.cos(kp[3]), math.sin(kp[3])
    dx, dz = (x - kp[0]) / s - PX, (z - kp[1]) / s - PZ
    lx, lz = dx * c - dz * q + PX, dx * q + dz * c + PZ
    ly = y / s
    r = math.sqrt(lx * lx + ly * ly) + 1e-9
    # taban çizgisi
    a = min(r, RB)
    e0, f0 = r - a, lz - ZB
    d0 = math.sqrt(e0 * e0 + f0 * f0)
    ux, uz = RT - RB, 1.0 - ZB
    u = ((r - RB) * ux + (lz - ZB) * uz) / (ux * ux + uz * uz)
    u = min(1.0, max(0.0, u))
    e1, f1 = r - RB - u * ux, lz - ZB - u * uz
    d1 = math.sqrt(e1 * e1 + f1 * f1)
    if d0 < d1:
        d, nr, nz = d0, e0 / (d0 + 1e-9), f0 / (d0 + 1e-9)
    else:
        d, nr, nz = d1, e1 / (d1 + 1e-9), f1 / (d1 + 1e-9)
    nx, ny = nr * lx / r, nr * ly / r
    return (d - KAL / 2) * s, nx * c + nz * q, ny, -nx * q + nz * c


@njit(cache=True, fastmath=True)
def yuru(x, v, C, ro, kap, havuz, hv, orj, nn, m, p):
    """kap: (adım, 3, 5). Havuz varsa C kabı yok sayılır."""
    n = len(x)
    inv = 1.0 / DX
    hac = H ** 3
    NX, NY, NZ = nn
    w = np.zeros((3, 3))
    fx = np.zeros(3)
    ba = np.zeros(3, np.int64)
    nk = 2 if havuz else 3
    for st in range(len(kap)):
        m[:] = 0
        p[:] = 0
        for q in range(n):
            if x[q, 2] < -90:
                continue
            for a in range(3):
                g = (x[q, a] - orj[a]) * inv
                ba[a] = int(g - 0.5)
                fx[a] = g - ba[a]
                w[0, a] = 0.5 * (1.5 - fx[a]) ** 2
                w[1, a] = 0.75 - (fx[a] - 1) ** 2
                w[2, a] = 0.5 * (fx[a] - 0.5) ** 2
            pr = max(0.0, K * (ro[q] - 1.0))
            kk = DT * hac / max(ro[q], 0.5) * 4 * inv * inv * pr
            for i in range(3):
                d0 = (i - fx[0]) * DX
                for j in range(3):
                    wij = w[i, 0] * w[j, 1]
                    d1 = (j - fx[1]) * DX
                    for l in range(3):
                        ww = wij * w[l, 2]
                        d2 = (l - fx[2]) * DX
                        I, J, L = ba[0] + i, ba[1] + j, ba[2] + l
                        m[I, J, L] += ww * hac
                        p[I, J, L, 0] += ww * (hac * (v[q, 0] + C[q, 0, 0] * d0 + C[q, 0, 1] * d1 + C[q, 0, 2] * d2) + kk * d0)
                        p[I, J, L, 1] += ww * (hac * (v[q, 1] + C[q, 1, 0] * d0 + C[q, 1, 1] * d1 + C[q, 1, 2] * d2) + kk * d1)
                        p[I, J, L, 2] += ww * (hac * (v[q, 2] + C[q, 2, 0] * d0 + C[q, 2, 1] * d1 + C[q, 2, 2] * d2) + kk * d2)
        for i in range(NX):
            X = orj[0] + i * DX
            for j in range(NY):
                Y = orj[1] + j * DX
                for l in range(NZ):
                    if m[i, j, l] <= 0:
                        continue
                    Z = orj[2] + l * DX
                    im = 1 / m[i, j, l]
                    v0, v1, v2 = p[i, j, l, 0] * im, p[i, j, l, 1] * im, p[i, j, l, 2] * im - DT * G
                    for b in range(nk):
                        kp = kap[st, b]
                        s = kp[2]
                        if (X - kp[0]) ** 2 + (Z - kp[1] - 0.5 * s) ** 2 + Y * Y > (1.5 * s) ** 2:
                            continue
                        d, n0, n1, n2 = kabuk(X, Y, Z, kp)
                        if d < 0.25 * DX:
                            rx, rz = X - kp[0] - PX * s, Z - kp[1] - PZ * s
                            s0, s2 = kp[4] * rz, -kp[4] * rx
                            vn = (v0 - s0) * n0 + v1 * n1 + (v2 - s2) * n2
                            if vn < 0:
                                v0, v1, v2 = v0 - vn * n0, v1 - vn * n1, v2 - vn * n2
                    if havuz:
                        if Z < hv[4]:
                            if X < hv[0] + DX and v0 < 0:
                                v0 = 0.0
                            if X > hv[1] - DX and v0 > 0:
                                v0 = 0.0
                            if Y > hv[2] - DX and v1 > 0:
                                v1 = 0.0
                        if Z < hv[3] + 0.5 * DX and v2 < 0:
                            v2 = 0.0
                    if Y <= 0.0 and v1 < 0:
                        v1 = 0.0
                    p[i, j, l, 0], p[i, j, l, 1], p[i, j, l, 2] = v0, v1, v2
        for q in range(n):
            if x[q, 2] < -90:
                continue
            for a in range(3):
                g = (x[q, a] - orj[a]) * inv
                ba[a] = int(g - 0.5)
                fx[a] = g - ba[a]
                w[0, a] = 0.5 * (1.5 - fx[a]) ** 2
                w[1, a] = 0.75 - (fx[a] - 1) ** 2
                w[2, a] = 0.5 * (fx[a] - 0.5) ** 2
                v[q, a] = 0
                for c in range(3):
                    C[q, a, c] = 0
            r = 0.0
            for i in range(3):
                for j in range(3):
                    wij = w[i, 0] * w[j, 1]
                    for l in range(3):
                        ww = wij * w[l, 2]
                        I, J, L = ba[0] + i, ba[1] + j, ba[2] + l
                        r += ww * m[I, J, L]
                        for a in range(3):
                            g = p[I, J, L, a] * ww
                            v[q, a] += g
                            C[q, a, 0] += 4 * inv * g * (i - fx[0])
                            C[q, a, 1] += 4 * inv * g * (j - fx[1])
                            C[q, a, 2] += 4 * inv * g * (l - fx[2])
            ro[q] = r * inv ** 3
            for a in range(3):
                x[q, a] += DT * v[q, a]
            if x[q, 1] < 0.2 * H:
                x[q, 1] = 0.2 * H
            for b in range(nk):
                d, n0, n1, n2 = kabuk(x[q, 0], x[q, 1], x[q, 2], kap[st, b])
                if d < 0:
                    x[q, 0] -= d * n0
                    x[q, 1] -= d * n1
                    x[q, 2] -= d * n2
            if havuz:
                if x[q, 2] < hv[3] + 0.1 * DX:
                    x[q, 2] = hv[3] + 0.1 * DX
                if x[q, 2] < hv[4] and not (hv[0] - DX < x[q, 0] < hv[1] + DX and x[q, 1] < hv[2] + DX):
                    x[q, 2] = -99.0
            for a in range(3):
                if x[q, a] < orj[a] + 1.6 * DX and a != 1 or x[q, a] > orj[a] + (nn[a] - 2.6) * DX:
                    x[q, 2] = -99.0


def doldur(x0, z0, s, oran):
    """Kabın içine oran kadar dizili parçacık."""
    r = np.arange(-RT * s, RT * s, H) + H / 2
    y = np.arange(0, RT * s, H) + H / 2
    z = np.arange(0, s, H) + H / 2
    P = np.stack(np.meshgrid(r, y, z, indexing="ij"), -1).reshape(-1, 3)
    lz = P[:, 2] / s
    ic = RB + (RT - RB) * (lz - ZB) / (1 - ZB) - KAL / 2
    alt, boy = ZB + KAL / 2, 1 - ZB - KAL / 2
    # hacim oranı -> yükseklik oranı
    d = np.linspace(0, 1, 200)
    yk = float(np.interp(oran * ic_hacim(), [ic_hacim(a) if a else 0 for a in d], d))
    P = P[(np.hypot(P[:, 0], P[:, 1]) / s < ic - 0.2 * H / s) & (lz > alt + 0.2 * H / s) & (lz < alt + boy * yk)]
    rng = np.random.default_rng(1)
    P += rng.uniform(-0.15, 0.15, P.shape) * H
    P[:, 1] = np.abs(P[:, 1])
    return P + (x0, 0, z0)


def icinde(X, kp):
    """Kabın içindeki parçacıklar (maske)."""
    s, th = kp[2], kp[3]
    dx, dz = (X[:, 0] - kp[0]) / s - PX, (X[:, 2] - kp[1]) / s - PZ
    lx, lz = dx * math.cos(th) - dz * math.sin(th) + PX, dx * math.sin(th) + dz * math.cos(th) + PZ
    return (np.hypot(lx, X[:, 1] / s) < RB + (RT - RB) * (lz - ZB) / (1 - ZB)) & (lz > ZB) & (lz < 1.0)


def seyrelt(X, v, C):
    """H aralıklı hücrelerde ortalama: büyükten küçüğe geçen su aynı hacimde kalır."""
    i = np.floor(X / H).astype(np.int64)
    a = (i - i.min(0)) @ np.array([1 << 40, 1 << 20, 1])
    _, ters, say = np.unique(a, return_inverse=True, return_counts=True)
    ort = lambda D: np.stack([np.bincount(ters, D[:, c]) / say for c in range(D.shape[1])], 1)
    X, v, C = ort(X), ort(v), ort(C.reshape(-1, 9)).reshape(-1, 3, 3)
    t = say >= 2
    return X[t], v[t], C[t], len(ters) / ORAN ** 3 / t.sum()


def dinlendir(X, son, m, p):
    """Duran suyu basınç dengesine oturtur ki tur başında yüzey oynamasın."""
    v, C, ro = np.zeros_like(X), np.zeros((len(X), 3, 3)), np.ones(len(X))
    kp = np.repeat(kaplar(0.0)[None], 60, 0)
    kp[:, :, 3:] = 0
    for _ in range(36):
        yuru(X, v, C, ro, kp, son, HAV, O, N, m, p)
        v *= 0.8
        C *= 0.8
    t = X[:, 2] > -90
    return X[t], ro[t]


def havuz_suyu():
    a = [np.arange(HAV[0], HAV[1], H) + H / 2, np.arange(0, HAV[2], H) + H / 2, HAV[3] + np.arange(0, HSU, H) + H / 2]
    X = np.stack(np.meshgrid(*a, indexing="ij"), -1).reshape(-1, 3)
    return X + np.random.default_rng(2).uniform(-0.1, 0.1, X.shape) * H


def zincir(sureler, son_sure, bilgi=True):
    """sureler[n]: n. kabın devrilme turundaki kare sayısı. Her tur için kare kare parçacıklar (B birimi, y>=0 yarısı)."""
    out = []
    X = doldur(0, 0, 1, 0.97)
    v = np.zeros_like(X)
    C = np.zeros((len(X), 3, 3))
    m, p = np.zeros(tuple(N)), np.zeros((*N, 3))
    V = ic_hacim() / 2
    X, r0 = dinlendir(X, False, m, p)
    v, C = np.zeros_like(X), np.zeros((len(X), 3, 3))
    YC, rc = dinlendir(doldur(AX, AZ, ORAN, DOLU), False, m, p)
    YH, rh = dinlendir(havuz_suyu(), True, m, p)
    for q, ks in enumerate(list(sureler) + [son_sure[0]]):
        son = q == len(sureler)
        t0 = time.time()
        Y, ry = (YH, rh) if son else (YC, rc)
        ro = np.concatenate([r0 if q == 0 else np.ones(len(X)), ry])
        X = np.concatenate([X, Y])
        v = np.concatenate([v, np.zeros_like(Y)])
        C = np.concatenate([C, np.zeros((len(Y), 3, 3))])
        kare = []
        hiz = (1.0 if not son else son_sure[1]) / ks          # bir karede geçen benzetim süresi
        for k in range(ks):
            kare.append(X[X[:, 2] > -90].astype(np.float32))
            ad = max(1, round(hiz / DT))
            kp = np.stack([kaplar(k * hiz + (a + 0.5) * hiz / ad) for a in range(ad)])
            yuru(X, v, C, ro, kp, son, HAV, O, N, m, p)
        out.append(kare)
        ka = kaplar(1.0)
        ca = X[:, 2] > -90
        if not son:
            c = icinde(X, ka[2])
            if bilgi:
                print(f"tur {q}: {len(X)} parçacık {time.time() - t0:.0f} sn | C {c.sum() * H ** 3 / V / ORAN ** 3:.3f} dolu"
                      f" | B'de kalan {icinde(X, ka[1]).sum() * H ** 3 / V:.3f} | dışarı {(ca & ~c & ~icinde(X, ka[1])).sum() * H ** 3 / V:.3f}"
                      f" | silinen {(~ca).sum() * H ** 3 / V:.3f} | ro {np.percentile(ro[c], [5, 50, 95]).round(2)}", flush=True)
            X, v, C = X[ca & ~icinde(X, ka[0])], v[ca & ~icinde(X, ka[0])], C[ca & ~icinde(X, ka[0])]
            X, v, C, _ = seyrelt((X - (AX, 0, AZ)) / ORAN, v / ORAN, C)
            tut = (X[:, 2] < 1.9) & (X[:, 0] > -1.4)
            X, v, C = X[tut], v[tut], C[tut]
        elif bilgi:
            print(f"havuz: {len(X)} parçacık {time.time() - t0:.0f} sn, havuzda {(ca & (X[:, 2] < HAV[4] + 0.05)).sum() * H ** 3 / V:.2f}, doluluk {(ca & (X[:, 2] < HAV[4] + 0.05)).sum() * H ** 3 / ((HAV[1] - HAV[0]) * HAV[2] * (HAV[4] - HAV[3])):.2f}", flush=True)
    return out


def yuzey(X, dx=0.03, esik=0.22):
    """Yarım parçacık kümesinden aynalı yüzey ağı (naif surface nets): köşeler ve dörtgenler."""
    Q = np.concatenate([X, X * (1, -1, 1)]).astype(float)
    lo = Q.min(0) - 5 * dx
    n = np.ceil((Q.max(0) + 5 * dx - lo) / dx).astype(int) + 1
    g = (Q - lo) / dx
    i = g.astype(int)
    f = g - i
    A = np.zeros(n)
    for a in range(8):
        o = np.array([a & 1, a >> 1 & 1, a >> 2])
        w = np.prod(np.where(o, f, 1 - f), axis=1)
        A += np.bincount(np.ravel_multi_index((i + o).T, n), w, minlength=A.size).reshape(n)
    A = gaussian_filter(A, 1.0) / (dx / H) ** 3 - esik
    ic = A > 0
    top = sum(ic[a:n[0] - 1 + a, b:n[1] - 1 + b, c:n[2] - 1 + c].astype(int) for a in (0, 1) for b in (0, 1) for c in (0, 1))
    akt = (top > 0) & (top < 8)
    I = np.argwhere(akt)
    no = -np.ones(akt.shape, int)
    no[akt] = np.arange(len(I))
    P, say = np.zeros((len(I), 3)), np.zeros(len(I))
    for e in range(3):
        for b in (0, 1):
            for c in (0, 1):
                o0, o1 = np.insert([b, c], e, 0), np.insert([b, c], e, 1)
                a0, a1 = A[tuple((I + o0).T)], A[tuple((I + o1).T)]
                k = (a0 > 0) != (a1 > 0)
                t = np.where(k, a0 / np.where(a0 == a1, 1, a0 - a1), 0)
                P += np.where(k[:, None], o0 + t[:, None] * (o1 - o0), 0)
                say += k
    yuz = []
    for e in range(3):
        s0 = [slice(1, k - 1) for k in n]
        s1 = list(s0)
        s1[e] = slice(2, n[e])
        a0, a1 = ic[tuple(s0)], ic[tuple(s1)]
        eb, ec = np.eye(3, dtype=int)[(e + 1) % 3], np.eye(3, dtype=int)[(e + 2) % 3]
        for yon, k in ((0, a0 & ~a1), (1, ~a0 & a1)):
            q = np.argwhere(k) + 1
            d = np.stack([no[tuple((q - x).T)] for x in (eb + ec, ec, 0 * eb, eb)], 1)
            yuz.append(d[:, ::-1] if yon else d)
    return lo + (I + P / say[:, None]) * dx, np.concatenate(yuz)


if __name__ == "__main__":
    z = zincir([24] * int(sys.argv[2]), (40, 1.6))
    np.savez(sys.argv[1], **{f"{a}_{b}": k for a, t in enumerate(z) for b, k in enumerate(t)})
