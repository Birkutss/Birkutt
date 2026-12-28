"""
Köşeli tekerlekli oyuncak araba ve üstündeki top civciv: 2B rijit cisim (x ileri, z yukarı).

Araba motorlu: dingiller sabit V hızıyla gider; dingil yüksekliği tekerleğin geometrisinden gelir.
Köşesi üstünde dönen düzgün çokgende y(u)=sqrt(R²-u²), u∈[-R sin(π/n), R sin(π/n)].
Son bölgede yol ters zincir eğrisi (katener) tümseklerdir: kare tekerlek burada dingil yüksekliğini hiç değiştirmez.
Civciv: arabaya göre konum; tabla ve iki kenar çıtası hareketli temas (sekme + Coulomb sürtünmesi), düşerse yola değer.
"""
import math

R = 0.46                       # tekerlek merkez-köşe
RK = R / math.sqrt(2)          # karenin iç yarıçapı (katener ölçeği)
TP = 2 * RK * math.asinh(1.0)  # tümsek aralığı
DINGIL = 3 * TP                # dingiller arası
# (köşe, bölge uzunluğu kaç kenar/tümsek)  -4: tümsekli yolda kare
BOLGE = [(3, 6), (4, 8), (6, 14), (8, 20), (12, 26), (-4, 12)]


def adim(n):
    return TP if n < 0 else 2 * R * math.sin(math.pi / n)


UZ = [adim(n) * m for n, m in BOLGE]
XB = [sum(UZ[:i]) for i in range(len(UZ) + 1)]
D = XB[-1]
KARE = 444
FPS = 30
V = D / (KARE / FPS)
SURE = KARE / FPS

TABLA = 0.70                   # dingil hizasından tabla üst yüzü
YARI = 0.60                    # tabla yarı boyu
BOMBE = 3.0                    # tablanın bombe yarıçapı (üst yüz hafif kubbe)
DIK = 32.0                     # civcivin kendini doğrultma gücü
RC = 0.40                      # civciv yarıçapı
G = 22.0


def bolge(X):
    X %= D
    for i in range(len(UZ)):
        if X < XB[i + 1]:
            return i, X - XB[i]
    return len(UZ) - 1, UZ[-1]


def dingil(X):
    """X yol konumunda (dingil yüksekliği, tekerlek dönme açısı (saat yönü), bölge). Bölge sınırında köşe aşağıda."""
    i, s = bolge(X)
    n = BOLGE[i][0]
    L = adim(n)
    k = math.floor(s / L + 0.5)
    u = s - k * L
    if n < 0:
        return R, k * math.pi / 2 + math.atan(math.sinh(u / RK)) if abs(u) < L else 0.0, i
    a = math.pi / n
    # köşe k*L'de yolda; dayanak köşesi en yakın olan
    return math.sqrt(R * R - u * u), k * 2 * a + math.asin(u / R), i


def govde(t):
    """Arabanın orta noktası (dingil hizası) yüksekliği ve eğimi (burun yukarı +)."""
    X = V * t
    a, b = dingil(X + DINGIL / 2)[0], dingil(X - DINGIL / 2)[0]
    return (a + b) / 2, math.atan2(a - b, DINGIL)


