"""
Plinko yarışı için 2B fizik simülasyonu (Blender'sız, saf Python, deterministik).
Her şerit kendi çivi tahtası; top çivilere ve duvarlara çarparak düşer.
plinko_yaris.py bu modülü kullanır; tek başına çalıştırılınca tohum araması yapar.
"""
import math
import random

DT = 1 / 600
SERIT_G = 0.72          # şerit genişliği
TOP_R = 0.075
CIVI_R = 0.032
SATIR_ARA = 0.3
SATIR_N = 10
UST_Z = 3.6             # ilk çivi satırının z'si
BITIS_Z = 0.62          # bu z'nin altı: bitiş (kova ağzı)
KOVA_TABAN = 0.12
SEKME = 0.38
SURTUNME = 0.985


def civiler():
    out = []
    for r in range(SATIR_N):
        z = UST_Z - r * SATIR_ARA
        if r % 2 == 0:
            xs = (-0.24, 0.0, 0.24)
        else:
            xs = (-0.12, 0.12)
        for x in xs:
            out.append((x, z))
    return out


CIVILER = civiler()


def simule(x0, vx0, g, tohum, t_max=12.0, vuruslar=None):
    """Tek top: başlangıç x0 (şerit içinde), z = UST_Z + 0.45. Dönüş: [(t, x, z)], bitiş zamanı."""
    rnd = random.Random(tohum)
    x, z = x0, UST_Z + 0.45
    vx, vz = vx0, 0.0
    yol = [(0.0, x, z)]
    t = 0.0
    bitis = None
    duvar = SERIT_G / 2 - TOP_R
    while t < t_max:
        vz -= g * DT
        x += vx * DT
        z += vz * DT
        for ci, (cx, cz) in enumerate(CIVILER):
            dx, dz = x - cx, z - cz
            d = math.hypot(dx, dz)
            m = TOP_R + CIVI_R
            if d < m:
                nx, nz = dx / d, dz / d
                x, z = cx + nx * m, cz + nz * m
                vn = vx * nx + vz * nz
                if vn < 0:
                    if vuruslar is not None:
                        vuruslar.append((t, ci, -vn))
                    vx -= (1 + SEKME) * vn * nx
                    vz -= (1 + SEKME) * vn * nz
                    # tepe noktasına tam denk gelişte kararsızlığı kır
                    vx += rnd.uniform(-0.12, 0.12)
                    vx *= SURTUNME
                    vz *= SURTUNME
        if x > duvar:
            x = duvar
            vx = -abs(vx) * SEKME
        elif x < -duvar:
            x = -duvar
            vx = abs(vx) * SEKME
        if bitis is None and z < BITIS_Z:
            bitis = t
        if z < KOVA_TABAN + TOP_R:
            z = KOVA_TABAN + TOP_R
            if vz < 0:
                vz = -vz * 0.3 if abs(vz) > 0.3 else 0.0
            vx *= 0.9
        t += DT
        yol.append((t, x, z))
        if bitis is not None and t > bitis + 1.2:
            break
    return yol, bitis


def lider_degisim(yollar, t_bas, t_son, min_sure=0.35):
    """En alçaktaki topun kim olduğunun kaç kez değiştiği (kısa titreşimler sayılmaz)."""
    adim = 0.05
    liderler = []
    t = t_bas
    while t < t_son:
        zs = []
        for y in yollar:
            k = min(len(y) - 1, int(t / DT))
            zs.append(y[k][2])
        liderler.append(min(range(len(zs)), key=lambda i: zs[i]))
        t += adim
    # kalıcı lider dizisi
    seri = []
    i = 0
    while i < len(liderler):
        j = i
        while j < len(liderler) and liderler[j] == liderler[i]:
            j += 1
        if (j - i) * adim >= min_sure:
            if not seri or seri[-1] != liderler[i]:
                seri.append(liderler[i])
        i = j
    return seri


if __name__ == "__main__":
    import sys
    g = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    TG, HEDEF = 0.35, 6.45
    iyi = []
    for s in range(int(sys.argv[2]) if len(sys.argv) > 2 else 300):
        rnd = random.Random(1000 + s)
        yollar, bit = [], []
        for k in range(4):
            x0 = rnd.uniform(-0.05, 0.05)
            y, b = simule(x0, 0.0, g, 7919 * s + k)
            yollar.append(y)
            bit.append(b)
        if None in bit:
            continue
        bs = sorted(bit)
        kk = (HEDEF - TG) / bs[0]
        sahne = [TG + b * kk for b in bs]
        if sahne[2] > 7.2 or sahne[3] > 7.65:
            continue
        aralik = min(sahne[i + 1] - sahne[i] for i in range(3))
        sira = sorted(range(4), key=lambda i: bit[i])
        seri = lider_degisim(yollar, 0.6, bs[0])
        if aralik >= 0.2 and len(seri) >= 3 and seri[-1] == sira[0]:
            iyi.append((s, round(kk, 3), [round(x, 2) for x in sahne], seri, round(aralik, 2)))
    for r in iyi[:30]:
        print(r)
    print(len(iyi))
