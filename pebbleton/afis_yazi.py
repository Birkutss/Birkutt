"""
Sezon afişine başlık + parıltı (bloom) + vinyet ekler. Ayrıca kanal banner'ı (2560x1440) kırpar.

    python3 pebbleton/afis_yazi.py cikti/afis_s1.png --afis kanal_pebbleton/afis_s1.png --banner kanal_pebbleton/banner-2560x1440.png
"""
import argparse
import os
import subprocess

FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_ORTA = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def dt(metin, boy, y, renk="white", font=FONT, kenar=0, golge=10, aralik=0):
    return ("drawtext=fontfile={f}:text='{t}':fontsize={b}:fontcolor={r}:x=(w-text_w)/2:y={y}"
            ":borderw={k}:bordercolor=0x0B0820:shadowx=0:shadowy={g}:shadowcolor=0x000000AA").format(
        f=font, t=metin, b=boy, r=renk, y=y, k=kenar, g=golge)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("girdi")
    p.add_argument("--afis", required=True)
    p.add_argument("--banner")
    a = p.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(a.afis)), exist_ok=True)

    parilti = ("scale=1080:1920:flags=lanczos,split[a][b];"
               "[b]curves=all='0/0 0.6/0 1/1',gblur=sigma=28[g];"
               "[a][g]blend=all_mode=screen:all_opacity=0.45,eq=saturation=1.08,vignette=angle=PI/5")
    yazilar = ",".join([
        dt("AN ORIGINAL SHORTS SERIES", 34, 150, "0xC9D6FF", FONT_ORTA, golge=4),
        dt("PEBBLETON", 168, 205, "white", kenar=0, golge=14),
        dt("SEASON 1  ·  THE RED LIGHT", 52, 400, "0xFF5A4E", golge=6),
        dt("The sky just cracked.", 46, 1700, "white", FONT_ORTA, golge=6),
        dt("NEW EPISODE EVERY DAY", 36, 1775, "0xFFD23F", golge=4),
    ])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.girdi,
                    "-filter_complex", f"[0:v]{parilti},{yazilar}", "-frames:v", "1", a.afis], check=True)
    print("afiş:", a.afis)

    if a.banner:
        # Banner: afişin üst yarısındaki gökyüzü + kasaba, 16:9, ortada güvenli alan (1546x423) içinde başlık
        yaz = ",".join([
            ("drawtext=fontfile={f}:text='PEBBLETON':fontsize=170:fontcolor=white:x=(w-text_w)/2:y=(h/2)-150"
             ":shadowx=0:shadowy=12:shadowcolor=0x000000AA").format(f=FONT),
            ("drawtext=fontfile={f}:text='SEASON 1  ·  THE RED LIGHT  ·  NEW EPISODE EVERY DAY':fontsize=46"
             ":fontcolor=0xFFD23F:x=(w-text_w)/2:y=(h/2)+50:shadowx=0:shadowy=6:shadowcolor=0x000000AA").format(f=FONT),
        ])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.girdi, "-filter_complex",
                        f"[0:v]scale=2560:-1:flags=lanczos,crop=2560:1440:0:900,{parilti.replace('scale=1080:1920:flags=lanczos,', '')},{yaz}",
                        "-frames:v", "1", a.banner], check=True)
        print("banner:", a.banner)


if __name__ == "__main__":
    main()