def benzet(t0, sure, ilk, e=0.30, mu=0.45, dt=1 / 4000):
    """ilk: (x, z, vx, vz, açı, w). Çıktı: her kare (x, z, açı); temaslar [(t, tür, hız)]; son durum."""
    x, z, vx, vz, th, w = ilk
    I = 0.4 * RC * RC
    yol, olay, dustu = [], [], None
    son = -1.0
    kare_adim = round(1 / FPS / dt)
    h0, p0 = govde(t0 - dt)
    for q in range(round(sure / dt) + 1):
        t = t0 + q * dt
        if q % kare_adim == 0:
            yol.append((x, z, th))
        h, p = govde(t)
        vh, vp = (h - h0) / dt, (p - p0) / dt
        h0, p0 = h, p
        vz -= G * dt
        w -= (3.0 * w + DIK * math.sin(th)) * dt     # civciv kendini doğrultur
        x += vx * dt
        z += vz * dt
        th += w * dt
        c, s = math.cos(p), math.sin(p)
        # gövde koordinatında çizgi yolu: çıta üstü - tabla - çıta üstü
        dx, dz = x, z - h
        lx, lz = dx * c + dz * s, -dx * s + dz * c
        ax = max(-YARI, min(YARI, lx * BOMBE / (BOMBE + RC)))   # kubbedeki en yakın nokta (yaklaşık)
        adaylar = [(ax, TABLA - ax * ax / (2 * BOMBE))]
        for ax, az in adaylar:
            nx, nz = lx - ax, lz - az
            d = math.hypot(nx, nz)
            if nz < -0.05:
                continue
            if d >= RC or d < 1e-9:
                continue
            nx, nz = nx / d, nz / d
            gx, gz = nx * c - nz * s, nx * s + nz * c
            bx, bz = ax * c - az * s, ax * s + az * c
            ux, uz = -vp * bz, vh + vp * bx           # temas noktasının hızı
            cx, cz = -gx * RC, -gz * RC
            rvx, rvz = vx + w * cz - ux, vz - w * cx - uz      # w saat yönü +
            vn = rvx * gx + rvz * gz
            if vn < 0:
                jn = -(1 + (e if vn < -0.5 else 0)) * vn
                tx, tz = gz, -gx
                vt = rvx * tx + rvz * tz
                jt = max(-mu * jn, min(mu * jn, -vt / (1 + RC * RC / I)))
                vx += jn * gx + jt * tx
                vz += jn * gz + jt * tz
                w += (cz * tx - cx * tz) * jt / I
                if vn < -0.7 and t - son > 0.09:
                    olay.append((t, "tabla", -vn))
                    son = t
            x += gx * (RC - d)
            z += gz * (RC - d)
        if z < RC:                                    # yola düştü
            if dustu is None:
                dustu = t
                olay.append((t, "yol", -vz))
            if vz < 0:
                jn = -(1 + 0.45) * vz
                vz += jn
                vt = vx + V - w * RC
                jt = max(-0.6 * jn - 0.004, min(0.6 * jn + 0.004, -vt / (1 + RC * RC / I)))
                vx += jt
                w -= RC * jt / I
            z = RC
    return yol, olay, dustu, (x, z, vx, vz, th, w)


X0, E, MU, DUS = 0.08, 0.25, 0.30, 0.9     # her civciv aynı yere, aynı yükseklikten bırakılır


def turlar():
    """[(ilk kare, yol, olay, düşme anı)]; 1-3. turlar ayrı civciv, 12 köşedeki civciv son bölgede ve videonun başında da sürer."""
    out = []
    for i in (1, 2, 3, 4):
        k0 = math.floor((XB[i] / V - 0.30) * FPS)
        t0 = k0 / FPS
        hz = govde(XB[i] / V)[0] + TABLA + RC
        bit = SURE + UZ[0] / V + 1.9 if i == 4 else XB[i + 1] / V + 1.9
        yol, olay, dustu, _ = benzet(t0, bit - t0, (X0, hz + DUS, 0, 0, 0, 0), E, MU)
        out.append((i, k0, yol, olay, dustu))
    return out


if __name__ == "__main__":
    print(f"V={V:.2f} D={D:.1f} süre={SURE:.2f}", [round(u / V, 2) for u in UZ])
    for i, k0, yol, olay, dustu in turlar():
        a = next(k for k, p in enumerate(yol) if abs(p[0]) > YARI + 0.05)
        print(BOLGE[i][0], f"tur {XB[i]/V:.2f}-{XB[i+1]/V:.2f}, tabladan çıkış {(k0+a)/FPS:.2f}, yola değme {dustu:.2f}, x={yol[a][0]:.2f}, son x={yol[-1][0]:.1f}")
