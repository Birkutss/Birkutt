# Film stüdyosu: kurulu araçlar

Hepsi ücretsiz, ekran kartı gerektirmez ve ürettiği video para kazanan kanalda kullanılabilir.

## Kurulum

```bash
bash film/kur.sh        # /opt/studyo altına kurar (yaklaşık 3,5 GB), tekrar çalıştırmak güvenli
```

Ubuntu/Debian ve [uv](https://docs.astral.sh/uv/) ister.

## Ne ne işe yarıyor?

| İş | Repo | Lisans |
|---|---|---|
| 3D sahne, ışık, kamera, render | [Blender](https://projects.blender.org/blender/blender) (`bpy`) | GPL-3.0 (çıktı serbest) |
| Gerçekçi ortam ışığı | [Poly Haven](https://polyhaven.com) HDRI | CC0 |
| Orkestra müziği | [FluidSynth](https://github.com/FluidSynth/fluidsynth) + FluidR3 | LGPL-2.1 / MIT |
| Nota yazımı | [pretty_midi](https://github.com/craffel/pretty-midi) | MIT |
| Yankı, kompresör | [pedalboard](https://github.com/spotify/pedalboard) | GPL-3.0 (çıktı serbest) |
| Ses yüksekliği | [pyloudnorm](https://github.com/csteinmetz1/pyloudnorm) | MIT |
| İngilizce anlatıcı | [Kokoro](https://github.com/hexgrad/kokoro), [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) | Apache-2.0 / MIT |
| Türkçe anlatıcı | [EMA Lightning](https://github.com/canberk7/ema-lightning) | Apache-2.0 |
| Renk, gren, kurgu, dışa aktarma | [FFmpeg](https://github.com/FFmpeg/FFmpeg) | LGPL/GPL (çıktı serbest) |
| **İzleme:** kare okuma | [OpenCV](https://github.com/opencv/opencv) | Apache-2.0 |
| **İzleme:** kesme bulma | [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) | BSD-3 |
| **Dinleme:** konuşmayı yazıya dökme | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | MIT |
| **Dinleme:** 527 ses türünü tanıma | [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Apache-2.0 |
| **Dinleme:** vuruş, spektrogram | [librosa](https://github.com/librosa/librosa) | ISC |

## Bilerek kurulmayanlar

| Araç | Neden |
|---|---|
| Piper Türkçe sesi (`dfki`) | Verisi CC BY-NC-SA: ticari kullanım yasak |
| AudioCraft / MusicGen | Model ağırlıkları ticari kullanıma kapalı (CC BY-NC) |
| ACE-Step, video üreten yapay zekâ modelleri | Pratik hız için güçlü ekran kartı ister |
| Remotion, HyperFrames, Manim | Yazı/grafik ağırlıklı videolar için; film görünümünü Blender veriyor |
| yt-dlp | Üretimde başkasının videosu kullanılmıyor |

## Kullanım (Kâğıt Tekne örneği)

```bash
P=/opt/studyo/ortam/bin/python
$P film/kagit_tekne.py --cikti cikti/on --kareler 1,68,120          # hızlı kontrol
$P film/kagit_tekne.py --cikti cikti/tekne --ornek 12               # tam render, 4 çekirdekte ~20 dk
$P film/film_montaj.py cikti/tekne --video videolar/film-01-kagit-tekne.mp4 --an 2.58
$P film/izle.py videolar/film-01-kagit-tekne.mp4 --cikti cikti/izle # izle ve dinle
```

Render yarıda kalırsa aynı komut kaldığı kareden devam eder.

## Yayın öncesi kontrol (`izle.py` raporu)

- `lufs` yaklaşık -14, `tepe_dbfs` -1'in altında
- `ilk_1sn_hareket` sıfıra yakın olmasın: ilk saniye durağansa izleyici kaydırır
- `kareler.png`: konu ilk karede net mi, sürpriz okunuyor mu?
