"""
"Ten Seconds" fragmanı: ses tasarımı + başlıklar + son montaj.

Kullanım: python3 teaser_ten_seconds.py KLASOR CIKTI.mp4
KLASOR içinde: a.mp4 (ham klip), s1.mp4 s2.mp4 s3.mp4 (yavaşlatılmış 1080x1920 24 fps planlar)
s1/s2/s3: a.mp4'ten (başlangıç, süre, yavaşlatma) = (0, 2.44, 1.2) (2.47, 3.04, 1.4) (5.56, 2.46, 1.35)
  ffmpeg -ss BAS -t SURE -i a.mp4 -an -vf "setpts=ORAN*(PTS-STARTPTS),minterpolate=fps=24:mi_mode=mci:
  mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none,scale=-2:1920:flags=lanczos,crop=1080:1920,
  unsharp=5:5:0.5:3:3:0" -c:v libx264 -crf 14 -pix_fmt yuv420p sN.mp4
Klibin kendi sesi taban katmandır; diğer bütün sesler burada sentezlenir (telifli örnek yok).
"""
import subprocess, sys, wave
import numpy as np

K, CIKTI = sys.argv[1], sys.argv[2]
SR = 48000
# kesim noktaları (sn)
T1 = 69 / 24; T2 = T1 + 1.0; T3 = T2 + 100 / 24; T4 = T3 + 77 / 24
T5 = T4 + 1.0; T6 = T5 + 2.0; SON = T6 + 3.0
N = int(SON * SR)
rng = np.random.default_rng(7)
mix = np.zeros((N, 2)); yanki = np.zeros((N, 2))


def bant(x, lo, hi):
    """Yumuşak kenarlı FFT bant geçiren."""
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    return np.fft.irfft(F / np.sqrt(1 + (lo / f) ** 6) / np.sqrt(1 + (f / hi) ** 6), len(x))


def gurultu(sure, lo, hi):
    x = bant(rng.standard_normal(int(sure * SR)), lo, hi)
    return x / (np.abs(x).max() + 1e-9)


def ekle(x, t, db, pan=0.0, gonder=0.0):
    i = int(t * SR); x = x[: max(0, N - i)] * 10 ** (db / 20)
    a = (pan + 1) * np.pi / 4
    st = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    mix[i:i + len(x)] += st; yanki[i:i + len(x)] += st * gonder


def kenar(x, a, b):
    n = len(x); t = np.arange(n) / SR
    return x * np.clip(t / a, 0, 1) * np.clip((n / SR - t) / b, 0, 1)


def darbe(sure=2.5, f0=95, f1=32):
    t = np.arange(int(sure * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.07)
    s = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / (sure / 4))
    return s * .9 + bant(rng.standard_normal(len(t)), 60, 900) * np.exp(-t / .09) * .8


def giciriti(sure, f0):
    """Bükülen metal: tutunup kayan titreşimle uyarılan, uyumsuz rezonanslar."""
    n = int(sure * SR); t = np.arange(n) / SR
    egri = 1 + .18 * np.sin(2 * np.pi * t / sure * .8 + rng.uniform(0, 6)) + .02 * np.sin(2 * np.pi * 5.3 * t)
    faz = 2 * np.pi * np.cumsum(f0 * egri) / SR
    s = sum(np.sin(faz * r + 2 * np.sin(faz * .5)) * g for r, g in
            [(1, 1), (1.47, .6), (2.09, .5), (2.76, .3), (4.1, .15)])
    tane = np.clip(gurultu(sure, 3, 28) * 2.2 + .25, 0, 1)
    s = s * tane + .5 * gurultu(sure, 700, 3500) * tane
    return kenar(s / np.abs(s).max(), .15, .4)


def damla(f):
    t = np.arange(int(.09 * SR)) / SR
    return np.sin(2 * np.pi * (f * t + f * 3 * t ** 2)) * np.exp(-t / .018) * np.clip(t / .002, 0, 1)


# --- taban: klibin kendi sesi, planlarla aynı oranda yavaşlatılmış
def taban(bas, sure, oran, t, db):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(bas), "-t", str(sure), "-i", f"{K}/a.mp4",
                        "-af", f"atempo={1/oran},aresample={SR}", "-ac", "2", "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    x = np.frombuffer(b, np.float32).reshape(-1, 2).astype(float)
    x = np.stack([kenar(x[:, c], .03, .06) for c in (0, 1)], 1) * 10 ** (db / 20)
    i = int(t * SR); x = x[:N - i]; mix[i:i + len(x)] += x
    yanki[i:i + len(x)] += x * .12


