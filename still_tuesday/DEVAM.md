# Kaldığımız yer (askıda)

Üretim, ekran kartlı ev bilgisayarında devam edecek.

## Durum
- Hikâye: `HIKAYE.md` (Still Tuesday, Sezon 1, 10 bölüm). Bölüm 1'in tam senaryosu hazır.
- Kasaba motoru: `../pebbleton/sahne.py` (tuğla kasaba, karakterler, ışık). Kalite testi: `../videolar/kalite-testi-v2.mp4`.
- Montaj (altyazı + ses + parıltı): `../pebbleton/montaj.py`.

## Üretime başlamadan önce yapılacak düzeltmeler (sohbette anlaşıldı)
1. Her bölüm tek başına da anlaşılır olacak (izleyici rastgele bölümden girer).
2. Ivy hiç görünmeyecek, kamera onun gözü olacak (birinci şahıs: eller, defter, pencere).
3. Bölüm 1 en güçlü cümleyle açılacak: *"I found a note in my own handwriting: this is your 41st Tuesday."* (40–45 sn).
4. Gökyüzü daha doygun ve parlak, sokaklara yürüyen/bisikletli kasabalılar eklenecek; montajdaki vinyet hafifletilecek.

## Bekleyen kararlar
- Anlatıcı sesi: kendi sesin mi, yapay zekâ sesi mi?
- youtube.com/@stilltuesday adı boş mu?
- vidIQ ile niş doğrulaması (kredi harcar) yapılsın mı?

## Ev bilgisayarında kurulum
```bash
git clone <repo> && cd Birkutt && git checkout claude/cool-cerf-8p91yy
pip install bpy numpy          # ya da Blender 5.x kurup scriptleri Blender'ın Python'u ile çalıştır
# ffmpeg kurulu olmalı
```
GPU ile render için `pebbleton/sahne.py` içindeki `render_ayar()` fonksiyonunda
`sc.cycles.device = "CPU"` satırını `"GPU"` yap ve Blender tercihlerinde CUDA/OptiX (NVIDIA) ya da HIP (AMD) / Metal (Mac) seç.
Bu bilgisayarda 8 sn ≈ 2 saat sürüyordu; ekran kartıyla dakikalar sürmeli.

## Yeni üretilecek parçalar (Bölüm 1)
Saat kulesi (13 rakamlı kadran) · numaralı Lark Street evleri (17 numaralı sarı ev) · Ivy'nin odası ve defter yakın planı ·
taşınma kamyoneti · geri sarma efekti (montajda) · Pip'in ayağına "#0" halkası.
