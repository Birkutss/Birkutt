#!/usr/bin/env python3
"""Hareketli yazılı YouTube Shorts üreticisi (1080x1920, 30 fps, sessiz).

Kullanım:  python3 shorts/uret.py shorts/videolar.json [video_id ...]
Çıktı:     videolar/<id>.mp4

Metinde **kelime** vurgulu (sarı) yazılır.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT_DIR = Path("/usr/share/fonts/opentype/inter")
F_BLACK = str(FONT_DIR / "Inter-Black.otf")
F_BOLD = str(FONT_DIR / "Inter-Bold.otf")
F_XBOLD = str(FONT_DIR / "Inter-ExtraBold.otf")

BG_TOP = (6, 46, 34)
BG_BOT = (3, 20, 16)
WHITE = (255, 255, 255)
ACCENT = (255, 214, 10)   # vurgu sarısı
GREEN = (34, 197, 94)
MUTED = (167, 196, 182)
CARD = (12, 70, 52)

# Shorts arayüzü alt ve sağ kenarı kapatır: içerik bu kutuda kalır.
SAFE_L, SAFE_R = 90, W - 150
SAFE_TOP, SAFE_BOT = 300, H - 420

_fonts = {}


def font(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def parse_rich(text):
    """'**Kaydet**, a' -> kelime listesi; her kelime [(parça, vurgu_mu), ...].
    Vurgu kelimenin ortasında bitebilir: **Play Store**'u -> tek kelime."""
    words, cur, hl = [], [], False
    buf = ""
    i = 0
    while i < len(text):
        if text.startswith("**", i):
            if buf:
                cur.append((buf, hl))
                buf = ""
            hl = not hl
            i += 2
            continue
        ch = text[i]
        if ch.isspace():
            if buf:
                cur.append((buf, hl))
                buf = ""
            if cur:
                words.append(cur)
                cur = []
        else:
            buf += ch
        i += 1
    if buf:
        cur.append((buf, hl))
    if cur:
        words.append(cur)
    return words


def word_len(fnt, word):
    return sum(fnt.getlength(t) for t, _ in word)


def wrap_rich(text, fnt, max_w):
    lines = []
    space = fnt.getlength(" ")
    for raw in text.split("\n"):
        cur, cur_w = [], 0
        for w in parse_rich(raw):
            ww = word_len(fnt, w)
            if cur and cur_w + space + ww > max_w:
                lines.append(cur)
                cur, cur_w = [], 0
            cur_w += (space if cur else 0) + ww
            cur.append(w)
        if cur:
            lines.append(cur)
    return lines


def draw_rich_lines(d, lines, fnt, x, y, align, color, alpha, line_h, max_w):
    space = fnt.getlength(" ")
    for line in lines:
        lw = sum(word_len(fnt, w) for w in line) + space * (len(line) - 1)
        lx = x + (max_w - lw) / 2 if align == "center" else x
        for w in line:
            for t, hl in w:
                d.text((lx, y), t, font=fnt, fill=(ACCENT if hl else color) + (alpha,))
                lx += fnt.getlength(t)
            lx += space
        y += line_h
    return y


def make_background():
    bg = Image.new("RGB", (W, H))
    px = bg.load()
    for yy in range(H):
        t = yy / H
        c = tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        for xx in range(W):
            px[xx, yy] = c
    return bg


def measure(el):
    """Bir öğenin yüksekliğini döndürür (yerleşim için)."""
    kind = el["tip"]
    if kind == "baslik":
        f = font(F_BLACK, el.get("boyut", 104))
        lines = wrap_rich(el["metin"], f, SAFE_R - SAFE_L)
        return len(lines) * int(f.size * 1.18)
    if kind == "metin":
        f = font(F_BOLD, el.get("boyut", 60))
        lines = wrap_rich(el["metin"], f, SAFE_R - SAFE_L)
        return len(lines) * int(f.size * 1.3)
    if kind == "etiket":
        return 96
    if kind == "adim":
        f = font(F_BOLD, 62)
        lines = wrap_rich(el["metin"], f, SAFE_R - SAFE_L - 150)
        return max(120, len(lines) * int(f.size * 1.28) + 44)
    if kind == "abone":
        return 150
    if kind == "bosluk":
        return el.get("px", 40)
    raise ValueError(kind)