taban(0, 2.44, 1.2, 0, -3)
taban(2.47, 3.04, 1.4, T2, -7)
taban(5.56, 2.46, 1.35, T3, -4)

# --- plan 1: yağmur, uzak siren, kalabalık telaşı, kelepçe klikleri, artan gerilim
for p in (-.8, .8):
    ekle(kenar(gurultu(T1, 1800, 9000), .02, .02), 0, -27, p)
t = np.arange(int(T1 * SR)) / SR
f = 310 + 130 * np.sin(2 * np.pi * .3 * t - 1.2)
siren = np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(f) / SR))
ekle(kenar(bant(siren, 200, 1300), .05, .01), 0, -21, -.3, .8)
for tk, p in [(.55, -.4), (1.15, .5), (1.6, -.1), (2.05, .35), (2.4, -.5)]:
    n = int(.12 * SR); tt = np.arange(n) / SR
    kl = sum(np.sin(2 * np.pi * q * tt) for q in (1870, 2930, 4410)) / 3 * np.exp(-tt / .02)
    kl += .8 * bant(rng.standard_normal(n), 900, 7000) * np.exp(-tt / .006)
    ekle(kl, tk, -19, p, .35); ekle(kl * .7, tk + .07, -19, p, .35)
yuk = gurultu(1.6, 300, 5000) * np.linspace(0, 1, int(1.6 * SR)) ** 3
ekle(yuk, T1 - 1.6, -13)

# --- siyah ekran: her şey kesilir, alçak darbe + kulak çınlaması + kalp
ekle(darbe(2.2), T1, -5, 0, .35)
t = np.arange(int(3.2 * SR)) / SR
ekle(np.sin(2 * np.pi * 5200 * t) * np.exp(-t / 1.0), T1 + .03, -36)


def kalp(t0, db):
    for d, g in ((0, 0), (.21, -4)):
        n = int(.22 * SR); tt = np.arange(n) / SR
        ekle(np.sin(2 * np.pi * (46 * tt + .9 * (1 - np.exp(-tt / .02)))) * np.exp(-tt / .055)
             * np.clip(tt / .004, 0, 1), t0 + d, db + g)


kalp(T1 + .5, -9)
# --- plan 2-3: ağırlıksızlık
sure = T4 - T2; t = np.arange(int(sure * SR)) / SR
dron = sum(np.sin(2 * np.pi * q * t + 1.5 * np.sin(2 * np.pi * .13 * t + q)) for q in (36.7, 55, 73.6, 110.4)) / 4
ekle(kenar(dron, .8, .05) * (.5 + .5 * t / sure), T2, -11)
for i, s0 in enumerate(np.arange(T2 + 1.0, T3 - .1, .035)):      # yükselen su kürecikleri
    if rng.random() < .75:
        ekle(damla(rng.uniform(900, 3200)), s0 + rng.uniform(0, .03), rng.uniform(-37, -27), rng.uniform(-.9, .9), .5)
for t0, d, fr, p, db in [(T2 + 1.3, 1.7, 118, -.7, -17), (T2 + 2.3, 1.8, 87, .7, -15),
                         (T3 + .2, 1.6, 142, .6, -18), (T3 + 1.4, 1.6, 96, -.6, -16)]:
    ekle(giciriti(d, fr), t0, db, p, .55)
ruz = gurultu(T4 - T3, 180, 1100); t = np.arange(len(ruz)) / SR   # kuryenin rüzgârı
ekle(kenar(ruz * (.3 + .7 * (t / t[-1]) ** 1.5), .1, .02), T3, -14)
ekle(darbe(1.2, 70, 34), T3, -13, 0, .2)
for k, t0 in enumerate(np.linspace(T2 + .9, T4 - .35, 8)):        # hızlanan kalp
    kalp(T2 + .9 + (T4 - T2 - 1.2) * (1 - (1 - k / 7) ** 1.35), -12 + k * .5)
adim = (T4 - T2) / 10
for k in range(10):                                               # sayaç tikleri
    n = int(.05 * SR); tt = np.arange(n) / SR
    ekle(np.sin(2 * np.pi * 1450 * tt) * np.exp(-tt / .009), T2 + k * adim, -25 + k * .7, 0, .25)
n = int(2.2 * SR); t = np.arange(n) / SR                          # finale yükselen ton
r = sum(np.sin(2 * np.pi * np.cumsum(q * 2 ** (t / 2.2 * 1.2)) / SR) for q in (110, 116.5, 220, 233))
ekle(r / 4 * (t / 2.2) ** 2.5, T4 - 2.2, -13, 0, .3)

