"""Render cihazı ve argüman yardımcıları (Pixel Drop).

- cihaz(sc): Varsa GPU'yu (önce OptiX, sonra CUDA) açar; yoksa CPU'da kalır.
  PIXELDROP_CPU=1 ortam değişkeni CPU'yu zorlar.
- argv(): `blender --background --python betik.py -- --cikti ...` ile çalışırken
  yalnızca `--` sonrasını döndürür; `python3 betik.py ...` ile çalışırken olduğu gibi.
"""
import os
import sys

import bpy


def argv():
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1:]
    return sys.argv[1:]


def cihaz(sc):
    sc.cycles.device = "CPU"
    if os.environ.get("PIXELDROP_CPU") == "1":
        print("[gpu_ayar] CPU zorlandı")
        return "CPU"
    try:
        tercih = bpy.context.preferences.addons["cycles"].preferences
    except (KeyError, AttributeError):
        print("[gpu_ayar] Cycles tercihleri yok, CPU")
        return "CPU"
    for tur in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            tercih.compute_device_type = tur
            tercih.get_devices()
        except (TypeError, ValueError, RuntimeError):
            continue
        gpular = [d for d in tercih.devices if d.type == tur]
        if not gpular:
            continue
        for d in tercih.devices:
            d.use = d.type == tur
        sc.cycles.device = "GPU"
        if hasattr(sc.cycles, "denoising_use_gpu"):
            sc.cycles.denoising_use_gpu = True
        print(f"[gpu_ayar] GPU: {tur} -> {', '.join(d.name for d in gpular)}")
        return tur
    print("[gpu_ayar] GPU bulunamadı, CPU")
    return "CPU"
