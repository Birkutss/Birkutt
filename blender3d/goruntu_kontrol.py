"""Yükleme öncesi teknik denetim (KALITE §8 + §14): python3 blender3d/goruntu_kontrol.py videolar/x.mp4 [...]
Biçim, parlaklık, ani ışık sıçraması, donma, bantlaşma (Netflix CAMBI; araclar_kur.sh kuruluysa) ve ses."""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from isik import LUMA, kareler  # noqa: E402

KOK = os.environ.get("PIXELDROP_VMAF", os.path.expanduser("~/.pixeldrop/vmaf/libvmaf/build"))


def cambi(v):
    if not os.path.exists(f"{KOK}/tools/vmaf"):
        return None
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", "fps=2", "-pix_fmt", "yuv420p", f"{t}/a.y4m"], check=True)
        subprocess.run([f"{KOK}/tools/vmaf", "-r", f"{t}/a.y4m", "-d", f"{t}/a.y4m", "--no_prediction", "--feature",
                        "cambi", "--json", "-o", f"{t}/a.json", "-q"], check=True, env={**os.environ, "LD_LIBRARY_PATH": f"{KOK}/src"})
        return json.load(open(f"{t}/a.json"))["pooled_metrics"]["cambi"]["mean"]


def denetle(v):
    s, hata = [], False

    def yaz(ad, deger, ok, uyari=False):
        nonlocal hata
        hata |= not ok and not uyari
        s.append(f"  {'OK   ' if ok else 'UYARI' if uyari else 'HATA '} {ad}: {deger}")
    ak = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", v], capture_output=True, text=True).stdout)["streams"]
    g = next(a for a in ak if a["codec_type"] == "video")
    yaz("biçim", f"{g['width']}x{g['height']} {float(g['duration']):.1f} sn", (g["width"], g["height"]) == (1080, 1920) and len(ak) == 2)
    Y = (kareler(["-i", v], 30) @ LUMA).mean((1, 2))
    yaz("parlaklık (hedef ≥0,45)", f"{Y.mean():.3f}", Y.mean() >= 0.45)
    d = np.abs(np.diff(Y))
    yaz("ışık sıçraması", f"{d.max():.3f} @ {(d.argmax() + 1) / 30:.2f} sn", d.max() < 0.15, uyari=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", v, "-vf", "freezedetect=n=0.0003:d=0.5", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    donma = re.findall(r"freeze_start: ([0-9.]+)", r)
    yaz("donma >0,5 sn", donma or "yok", not donma, uyari=True)
    lufs = float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)[-1])
    tepe = float(re.findall(r"Peak:\s+(-?[0-9.]+) dBFS", r)[-1])
    yaz("ses", f"{lufs} LUFS, tepe {tepe} dBFS", abs(lufs + 14) <= 1 and tepe <= -1)
    c = cambi(v)
    yaz("bantlaşma (CAMBI <5)", "ölçülmedi (araclar_kur.sh)" if c is None else f"{c:.2f}", c is not None and c < 5, uyari=c is None)
    return f"{os.path.basename(v)}: {'HATA' if hata else 'GEÇTİ'}\n" + "\n".join(s), hata


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as h:
        son = list(h.map(denetle, sys.argv[1:]))
    print("\n".join(x[0] for x in son))
    sys.exit(any(x[1] for x in son))
