#!/bin/bash
# "Last Magazine" açılışı: kareler + ses -> yatay film (1920x804, 24 fps)
# Kullanım: bash film/last_magazine_kurgu.sh [kare_klasoru] [ses] [cikti]
# Not: blend RGB (gbrp) kalmalı; YUV'de 'screen' renkleri mora kaydırır.
set -euo pipefail
K=${1:-cikti/lm}; S=${2:-cikti/lm.wav}; C=${3:-videolar/last-magazine-acilis.mp4}
ffmpeg -y -v error -framerate 24 -i "$K/k%04d.png" -i "$S" -filter_complex "
[0:v]format=gbrp,crop=1274:534,scale=1920:804:flags=lanczos,setsar=1,format=gbrp,
curves=all='0/0 0.12/0.17 0.4/0.45 1/1':enable='lt(n,76)',format=gbrp,split[a][b];
[b]curves=all='0/0 0.6/0 1/1',gblur=sigma=22,format=gbrp[g];
[a][g]blend=all_mode=screen:all_opacity=0.35,format=gbrp,
scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,vignette=PI/8,noise=alls=5:allf=t[v]" \
 -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 21 \
 -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
 -c:a aac -b:a 256k -ar 48000 -t 10 -movflags +faststart "$C"
