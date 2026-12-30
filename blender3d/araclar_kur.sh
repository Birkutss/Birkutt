#!/usr/bin/env bash
# Netflix VMAF (BSD-2-Clause-Patent): goruntu_kontrol.py'deki bantlaşma ölçümü (CAMBI) için. Sabit sürüm; ~1 dk, tekrar çalıştırılabilir.
set -euo pipefail
D="$HOME/.pixeldrop/vmaf"
[ -x "$D/libvmaf/build/tools/vmaf" ] && { echo "zaten kurulu"; exit 0; }
pip install -q meson ninja
mkdir -p "$D"; cd "$D"
[ -d .git ] || git init -q
git fetch -q --depth 1 https://github.com/Netflix/vmaf 159f2da61118d3b9f20f0ae39cf6bfa7a6057a82
git checkout -q FETCH_HEAD
cd libvmaf
[ -d build ] || meson setup build --buildtype release -Denable_tests=false -Denable_docs=false >/dev/null
ninja -C build >/dev/null
echo "kuruldu: $D"
