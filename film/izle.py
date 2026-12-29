"""
Bir videoyu "izler ve dinler": bakılacak kare tablosu, ses grafiği ve ölçüm raporu üretir.

    /opt/studyo/ortam/bin/python film/izle.py video.mp4 --cikti cikti/izle

Çıktılar: kareler.png (zaman damgalı kareler), ses.png (dalga + spektrogram), rapor.json
"""
import argparse
import json
import os
import subprocess

import cv2
import librosa
import matplotlib
import numpy as np
import pyloudnorm

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

STUDYO = os.environ.get("STUDYO", "/opt/studyo")


def ses_oku(video, sr, kanal):
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", str(kanal), "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(ham, np.float32).reshape(-1, kanal)


def goruntu(video, cikti, adet):
    v = cv2.VideoCapture(video)
    fps, kareler, kucuk = v.get(cv2.CAP_PROP_FPS), [], []
    while True:
        var, k = v.read()
        if not var:
            break
        yuk = int(k.shape[0] * 240 / k.shape[1])
        kareler.append(cv2.resize(k, (240, yuk), interpolation=cv2.INTER_AREA))
        kucuk.append(cv2.cvtColor(cv2.resize(k, (64, 64), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(float))
    n = len(kareler)
    secim = np.unique(np.linspace(0, n - 1, min(adet, n)).round().astype(int))
    hucreler = []
    for i in secim:
        h = kareler[i].copy()
        cv2.putText(h, f"{i / fps:.2f}s", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
        cv2.putText(h, f"{i / fps:.2f}s", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        hucreler.append(h)
    sutun = 6
    while len(hucreler) % sutun:
        hucreler.append(np.zeros_like(hucreler[0]))
    cv2.imwrite(f"{cikti}/kareler.png", np.vstack([np.hstack(hucreler[i:i + sutun]) for i in range(0, len(hucreler), sutun)]))
    fark = np.array([np.abs(b - a).mean() for a, b in zip(kucuk, kucuk[1:])]) if n > 1 else np.zeros(1)
    return {"fps": round(fps, 3), "kare": n, "sure_sn": round(n / fps, 2),
            "ortalama_parlaklik_0_255": round(float(np.mean(kucuk)), 1),
            "ilk_1sn_hareket": round(float(fark[:int(fps)].mean()), 2),
            "ortalama_hareket": round(float(fark.mean()), 2),
            "dongu_farki_son_ilk": round(float(np.abs(kucuk[-1] - kucuk[0]).mean()), 2)}


def kesmeler(video):
    from scenedetect import ContentDetector, detect
    return [round(s[0].seconds, 2) for s in detect(video, ContentDetector())[1:]]


def ses(video, cikti):
    x = ses_oku(video, 48000, 2)
    if not len(x):
        return {"ses": "yok"}
    mono, sure = x.mean(1), len(x) / 48000
    r = {"tepe_dbfs": round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 1)}
    if sure > 0.5:
        r["lufs"] = round(float(pyloudnorm.Meter(48000).integrated_loudness(x.astype(float))), 1)
    r["sessiz_bolum_orani"] = round(float((librosa.feature.rms(y=mono)[0] < 10 ** (-50 / 20)).mean()), 2)
    r["vuruslar_sn"] = [round(float(t), 2) for t in librosa.onset.onset_detect(y=mono, sr=48000, units="time")][:60]

    fig, (a, b) = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    a.plot(np.arange(len(mono))[::48] / 48000, mono[::48], lw=0.5)
    a.set_ylim(-1, 1)
    a.set_title("Dalga")
    mel = librosa.power_to_db(librosa.feature.melspectrogram(y=mono, sr=48000, n_mels=128, fmax=16000), ref=np.max)
    librosa.display.specshow(mel, sr=48000, x_axis="time", y_axis="mel", fmax=16000, ax=b)
    b.set_title("Spektrogram")
    fig.tight_layout()
    fig.savefig(f"{cikti}/ses.png", dpi=80)

    # Ne duyuluyor? (AudioSet, 527 ses sınıfı)
    import sherpa_onnx as so
    m = f"{STUDYO}/modeller/etiket"
    et = so.AudioTagging(so.AudioTaggingConfig(model=so.AudioTaggingModelConfig(
        zipformer=so.OfflineZipformerAudioTaggingModelConfig(model=f"{m}/model.onnx"), num_threads=2),
        labels=f"{m}/etiketler.csv", top_k=4))
    x16 = ses_oku(video, 16000, 1)[:, 0]
    r["duyulan"] = {}
    for bas in range(0, len(x16), 32000):
        p = x16[bas:bas + 32000]
        if len(p) < 8000:
            break
        s = et.create_stream()
        s.accept_waveform(16000, p)
        r["duyulan"][f"{bas // 16000}s"] = [f"{o.name} {o.prob:.2f}" for o in et.compute(s)]

    # Konuşma var mı, ne diyor?
    from faster_whisper import WhisperModel
    bolumler, bilgi = WhisperModel("small", device="cpu", compute_type="int8").transcribe(x16, vad_filter=True)
    r["konusma"] = [f"{b.start:.1f}-{b.end:.1f}: {b.text.strip()}" for b in bolumler
                    if b.no_speech_prob < 0.5 and b.avg_logprob > -0.9]
    if r["konusma"]:
        r["dil"] = bilgi.language
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--cikti", default="cikti/izle")
    p.add_argument("--kare", type=int, default=18, help="tablodaki kare sayısı")
    a = p.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    r = goruntu(a.video, a.cikti, a.kare)
    r["kesmeler_sn"] = kesmeler(a.video)
    r.update(ses(a.video, a.cikti))
    metin = json.dumps(r, ensure_ascii=False, indent=1)
    open(f"{a.cikti}/rapor.json", "w").write(metin)
    print(metin)


if __name__ == "__main__":
    main()
