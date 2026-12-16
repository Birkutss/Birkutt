"""
Ball Battle: koddan üretilen, her gün yeni sonuç veren Shorts simülasyonu.

Takımlar (doğum ayları, burçlar, ülkeler...) dönen, boşluklu bir halkanın içinde zıplar.
Boşluktan kaçan top elenir; içeride kalan son top kazanır. Her duvar sekmesi telifsiz bir
melodinin sıradaki notasını çalar. Fizik tohum (seed) ile belirlenir: aynı tohum = aynı video.

Kullanım:
    python3 sim/ball_battle.py --ara 200                  # 35-50 sn süren, gerilimli tohumları bul
    python3 sim/ball_battle.py --seed 42 --video videolar/sim-ay-savasi.mp4
    python3 sim/ball_battle.py --seed 42 --takim burc --video videolar/sim-burc.mp4
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
ALT = 8                       # fizik alt adımı / kare
SR = 48000
CX, CY = W / 2, 1010
R_HALKA = 440
KALINLIK = 16
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_ORTA = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

TAKIMLAR = {
    "ay": {
        "baslik": "BIRTH MONTH BATTLE",
        "cagri": "Comment your birth month below",
        "soru": "Did your month win?",
        "adlar": ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"],
    },
    "burc": {
        "baslik": "ZODIAC BATTLE",
        "cagri": "Comment your zodiac sign below",
        "soru": "Did your sign win?",
        "adlar": ["ARI", "TAU", "GEM", "CAN", "LEO", "VIR", "LIB", "SCO", "SAG", "CAP", "AQU", "PIS"],
    },
}
RENKLER = ["#FF5A5F", "#FF9F1C", "#FFD23F", "#9BE564", "#2EC4B6", "#3A86FF", "#8338EC", "#FF006E",
           "#F15BB5", "#00BBF9", "#00F5D4", "#FEE440"]

# Telifsiz melodi: Beethoven "Ode to Joy" (kamu malı). MIDI nota numaraları.
MELODI = [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62,
          64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60,
          62, 62, 64, 60, 62, 64, 65, 64, 60, 62, 64, 65, 64, 62, 60, 62, 55,
          64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60]


# ============================================================================= fizik

class Sim:
    def __init__(self, seed, n=12, r=34, sure_maks=58.0):
        rng = np.random.default_rng(seed)
        self.n, self.r = n, r
        a = rng.uniform(0, 2 * np.pi, n)
        d = rng.uniform(0, R_HALKA - 80, n) ** 0.8 * (R_HALKA - 80) ** 0.2
        self.p = np.stack([CX + np.cos(a) * d, CY + np.sin(a) * d], 1)
        hiz = rng.uniform(450, 750, n)
        yon = rng.uniform(0, 2 * np.pi, n)
        self.v = np.stack([np.cos(yon) * hiz, np.sin(yon) * hiz], 1)
        self.canli = np.ones(n, bool)
        self.disari = np.zeros(n, bool)       # elendi, ekrandan düşüyor
        self.elenme = []                       # (zaman, indeks)
        self.olaylar = []                      # (zaman, tür, indeks)
        self.t = 0.0
        self.aci = rng.uniform(0, 2 * np.pi)   # boşluk merkezinin açısı
        self.donus = rng.choice([-1, 1]) * rng.uniform(1.0, 1.5)
        self.sure_maks = sure_maks
        self.yaklasma = 0                       # son iki top için "kıl payı" sayacı

    def bosluk(self):
        """Boşluk açısı (yarım genişlik): zamanla genişler, oyun mutlaka biter."""
        if self.t < 1.5:
            return math.radians(0.5)          # ilk 1.5 sn kapalı: izleyici takımları görsün
        return math.radians(8 + 24 * min(1.0, self.t / 55.0))

    def adim(self, dt):
        g = 520.0
        self.t += dt
        self.aci += self.donus * dt
        icerde = self.canli & ~self.disari
        self.v[:, 1] += g * dt
        self.p += self.v * dt

        # top-top çarpışması (eşit kütle, esnek)
        idx = np.where(icerde)[0]
        for ii in range(len(idx)):
            i = idx[ii]
            for j in idx[ii + 1:]:
                d = self.p[j] - self.p[i]
                dist = math.hypot(*d)
                if 0 < dist < 2 * self.r:
                    nrm = d / dist
                    ortus = 2 * self.r - dist
                    self.p[i] -= nrm * ortus / 2
                    self.p[j] += nrm * ortus / 2
                    rv = np.dot(self.v[j] - self.v[i], nrm)
                    if rv < 0:
                        self.v[i] += rv * nrm
                        self.v[j] -= rv * nrm
                        self.olaylar.append((self.t, "tik", i))

        # halka
        yb = self.bosluk()
        for i in idx:
            d = self.p[i] - (CX, CY)
            dist = math.hypot(*d)
            if dist > R_HALKA - KALINLIK / 2 - self.r:
                a = math.atan2(d[1], d[0])
                fark = (a - self.aci + math.pi) % (2 * math.pi) - math.pi
                if abs(fark) < yb - math.asin(min(1, self.r / R_HALKA)) * 0.6:
                    if dist > R_HALKA + self.r:          # boşluktan tamamen çıktı
                        self.disari[i] = True
                        self.elenme.append((self.t, i))
                        self.olaylar.append((self.t, "pop", i))
                    continue
                nrm = d / dist
                self.p[i] = (CX, CY) + nrm * (R_HALKA - KALINLIK / 2 - self.r)
                vn = np.dot(self.v[i], nrm)
                if vn > 0:
                    self.v[i] -= 2 * vn * nrm
                    # enerji koru: çok yavaşlarsa hafif it
                    s = math.hypot(*self.v[i])
                    if s < 620:
                        self.v[i] *= 620 / max(s, 1)
                    if s > 1300:
                        self.v[i] *= 1300 / s
                    self.olaylar.append((self.t, "nota", i))
        # ekrandan düşenler
        for i in np.where(self.disari & self.canli)[0]:
            if self.p[i][1] > H + 100:
                self.canli[i] = False

    def kalan(self):
        return int((~self.disari).sum())

    def bitti(self):
        return self.kalan() <= 1 or self.t >= self.sure_maks


def simule(seed, kayit=None):
    s = Sim(seed)
    dt = 1 / (FPS * ALT)
    kare = 0
    while not s.bitti():
        for _ in range(ALT):
            s.adim(dt)
        if kayit is not None:
            kayit.append((s.p.copy(), s.disari.copy(), s.canli.copy(), s.aci, s.bosluk(), s.t, s.kalan()))
        kare += 1
    return s


def tohum_ara(adet):
    """İyi tohum: 32-48 sn sürer, son iki top arasındaki düello en az 6 sn."""
    iyi = []
    for seed in range(adet):
        s = simule(seed)
        if s.kalan() != 1:
            continue
        sure = s.t
        son_iki = s.elenme[-1][0] - s.elenme[-2][0] if len(s.elenme) >= 2 else 0
        if 30 <= sure <= 50 and son_iki >= 5:
            iyi.append((seed, round(sure, 1), round(son_iki, 1)))
    return iyi


# ============================================================================= çizim

def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def arka_plan():
    y = np.linspace(0, 1, H)[:, None]
    ust, alt = np.array(_hex("#141633")), np.array(_hex("#05060F"))
    img = (ust * (1 - y) + alt * y)[:, None, :].repeat(W, 1)
    return img.astype(np.float32)


def yazi(d, xy, metin, boy, renk="white", font=FONT, merkez=True, kontur=8):
    f = ImageFont.truetype(font, boy)
    x, y = xy
    if merkez:
        w = d.textlength(metin, font=f)
        x -= w / 2
    d.text((x, y), metin, font=f, fill=renk, stroke_width=kontur, stroke_fill="#05060F")


def emoji(img, xy, karakter, boy):
    """Renkli emoji (Noto Color Emoji 109px'te çizilir, ölçeklenir)."""
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    except OSError:
        return
    tmp = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((0, 0), karakter, font=f, embedded_color=True)
    tmp = tmp.resize((int(136 * boy / 109), int(128 * boy / 109)), Image.LANCZOS)
    img.alpha_composite(tmp, (int(xy[0]), int(xy[1])))


def ciz(kayit, takim, sim, cikti_dir):
    os.makedirs(cikti_dir, exist_ok=True)
    adlar = TAKIMLAR[takim]["adlar"]
    bg = arka_plan()
    iz = bg.copy()
    font_top = ImageFont.truetype(FONT, 25)
    elenme_sirasi = [i for _, i in sim.elenme]
    kazanan = [i for i in range(sim.n) if not sim.disari[i]]
    kazanan = kazanan[0] if kazanan else None
    toplam = len(kayit) + int(3.0 * FPS)          # sona 3 sn kutlama
    for k in range(toplam):
        p, disari, canli, aci, yb, t, kalan = kayit[min(k, len(kayit) - 1)]
        bitis = k >= len(kayit)
        # iz efekti: önceki kareyi arka plana doğru söndür
        iz = iz * 0.80 + bg * 0.20
        img = Image.fromarray(iz.astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # halka (boşluklu yay), renk zamanla döner
        ton = (t * 40) % 360
        import colorsys
        rr, gg, bb = colorsys.hsv_to_rgb(ton / 360, 0.65, 1.0)
        halka_renk = (int(rr * 255), int(gg * 255), int(bb * 255), 255)
        bas = math.degrees(aci + yb)
        bit = math.degrees(aci - yb) + 360
        kutu = [CX - R_HALKA, CY - R_HALKA, CX + R_HALKA, CY + R_HALKA]
        d.arc(kutu, bas, bit, fill=halka_renk, width=KALINLIK)
        # toplar
        for i in range(len(p)):
            if not canli[i]:
                continue
            x, y = p[i]
            c = _hex(RENKLER[i % len(RENKLER)])
            r = 34
            d.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,), outline=(255, 255, 255, 255), width=3)
            w = d.textlength(adlar[i], font=font_top)
            d.text((x - w / 2, y - 15), adlar[i], font=font_top, fill="#0A0A14")
        # parlama: halka ve toplara hafif bloom
        bulanik = img.filter(ImageFilter.GaussianBlur(14))
        img = Image.blend(img, Image.alpha_composite(img, bulanik), 0.35)
        iz = np.asarray(img.convert("RGB")).astype(np.float32)

        # arayüz (ize karışmasın diye ayrı katman)
        ui = img.copy()
        u = ImageDraw.Draw(ui)
        yazi(u, (W / 2, 150), TAKIMLAR[takim]["baslik"], 78, "#FFD23F")
        if t < 4.0 and not bitis:
            yazi(u, (W / 2, 250), TAKIMLAR[takim]["cagri"], 46, "white", FONT_ORTA, kontur=6)
        else:
            yazi(u, (W / 2, 250), "Last ball inside wins", 44, "#C9D6FF", FONT_ORTA, kontur=6)
        if not bitis:
            yazi(u, (W / 2, 1500), f"{kalan} LEFT", 64, "white")
        # elenenler listesi (alt kısım, son 6)
        elenmis = [i for (tt, i) in sim.elenme if tt <= t]
        if elenmis and not bitis:
            satir = "OUT: " + "  ".join(adlar[i] for i in elenmis[-6:])
            yazi(u, (W / 2, 1600), satir, 36, "#FF6B6B", FONT_ORTA, kontur=5)
        if bitis and kazanan is not None:
            yazi(u, (W / 2, 1480), f"WINNER: {adlar[kazanan]}", 92, _hex(RENKLER[kazanan % len(RENKLER)]))
            yazi(u, (W / 2, 1610), TAKIMLAR[takim]["soru"], 50, "white", FONT_ORTA, kontur=6)
            emoji(ui, (W / 2 - 60, 1340 - 130), "🏆", 120)
        ui.convert("RGB").save(os.path.join(cikti_dir, f"k{k:05d}.png"), compress_level=1)
    return toplam


