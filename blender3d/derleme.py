"""
Uzun (yatay 1920x1080) derleme videosu: dikey döngüleri art arda dizer.

Her döngü --tur kez tekrar eder; ortada dikey kare, arkada aynı görüntünün bulanık ve koyulaştırılmış hali.
Bölümler arasında --gecis saniyelik görüntü ve ses geçişi. Sol altta küçük bölüm adı (isteğe bağlı).

Kullanım:
    python3 blender3d/derleme.py --cikti videolar/uzun-01-derleme.mp4 --tur 8 \
        videolar/3d-02-bosluk-topu.mp4:"Will it fit?" videolar/3d-03-spiral-merdiven.mp4:"Name the song" ...
"""
import argparse
import os
import subprocess
import tempfile

FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"


def bolum(girdi, ad, tur, cikti, gecici):
    vf = (
        "[0:v]split[a][b];"
        "[a]scale=1920:-2,crop=1920:1080,boxblur=40:2,eq=brightness=-0.12:saturation=1.15[bg];"
        "[b]scale=-2:1080[fg];"
        "[bg][fg]overlay=(W-w)/2:0,format=yuv420p"
    )
    if ad:
        yazi = os.path.join(gecici, os.path.basename(cikti) + ".txt")
        with open(yazi, "w") as f:
            f.write(ad)
        vf += (f",drawtext=fontfile={FONT}:textfile={yazi}:fontsize=44:fontcolor=white@0.85"
               ":borderw=4:bordercolor=black@0.4:x=60:y=h-110")
    vf += "[v]"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-stream_loop", str(tur - 1), "-i", girdi,
        "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", cikti,
    ], check=True)


def sure(yol):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", yol],
                       capture_output=True, text=True, check=True)
    return float(o.stdout.strip())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", required=True)
    p.add_argument("--tur", type=int, default=8)
    p.add_argument("--gecis", type=float, default=1.0)
    p.add_argument("bolumler", nargs="+", help="dosya.mp4[:Bölüm adı]")
    a = p.parse_args()

    with tempfile.TemporaryDirectory() as g:
        parcalar = []
        for i, b in enumerate(a.bolumler):
            yol, _, ad = b.partition(":")
            c = os.path.join(g, f"b{i:02d}.mp4")
            bolum(yol, ad, a.tur, c, g)
            parcalar.append(c)
            print("bölüm hazır:", yol, flush=True)

        girdiler, fv, fa = [], [], []
        for c in parcalar:
            girdiler += ["-i", c]
        son_v, son_a = "[0:v]", "[0:a]"
        ofset = 0.0
        for i in range(1, len(parcalar)):
            ofset += sure(parcalar[i - 1]) - a.gecis
            fv.append(f"{son_v}[{i}:v]xfade=transition=fade:duration={a.gecis}:offset={ofset:.3f}[v{i}]")
            fa.append(f"{son_a}[{i}:a]acrossfade=d={a.gecis}[a{i}]")
            son_v, son_a = f"[v{i}]", f"[a{i}]"
        n = len(parcalar) - 1
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", *girdiler,
            "-filter_complex", ";".join(fv + fa),
            "-map", f"[v{n}]", "-map", f"[a{n}]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.cikti,
        ], check=True)
    print("Hazır:", a.cikti)


if __name__ == "__main__":
    main()
