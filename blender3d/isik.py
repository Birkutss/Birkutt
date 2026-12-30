"""Otomatik ışık düzeltmesi (KALITE §14): orta bölgenin ortalama parlaklığını hedefe çeker, grileşen beyazı açar.

    python3 blender3d/isik.py videolar/x.mp4                       # yalnız ölç
    python3 blender3d/isik.py videolar/x.mp4 --cikti y.mp4         # hazır videoyu düzelt (ses aynen kopyalanır)
montaj.py bunu her videoda yazıdan önce kendisi uygular (--isik 0 kapatır). Yalnız numpy + ffmpeg ister."""
import argparse
import subprocess

import numpy as np

HEDEF, GAMA_UST = 0.52, 1.6
BANT = slice(58, 256)          # 320 satırın %18-80'i: üst yazı ve alt başlık şeridi ölçüme girmez
LUMA = np.array([.2126, .7152, .0722])


def kareler(girdi, fps=3):
    """girdi: ffmpeg giriş argümanları (ör. ['-i', 'x.mp4'])."""
    h = subprocess.run(["ffmpeg", "-v", "error", *girdi, "-vf", f"fps={fps},scale=180:320", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(h, np.uint8).reshape(-1, 320, 180, 3)[:, BANT] / 255.0


def uygula(a, g, wp):
    return np.clip(a / wp, 0, 1) ** (1 / g)


def coz(a, hedef=HEDEF):
    """Yalnız aydınlatır; zaten aydınlık videoya dokunmaz. (gama, beyaz noktası, doygunluk) verir."""
    if (a @ LUMA).mean() >= hedef - 0.02:
        return 1.0, 1.0, 1.0
    wp = float(np.clip(np.percentile(a.max(-1), 99.7) / 0.97, 0.82, 1.0))
    alt, ust = 1.0, GAMA_UST
    for _ in range(18):
        g = (alt + ust) / 2
        alt, ust = (g, ust) if (uygula(a, g, wp) @ LUMA).mean() < hedef else (alt, g)
    return g, wp, 1 + (g - 1) * 0.3


def suzgec(g, wp, doy):
    if g == wp == 1.0:
        return ""
    e = f"clip(pow(val/{255 * wp:.3f}\\,{1 / g:.4f})*255\\,0\\,255)"
    return f"format=gbrp,lutrgb=r='{e}':g='{e}':b='{e}',eq=saturation={doy:.3f}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--cikti")
    p.add_argument("--hedef", type=float, default=HEDEF)
    x = p.parse_args()
    a = kareler(["-i", x.video])
    g, wp, d = coz(a, x.hedef)
    print(f"parlaklik={(a @ LUMA).mean():.3f} -> {(uygula(a, g, wp) @ LUMA).mean():.3f} gama={g:.2f} beyaz={wp:.2f}")
    if x.cikti:
        s = suzgec(g, wp, d) or "null"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", x.video, "-vf", s, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "copy",
                        "-movflags", "+faststart", x.cikti], check=True)
        print("Hazır:", x.cikti)


if __name__ == "__main__":
    main()