def draw_element(layer, el, y, t_local):
    """t_local: öğenin göründüğü andan beri geçen saniye."""
    p = ease_out(t_local / 0.35)
    if p <= 0:
        return
    alpha = int(255 * p)
    dy = int((1 - p) * 60)
    d = ImageDraw.Draw(layer)
    kind = el["tip"]
    max_w = SAFE_R - SAFE_L
    if kind == "baslik":
        f = font(F_BLACK, el.get("boyut", 104))
        # hafif "pop" büyümesi yerine yukarı kayma + belirme
        lines = wrap_rich(el["metin"], f, max_w)
        draw_rich_lines(d, lines, f, SAFE_L, y + dy, el.get("hiza", "center"),
                        WHITE, alpha, int(f.size * 1.18), max_w)
    elif kind == "metin":
        f = font(F_BOLD, el.get("boyut", 60))
        lines = wrap_rich(el["metin"], f, max_w)
        color = tuple(el.get("renk", MUTED))
        draw_rich_lines(d, lines, f, SAFE_L, y + dy, el.get("hiza", "center"),
                        color, alpha, int(f.size * 1.3), max_w)
    elif kind == "etiket":
        f = font(F_XBOLD, 48)
        txt = el["metin"]
        tw = f.getlength(txt)
        bw, bh = tw + 64, 84
        bx = SAFE_L + (max_w - bw) / 2
        by = y + dy
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=42,
                            fill=GREEN + (alpha,))
        d.text((bx + 32, by + 14), txt, font=f, fill=(3, 20, 16, alpha))
    elif kind == "abone":
        # Kırmızı "ABONE OL" düğmesi; belirdikten sonra hafifçe nabız atar
        pulse = 1 + 0.04 * math.sin(max(0.0, t_local - 0.35) * 2 * math.pi * 1.4)
        f = font(F_BLACK, int(64 * pulse))
        txt = "ABONE OL"
        tw = f.getlength(txt)
        bw, bh = tw + 140, int(130 * pulse)
        bx = SAFE_L + (max_w - bw) / 2
        by = y + dy + (150 - bh) / 2
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2,
                            fill=(229, 9, 20, alpha))
        # oynat üçgeni
        tx, ty = bx + 50, by + bh / 2
        d.polygon([(tx, ty - 20), (tx, ty + 20), (tx + 32, ty)], fill=WHITE + (alpha,))
        d.text((bx + 100, by + (bh - f.size * 1.2) / 2), txt, font=f, fill=WHITE + (alpha,))
    elif kind == "adim":
        f = font(F_BOLD, 62)
        h = measure(el)
        by = y + dy
        d.rounded_rectangle([SAFE_L, by, SAFE_R, by + h], radius=28,
                            fill=CARD + (int(alpha * 0.95),))
        # numara dairesi
        cx, cy, r = SAFE_L + 62, by + h / 2, 36
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ACCENT + (alpha,))
        nf = font(F_BLACK, 44)
        n = str(el["no"])
        d.text((cx - nf.getlength(n) / 2, cy - 27), n, font=nf,
               fill=(3, 20, 16, alpha))
        lines = wrap_rich(el["metin"], f, max_w - 150)
        th = len(lines) * int(f.size * 1.28)
        draw_rich_lines(d, lines, f, SAFE_L + 120, by + (h - th) / 2 + 2, "left",
                        WHITE, alpha, int(f.size * 1.28), max_w - 150)