# ============================================================================= ses

def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pluck(f, sure=0.6):
    n = int(SR * sure)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t))
    return s * np.minimum(t / 0.004, 1) * np.exp(-t / 0.22)


def pop():
    n = int(SR * 0.25)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t / 0.05) + 200
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.06)


def fanfar():
    out = np.zeros(int(SR * 2.5))
    for k, m in enumerate([72, 76, 79, 84]):
        s = pluck(midi_hz(m), 1.6)
        a = int(k * 0.12 * SR)
        out[a:a + len(s)] += s * 0.6
    return out


def ses(sim, toplam_kare, yol):
    n = int(SR * toplam_kare / FPS) + SR
    L = np.zeros(n)
    nota_i = 0
    son = -1.0
    for t, tur, i in sim.olaylar:
        a = int(t * SR)
        if tur == "nota" and t - son > 0.06:
            s = pluck(midi_hz(MELODI[nota_i % len(MELODI)]))
            nota_i += 1
            son = t
            L[a:a + len(s)] += 0.5 * s[: max(0, n - a)]
        elif tur == "pop":
            s = pop()
            L[a:a + len(s)] += 0.5 * s[: max(0, n - a)]
    f = fanfar()
    a = int(sim.t * SR) + int(0.2 * SR)
    L[a:a + len(f)] += f[: max(0, n - a)]
    L /= max(1.0, np.abs(L).max() / 0.9)
    with wave.open(yol, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((L * 32767).astype(np.int16).tobytes())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--takim", default="ay", choices=list(TAKIMLAR))
    p.add_argument("--video")
    p.add_argument("--ara", type=int, help="ilk N tohumu dene, iyi olanları yaz")
    a = p.parse_args()
    if a.ara:
        for satir in tohum_ara(a.ara):
            print("seed=%d  süre=%.1fs  son düello=%.1fs" % satir)
        return
    kayit = []
    sim = simule(a.seed, kayit)
    print(f"süre {sim.t:.1f} sn, kalan {sim.kalan()}, elenme sırası {[i for _, i in sim.elenme]}")
    with tempfile.TemporaryDirectory() as td:
        kare = ciz(kayit, a.takim, sim, td)
        wav = os.path.join(td, "ses.wav")
        ses(sim, kare, wav)
        os.makedirs(os.path.dirname(os.path.abspath(a.video)), exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(td, "k%05d.png"),
                        "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", a.video], check=True)
    print("yazıldı:", a.video)


if __name__ == "__main__":
    main()
