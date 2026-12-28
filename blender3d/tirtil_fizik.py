"""
Peynir duvara tırmanan tırtıl: gövde duvar eğrisi boyunca tek serbestlik derecesiyle hareket eder.

Her bacak basma sırasında yere yaylı tutunur; tek bacağın taşıyabileceği kuvvet sınırlıdır (F0). Sınır aşılırsa ayak kayar
ve o adım boyunca yalnız kayma sürtünmesi verir. Duvar yukarı doğru dikleştikçe gövdenin ağırlığı daha çok bacak ister:
kaç bacağın nereye kadar çıktığı elle yazılmadı, benzetimden çıkar.
"""
import math

FPS = 30
TEMPO = 1.15                   # gösterim hızı (benzetim zamanı / video zamanı)
G = 14.0
SP, NSEG = 0.27, 8             # gövde boğum aralığı ve sayısı (0: baş)
DUZ, KAVIS, DUVAR = 1.75, 2.5, 3.3    # düz, hızla dikleşen kısım, duvar (yay uzunlukları, x=0'dan)
A1, A2 = math.radians(56), math.radians(84)
RD = 0.95                      # tepedeki yuvarlak dudak yarıçapı
PES = 0.42                     # bu kadar süre yükselemeyen tırtıl bırakır (her deneme için aynı kural)
V0 = {0: 2.9}                  # bacaksız olan yalnız hamle yapabilir
SMIN = 0.0                     # kuyruğun dayandığı minder
F0 = 0.31 * G                 # bir bacağın tutunma sınırı (dinlenmişken)
YOR0, YOR = 1.5, 4.5           # bu süreden sonra bacaklar yorulur: tutunma doğrusal azalır (her deneme için aynı)
K, KD, MUK = 60.0, 2.0, 0.8
VW, ADIM, DUTY = 2.3, 0.15, 0.6
TS = 2 * ADIM / VW
CEV = TS / DUTY
BACAK = [0, 2, 4, 8, 16]
YER = {0: [], 2: [2], 4: [1, 6], 8: [1, 3, 5, 7], 16: list(range(8))}      # bacak çiftlerinin boğumları
S0 = SMIN + SP * (NSEG - 1) + 0.30
HEDEF = DUZ + KAVIS + DUVAR + RD * A2 + 0.62         # başın çileğe değdiği yer


def aci(s):
    if s < DUZ:
        return 0.0
    s -= DUZ
    if s < KAVIS:
        u = s / KAVIS
        return A1 * (0.35 * u + 0.65 * u * u * (3 - 2 * u))
    s -= KAVIS
    if s < DUVAR:
        return A1 + (A2 - A1) * s / DUVAR
    s -= DUVAR
    return max(0.0, A2 - s / RD)


_ds = 0.005
_T = [(-3.0, 0.0)]
for _i in range(int(16 / _ds)):
    _a = aci(-3.0 + (_i + 0.5) * _ds)
    _T.append((_T[-1][0] + _ds * math.cos(_a), _T[-1][1] + _ds * math.sin(_a)))


def nokta(s):
    """Yay uzunluğu s -> (x, z)."""
    q = (s + 3.0) / _ds
    i = max(0, min(len(_T) - 2, int(q)))
    f = q - i
    return _T[i][0] + (_T[i + 1][0] - _T[i][0]) * f, _T[i][1] + (_T[i + 1][1] - _T[i][1]) * f


def tur(n, s, v, sure_max=8.0, dt=1 / 3000):
    """n bacakla bir deneme. Kareler: (s, v, [(boğum, yan, ayak s, kalkış 0..1, kayıyor)]), olaylar, bitiş nedeni."""
    bacak = [[b, y, (0.31 * j + 0.5 * q) % 1.0, None, False] for j, b in enumerate(YER[n]) for q, y in enumerate((-1, 1))]
    kare, olay, tepe = [], [], s
    adimk = round(TEMPO / FPS / dt)
    dustu = birak = False
    ts = 0.0
    for q in range(int(sure_max / dt)):
        t = q * dt
        guc = min(1.0, t / 0.15)
        f0 = F0 * max(0.05, 1 - max(0.0, t - YOR0) / YOR)
        F = 0.0
        ayak = []
        if not birak and t - ts > PES and aci(s) > 0.2:
            birak = True
            olay.append((t, "birak", 0))
        for b in bacak:
            f = (t / CEV + b[2]) % 1.0
            kalca = s - b[0] * SP
            if f < DUTY:
                ofs = ADIM - 2 * ADIM * f / DUTY
                if b[3] is None:
                    b[3], b[4] = kalca + ofs, False
                    olay.append((t, "adim", b[0]))
                gerilme = b[3] - (kalca + ofs)
                f_ = K * gerilme + KD * (VW - v)
                if not b[4] and abs(f_) > f0 * guc + 1e-9 and t > 0.15:
                    b[4] = True
                    olay.append((t, "kay", b[0]))
                if b[4]:
                    f_ = math.copysign(MUK * f0, VW - v)
                    b[3] = kalca + ofs
                elif abs(f_) > f0:
                    f_ = math.copysign(f0, f_)
                if birak:
                    f_, b[3], b[4] = 0.0, kalca + ofs, True
                F += f_ * guc
                if q % adimk == 0:
                    ayak.append((b[0], b[1], b[3], 0.0, b[4]))
            else:
                b[3] = None
                u = (f - DUTY) / (1 - DUTY)
                if q % adimk == 0:
                    ayak.append((b[0], b[1], kalca - ADIM + 2 * ADIM * (u * u * (3 - 2 * u)), math.sin(math.pi * u), False))
        if q % adimk == 0:
            kare.append((s, v, ayak))
        ag = sum(math.sin(aci(s - i * SP)) for i in range(NSEG)) / NSEG
        no = sum(math.cos(aci(s - i * SP)) for i in range(NSEG)) / NSEG
        F -= G * ag + 0.35 * v
        F -= math.copysign(min(0.06 * G * no, abs(v) / dt), v)
        kuyruk = s - (NSEG - 1) * SP - 0.22
        if kuyruk < SMIN - 0.22:
            d = SMIN - 0.22 - kuyruk
            F += 900 * d - (22 * v if v < 0 else 34 * v)
            if not dustu and t > 0.6:
                dustu = True
                olay.append((t, "minder", -v))
                son = t
        v += F * dt
        s += v * dt
        if s > tepe + 0.004:
            tepe, ts = s, t
        if dustu and t > son + 0.30:
            return kare, [(a / TEMPO, b, c) for a, b, c in olay], "dustu", tepe, s
        if s >= HEDEF:
            return kare, [(a / TEMPO, b, c) for a, b, c in olay], "tepe", tepe, s
    return kare, [(a / TEMPO, b, c) for a, b, c in olay], "sure", tepe, s


if __name__ == "__main__":
    print("hedef", round(HEDEF, 2), "duvar sonu", DUZ + KAVIS + DUVAR, "tepe xz", [round(a, 2) for a in nokta(HEDEF)])
    for n in BACAK:
        k, o, neden, tepe, s = tur(n, S0, V0.get(n, 1.0))
        kay = [round(t, 2) for t, a, _ in o if a == "kay"]
        print(n, neden, f"{len(k)/FPS:.2f}s tepe {tepe:.2f} ({math.degrees(aci(tepe)):.0f} derece, z={nokta(tepe)[1]:.2f}) kayma {len(kay)} ilk {kay[:3]} son s {s:.2f}")
