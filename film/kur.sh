#!/usr/bin/env bash
# Film stüdyosu kurulumu (Ubuntu/Debian). Tekrar çalıştırmak güvenlidir.
#   bash film/kur.sh            -> /opt/studyo altına kurar
#   STUDYO=~/studyo bash film/kur.sh
set -euo pipefail
BURASI="$(cd "$(dirname "$0")" && pwd)"
STUDYO="${STUDYO:-/opt/studyo}"
M="$STUDYO/modeller"
mkdir -p "$M/kokoro" "$M/etiket" "$M/hdri"

# 1) Sistem paketleri
if ! command -v ffmpeg >/dev/null || ! command -v fluidsynth >/dev/null || [ ! -e /usr/share/sounds/sf2/FluidR3_GM.sf2 ]; then
  SUDO=""; [ "$(id -u)" = 0 ] || SUDO=sudo
  $SUDO apt-get update -q
  $SUDO apt-get install -y -q ffmpeg fluidsynth fluid-soundfont-gm
fi
command -v uv >/dev/null || { echo "uv gerekli: https://docs.astral.sh/uv/"; exit 1; }

# 2) Python ortamı (torch'un ekran kartsız sürümü, NVIDIA paketleri inmesin diye)
[ -x "$STUDYO/ortam/bin/python" ] || uv venv -q --python 3.13 "$STUDYO/ortam"
PY="$STUDYO/ortam/bin/python"
uv pip install -q --python "$PY" torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -q --python "$PY" -r "$BURASI/gereksinimler.txt"

# 3) Modeller ve ışık haritaları (paralel)
indir() { [ -s "$2" ] || { curl -fsSL --retry 3 -o "$2.yarim" "$1" && mv "$2.yarim" "$2"; }; }
K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
E=https://huggingface.co/k2-fsa/sherpa-onnx-zipformer-small-audio-tagging-2024-04-15/resolve/main
isler=()
indir "$K/kokoro-v1.0.int8.onnx" "$M/kokoro/model.onnx" & isler+=($!)
indir "$K/voices-v1.0.bin" "$M/kokoro/sesler.bin" & isler+=($!)
indir "$E/model.int8.onnx" "$M/etiket/model.onnx" & isler+=($!)
indir "$E/class_labels_indices.csv" "$M/etiket/etiketler.csv" & isler+=($!)
for h in moonless_golf kloppenheim_02 venice_sunset studio_small_09; do
  indir "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/${h}_1k.hdr" "$M/hdri/$h.hdr" & isler+=($!)
done
HF_HUB_DISABLE_PROGRESS_BARS=1 "$PY" -c "
from faster_whisper import download_model; download_model('small')
from ema_lightning import EMA; EMA()" & isler+=($!)
for p in "${isler[@]}"; do wait "$p"; done
echo "Kurulum tamam: $STUDYO"
