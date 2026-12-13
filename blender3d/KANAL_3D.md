# 3D Shorts kanalı: Blender ile koddan animasyon

## Neden ayrı kanal?

"Cebe Para Kalır" finans kanalı. 3D "satisfying" döngüler bambaşka bir kitle çeker; aynı kanala koyarsak
YouTube kimin için önereceğini şaşırır ve iki kanal da büyümez. **Yeni bir kanal aç** (aynı Google hesabının
altında "Marka hesabı" olarak açılabilir, yeni hesap gerekmez).

## Kanal

**Ad önerisi:** Piksel Dalga (alternatifler: Loop Atölyesi, Kıvrım 3D, Satisfying Lab TR)

**Kullanıcı adı:** `@pikseldalga`

**Açıklama:**

```
Kodla yazılıp Blender'da canlandırılan, sonsuz döngülü 3D animasyonlar. 🌀

Her video tamamen sıfırdan üretilir: sahne Python ile kurulur, Blender Cycles ile render edilir,
ses bile koddan sentezlenir. Hazır şablon, stok video, telifli müzik yok.

Rahatla, izle, döngüye gir. Yeni döngüler her gün.
```

**Neden bu niş tutar:** Yüz ve ses gerekmez, dil bariyeri yok (dünya geneline açılır, Türkçe Shorts'tan
daha yüksek RPM), döngü videoları tekrar izlenme alır (Shorts algoritmasının en sevdiği sinyal).

## Üretim hattı

```bash
pip install bpy                                    # Blender 5.3 Python modülü
python3 blender3d/dalga_topu.py --cikti cikti/x --onizleme --kareler 1,45,95   # hızlı kontrol
python3 blender3d/dalga_topu.py --cikti cikti/x    # 360 kare, 540x960 Cycles (~55 dk, 4 çekirdek)
python3 blender3d/montaj.py cikti/x --video videolar/3d-xx.mp4   # 1080x1920 + ses
```

Kendi bilgisayarında Blender açıp sahneyi görmek için: `--blend cikti/x.blend --render-yok`
ile `.blend` dosyası kaydet, Blender'da aç, düzenle, oradan render al (GPU ile birkaç dakika sürer).

## Video 1: Dalga Topu (`videolar/3d-01-dalga-topu.mp4`)

**Başlık:** Bu döngü hiç bitmiyor 🌀 #satisfying #3d

**Açıklama:**
```
Parlayan top her düştüğünde 646 küp dalgalanıyor. Sonu başına bağlanıyor; kaç tur izledin? 👀

Python ile kodlandı, Blender Cycles ile render edildi. Ses de koddan üretildi.

#satisfying #3danimation #blender #loop #oddlysatisfying #shorts
```

**Etiketler:** satisfying, oddly satisfying, 3d animation, blender, loop, perfect loop, relaxing, cgi

## Seri fikirleri (sıradaki videolar, aynı kodla parametre değiştirerek değil, her biri yeni sahne)

1. Bilyeler spiral merdivenden iner, her basamak nota çalar
2. Yumuşak jöle küpler birbirine çarpıp şekil değiştirir
3. Domino sarmalı, kamera takip eder
4. Kum gibi dökülen parçacıklar bir logoyu oluşturur
5. Dönen halkaların içinden geçen top (zamanlama bulmacası)

**Dikkat (YouTube politikası):** Aynı sahneyi sadece renk değiştirip seri basmak "tekrarlayan içerik"
sayılabilir ve para kazanmayı kapatır. Her video yeni bir fikir/sahne olmalı.