def render_video(spec, out_path):
    scenes = list(spec["sahneler"])
    if spec.get("abone_sonu", True):
        yarin = spec.get("yarin")
        ust = (f"Yarın: **{yarin}**" if yarin else "Her gün **1 para ipucu**")
        scenes.append({"sure": 2.4, "ogeler": [
            {"tip": "metin", "metin": ust, "boyut": 58, "renk": [255, 255, 255]},
            {"tip": "abone", "gecikme": 0.3},
            {"tip": "metin", "metin": "Kaçırmamak için abone ol", "boyut": 50,
             "gecikme": 0.6},
        ]})
    total = sum(s["sure"] for s in scenes)
    n_frames = int(total * FPS)
    bg = make_background()

    # Sabit üst bant: kanal adı
    brand = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(brand)
    bf = font(F_XBOLD, 40)
    name = spec.get("kanal", "@cebeparakalir")
    bd.text(((W - bf.getlength(name)) / 2, 150), name, font=bf,
            fill=GREEN + (255,))
    if spec.get("seri_no"):
        sf = font(F_XBOLD, 34)
        st_ = f"PARA İPUCU #{spec['seri_no']}"
        sw = sf.getlength(st_) + 48
        sx = (W - sw) / 2
        bd.rounded_rectangle([sx, 212, sx + sw, 264], radius=26,
                             fill=ACCENT + (255,))
        bd.text((sx + 24, 219), st_, font=sf, fill=(20, 30, 20, 255))

    # Video boyunca alt şerit: abone hatırlatma (son sahne hariç)
    serit = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(serit)
    tf = font(F_XBOLD, 40)
    yazi = "ABONE OL  ·  her gün 1 para ipucu"
    tw = tf.getlength(yazi)
    pw, ph = tw + 56 + 64, 84
    px, py = (W - pw) / 2, SAFE_BOT - ph + 40
    sd.rounded_rectangle([px, py, px + pw, py + ph], radius=42,
                         fill=(204, 24, 30, 235))
    cx, cy = px + 48, py + ph / 2
    sd.polygon([(cx - 12, cy - 16), (cx - 12, cy + 16), (cx + 16, cy)],
               fill=(255, 255, 255, 255))
    sd.text((px + 84, py + (ph - 48) / 2), yazi, font=tf,
            fill=(255, 255, 255, 255))
    SERIT_BAS = 2.0

    # Sahne başlangıç zamanları ve öğe yerleşimi
    starts, acc = [], 0.0
    for s in scenes:
        starts.append(acc)
        acc += s["sure"]
    layouts = []
    for s in scenes:
        gap = s.get("aralik", 36)
        heights = [measure(e) for e in s["ogeler"]]
        block = sum(heights) + gap * (len(heights) - 1)
        y = SAFE_TOP + (SAFE_BOT - SAFE_TOP - block) / 2
        ys = []
        for h in heights:
            ys.append(y)
            y += h + gap
        layouts.append(ys)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Ses olayları: sahne geçişinde whoosh, her öğe belirirken pop
    olaylar = []
    for i, (s, st) in enumerate(zip(scenes, starts)):
        if i > 0:
            olaylar.append((max(0.0, st - 0.12), "whoosh"))
        for el in s["ogeler"]:
            g = el.get("gecikme", 0.0)
            if i == 0 and g == 0:
                continue
            olaylar.append((st + g, "pop"))
    wav = out_path.with_suffix(".wav")
    if spec.get("ses", True):
        from ses import muzik_olustur
        muzik_olustur(total, olaylar, wav)
        audio_in = ["-i", str(wav)]
    else:
        audio_in = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        *audio_in,
        "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for fi in range(n_frames):
        t = fi / FPS
        si = max(i for i, st in enumerate(starts) if st <= t + 1e-9)
        s, st = scenes[si], starts[si]
        ts = t - st
        frame = bg.copy().convert("RGBA")
        frame.alpha_composite(brand)

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for el, y in zip(s["ogeler"], layouts[si]):
            tl = ts - el.get("gecikme", 0.0)
            if si == 0 and el.get("gecikme", 0.0) == 0:
                tl += 1.0   # kanca 0. karede tam görünür
            draw_element(layer, el, y, tl)
        # sahne sonu: son 0.2 sn'de sön (son sahne hariç)
        fade_left = s["sure"] - ts
        if si < len(scenes) - 1 and fade_left < 0.2:
            a = layer.getchannel("A").point(lambda v: int(v * fade_left / 0.2))
            layer.putalpha(a)
        frame.alpha_composite(layer)

        if spec.get("serit", True) and t >= SERIT_BAS and not (
                spec.get("abone_sonu", True) and si == len(scenes) - 1):
            k = min(1.0, (t - SERIT_BAS) / 0.3)
            if k < 1.0:
                sl = serit.copy()
                sl.putalpha(sl.getchannel("A").point(lambda v: int(v * k)))
                frame.alpha_composite(sl)
            else:
                frame.alpha_composite(serit)

        # alt ilerleme çubuğu
        fd = ImageDraw.Draw(frame)
        fd.rectangle([0, H - 14, W, H], fill=(255, 255, 255, 40))
        fd.rectangle([0, H - 14, int(W * (t / total)), H], fill=ACCENT + (255,))

        proc.stdin.write(frame.convert("RGB").tobytes())

    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit(f"ffmpeg hata verdi: {out_path}")
    wav.unlink(missing_ok=True)
    print(f"✓ {out_path}  ({total:.1f} sn)")


def main():
    spec_file = Path(sys.argv[1])
    only = set(sys.argv[2:])
    data = json.loads(spec_file.read_text(encoding="utf-8"))
    root = spec_file.resolve().parent.parent
    for v in data["videolar"]:
        if only and v["id"] not in only:
            continue
        render_video(v, root / "videolar" / f"{v['id']}.mp4")


if __name__ == "__main__":
    main()