# --- 00:00 -> neredeyse sessizlik, sonra cümle ve başlık darbeleri
t = np.arange(int(.9 * SR)) / SR
ekle(kenar(np.sin(2 * np.pi * 1450 * t), .003, .1), T4, -27, 0, .4)
ekle(darbe(2.6, 80, 30), T5, -8, 0, .5)
ekle(giciriti(1.7, 70), T5 + .3, -21, -.3, .9)
ekle(darbe(3.0, 120, 29), T6, -3, 0, .7)
t = np.arange(int(3 * SR)) / SR
ekle(kenar(sum(np.sin(2 * np.pi * q * t) for q in (36.7, 55, 110, 130.8)) / 4, .02, 1.6), T6, -13, 0, .4)

# --- yankı: iki kanalda ayrı, üstel sönen gürültü yanıtı (bina arası cadde)
L = int(2.4 * SR); tt = np.arange(L) / SR
for c in (0, 1):
    ir = bant(rng.standard_normal(L), 120, 4500) * np.exp(-tt / .5) * np.clip(tt / .02, 0, 1)
    ir /= np.sqrt((ir ** 2).sum())
    m = 1 << int(np.ceil(np.log2(N + L)))
    mix[:, c] += np.fft.irfft(np.fft.rfft(yanki[:, c], m) * np.fft.rfft(ir, m), m)[:N] * .55
mix = np.tanh(mix * 1.1)
son = np.clip((SON - np.arange(N) / SR) / .5, 0, 1)[:, None]
mix = mix * son / np.abs(mix).max() * .85
with wave.open(f"{K}/ses.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())

# --- görüntü ve başlıklar
F = "/usr/share/fonts/opentype/inter/InterDisplay-"


def yazi(s, a, b, boy, y, kal="Bold", renk="white", acil=.25, kap=.2):
    s = s.replace("\\", "\\\\").replace(":", r"\:").replace("'", "\u2019")
    al = f"clip((t-{a:.3f})/{acil}\\,0\\,1)*clip(({b:.3f}-t)/{kap}\\,0\\,1)"
    return (f"drawtext=fontfile={F}{kal}.otf:text='{s}':fontsize={boy}:fontcolor={renk}:x=(w-tw)/2:y={y}"
            f":alpha='{al}':shadowcolor=black@0.55:shadowx=0:shadowy=4:enable='between(t,{a:.3f},{b:.3f})'")


v = [yazi("EVERY DAY AT 6:00 PM", .15, T1, 74, 1290, kap=.05),
     yazi("GRAVITY SHUTS OFF", T1 + .04, T2, 88, "(h-th)/2", acil=.04, kap=.05)]
for k in range(10):
    v.append(yazi(f"00:{10-k:02d}", T2 + k * adim, T2 + (k + 1) * adim, 96, 270, "SemiBold",
                  "white", .01, .01))
v += [yazi("00:00", T4, T5, 150, "(h-th)/2", "SemiBold", "0xff4a3d", .01, .15),
      yazi("TODAY,", T5, T6, 78, 860), yazi("IT DIDN'T COME BACK", T5 + .25, T6, 78, 970),
      yazi("TEN SECONDS", T6, SON, 138, 850, acil=.05, kap=.6),
      yazi("EPISODE 1  /  COMING SOON", T6 + .7, SON, 44, 1040, "Medium", "0xc8d0d4", .5, .6)]
siyah = "color=black:s=1080x1920:r=24:d="
fc = ("[0:v]setpts=PTS-STARTPTS,fps=24,setsar=1[a];[1:v]setpts=PTS-STARTPTS,fps=24,setsar=1[b];"
      "[2:v]setpts=PTS-STARTPTS,fps=24,setsar=1[c];"
      f"{siyah}1[k1];{siyah}{SON-T4:.4f}[k2];[a][k1][b][c][k2]concat=n=5:v=1:a=0,"
      + ",".join(v) + ",noise=alls=3:allf=t,format=yuv420p[v]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{K}/s1.mp4", "-i", f"{K}/s2.mp4", "-i", f"{K}/s3.mp4",
                "-i", f"{K}/ses.wav", "-filter_complex", fc, "-map", "[v]", "-map", "3:a",
                "-af", "volume=3dB,alimiter=limit=0.84:level=false", "-ar", "48000", "-c:v", "libx264", "-crf", "20", "-maxrate", "14M", "-bufsize", "28M",
                "-preset", "fast", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", CIKTI], check=True)
print("sure", SON)
