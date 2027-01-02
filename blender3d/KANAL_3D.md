# 3D Shorts kanalı: Blender ile koddan animasyon

## Neden ayrı kanal?

"Cebe Para Kalır" finans kanalı. 3D "satisfying" döngüler bambaşka bir kitle çeker; aynı kanala koyarsak
YouTube kimin için önereceğini şaşırır ve iki kanal da büyümez. **Yeni bir kanal aç** (aynı Google hesabının
altında "Marka hesabı" olarak açılabilir, yeni hesap gerekmez).

## Kanal

**Ad:** Pixel Drop (görseller: `kanal3d/`, kurulum adımları: `kanal3d/KANAL_KURULUM.md`)

**Kullanıcı adı:** `@pixeldrop3d` (alınmışsa `@pixeldrop.3d` veya `@pixeldroploops`)

**Açıklama** (kanal küresel kitleye hitap ediyor, İngilizce):

```
Coded in Python, animated in Blender: endless satisfying 3D loops. 🌀

Every scene is built from scratch. No templates, no stock footage, no copyrighted music; even the sound is generated from code.
```

Türkçe karşılığı:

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

## Pazar verisi (vidIQ, Aralık 2026)

- Bu türde 50–4.000 aboneli yeni kanallar 100 bin ile 1,4 milyon izlenme alıyor (ör. Oddlume, Deep Layer Loops, Ask Tofu).
- Tutan videolar **6–9 sn**, pastel renkli, başlıkta **soru veya gerilim** var: "Wait for the last shape...", "Will the white cube ever reach the middle?".
- Kitle küresel (ABD, Hindistan, Pakistan): başlık ve açıklama **İngilizce**.
- Beğeni oranı düşük (%0,3), yani izlenme kolay, sadık izleyici zor. Her video yeni bir sahne olmalı.

## Video 1 (yayın sırası): Boşluk Topu (`videolar/3d-02-bosluk-topu.mp4`)

8 sn. Top iki kez boşluğun yanına düşüp ıskalar, üçüncüde tam içine girer, sonra fırlatılır ve başa döner.

**Başlık:** Will the ball hit the only gap? 🎯

**Açıklama:**
```
Two near misses... then the perfect drop. 🎯 How many loops did you watch?

Coded in Python, animated and rendered in Blender. Even the sound is generated from code.

#satisfying #oddlysatisfying #3danimation #blender #loop #shorts
```

**Etiketler:** satisfying, oddly satisfying, 3d animation, blender, perfect loop, satisfying 3d, relaxing, cgi

## Video 2: Dalga Topu (`videolar/3d-01-dalga-topu.mp4`)

12 sn, koyu neon. Formül karşılaştırması için ikinci sırada yayınlanır.

**Başlık:** 646 cubes react to one bouncing ball 🌀

**Açıklama:**
```
Every bounce sends a wave through 646 cubes. The end connects to the start; did you spot the loop? 👀

Coded in Python, rendered in Blender Cycles. Sound generated from code.

#satisfying #3danimation #blender #loop #oddlysatisfying #shorts
```

**Etiketler:** satisfying, oddly satisfying, 3d animation, blender, loop, perfect loop, relaxing, cgi

## Video 3: Spiral Merdiven (`videolar/3d-03-spiral-merdiven.mp4`)

8 sn. Bilye sonsuz spiral merdivenden iner, her basamak bir nota: Ode to Joy (Beethoven, kamu malı beste;
ses koddan sentezlendi, kayıt kullanılmadı). Soru başlığı yorum çeker: izleyici şarkının adını yazar.

**Başlık:** Can you name this song? 🎵 #satisfying #shorts

**Açıklama:**
```
Every step plays one note. 🎵 Do you know the song? Answer in the comments 👇

Coded in Python, animated in Blender. The music is generated from code, note by note.

#satisfying #oddlysatisfying #3danimation #blender #loop #music #shorts
```

**Etiketler:** satisfying, oddly satisfying, 3d animation, blender, perfect loop, satisfying music, marble music, relaxing

**Sabitlenecek yorum:** Hint: it's over 200 years old 🎼

## Video 4: Jöle Küpler (`videolar/3d-04-jole-kupler.mp4`)

8 sn. Üç jöle küp tepsiye oturup esner; dördüncüsü gözden açıkça büyük: duvarların üstünde kalır,
yanlardan sıkışıp yukarı uzayarak içeri kayar ve sallanıp oturur. Bant tepsiyi götürür, döngü başa döner.

**Başlık:** Will the big jelly fit? 😳 #satisfying #shorts

**Açıklama:**
```
Three perfect fits... then the big one. 😳 Did you think it would fit?

Coded in Python, animated in Blender. Every squish and sound is generated from code.

#satisfying #oddlysatisfying #3danimation #blender #jelly #asmr #shorts
```

**Etiketler:** satisfying, oddly satisfying, 3d animation, blender, jelly, squishy, perfect fit, asmr, relaxing

**Sabitlenecek yorum:** Be honest: did you think it would fit? 👇

## Video 5: Bilye Yarışı (`videolar/3d-05-bilye-yarisi.mp4`)

Kod: `blender3d/bilye_yarisi.py`. 4 şerit, yokuş aşağı yarış, kamera paketi takip eder, final sonrası
kapıya hızla döner (kesintisiz döngü). Lider değişir: Mavi → Sarı → Mavi → Pembe son anda kılpayı kazanır.
Format: hangisi_kazanir ("Which one wins?" listesi).

**Başlık:** Which marble wins? Pick one before it starts 🏁 #satisfying #shorts
**Kanal yorumu:** Pick your color BEFORE the gate opens 👇 🔵 🩷 💚 💛
(Kazananı ilk 48 saat yorumlarda söyleme.)

## Video 6: Halkalar (`videolar/3d-06-halkalar.mp4`)

Kod: `blender3d/halkalar.py`. 12 iç içe halka, halka i 8 sn'de (6+i) yarım tur atar: 1/4, 1/3, 1/2 anlarında
gruplaşır, döngü başında hepsi hizalanır (merkez küre parlar). Format: hipnotik. Başlangıç 90. kare
(tam hizalanma videonun 5. saniyesinde).

## Video 7: Halka Atma (`videolar/3d-07-halka-atma.mp4`)

Kod: `blender3d/halka_atma.py`. İki halka direğe çarpıp seker, üçüncüsü oturur, direk kaideye gömülüp
boş çıkar. Format: sigacak_mi ("Will it fit? #2").

## Video 8: Domino Melodi (`videolar/3d-08-domino-melodi.mp4`)

Kod: `blender3d/domino_melodi.py`. Halka şeklinde 27 domino; her biri bir nota, düşerken Für Elise
(Beethoven, kamu malı) açılışını çalar. Dominolar arası boşluk nota süresiyle orantılı, devrilen dominolar
arkadan kalkar (kusursuz döngü). Format: sarkiyi_bil (#2). Montaj: `--yazi-y 0.08 --yazi "CAN YOU NAME\nTHIS SONG?"`.
Cevap (Für Elise) yayından sonraki 24 saat yorumlarda söylenmez.

## Video 9: Huni Yarışı (`videolar/3d-09-huni-yarisi.mp4`)

Kod: `blender3d/huni_yarisi.py`. 4 top rampalardan huniye girer, spiral çizerek merkeze iner; ilk düşen
kazanır (Yeşil, Sarı'yı 0,07 sn farkla geçer; önce Kırmızı, sonra Mavi önde). Toplar ortak açısal hızla
90° arayla döner (çakışma yok). Format: hangisi_kazanir (#2). Montaj: `--yazi-y 0.08 --yazi "WHICH COLOR\nFALLS IN FIRST?"`.

## Video 10: Top Piyano (`videolar/3d-10-piyano-toplar.mp4`)

Kod: `blender3d/piyano_toplar.py`. Karlı gecede pembe bir piyano; yukarıdan düşen renkli toplar tuşlara
çarpar, tuş basılır ve kendi renginde parlar, top sekip küçülerek kaybolur. Melodi: Jingle Bells nakaratı
(Pierpont 1857, kamu malı), son nota C-E-G akoru (üç top birden). 7 sn döngü (son akor 6,0 sn'de,
döngünün %86'sı; sonrasında ölü an ≤1 sn), kar taneleri 7 sn'de tam tur düşer, kamera hafif salınır.
Standart v2: 810x1440 + hareket bulanıklığı, -14 LUFS. Format: sarkiyi_bil (#3). Montaj: `--yazi-y 0.08 --yazi "CAN YOU NAME\nTHIS SONG?"`.
Cevap kuyruk kaydının `cevap` alanında; yayından sonraki 24 saat yorumlarda söylenmez.

## Video 11: Zig-Zag Kule Yarışı (`videolar/3d-11-zigzag-yaris.mp4`)

Kod: `blender3d/zigzag_yaris.py`. 4 kule, 4/8/5/6 zig-zag rampa. Fizik: rampada a = 5/7·g·sinθ, her dönüşte
hız r katsayısıyla düşer (az rampa = dik ama dönüş kaybı büyük). Kırmızı (4) önde başlar, Mavi (5) ortada
öne geçer, Sarı (8) sondan gelip kazanır: g=1,6 (yavaş, gerilimli yarış): Sarı 6,40 sn,
Mavi 6,56, Yeşil 6,64, Kırmızı 6,69 (8 sn döngünün %80–84'ü; final ≤1 sn). Kazananın
kovası parlar; toplar kovada küçülüp kaybolur, yenileri tepede belirir. Format: hangisi_kazanir (#3). Standart v2: 810x1440 + hareket bulanıklığı, -14 LUFS.
Montaj: `--yazi-y 0.06 --yazi "WHICH TOWER\nWINS?"`.

## Video 12: Müzik Kutusu (`videolar/3d-12-muzik-kutusu.mp4`)

Kod: `blender3d/muzik_kutusu.py`. Pirinç silindir 7,5 sn'de tam tur döner, altın pimler 15 dişli çelik
tarağı (C5–C7) çeker; dişler eğilip parlar, notadan kıvılcım yükselir. Melodi: Brahms Ninnisi (kamu malı,
orijinal tempo), son nota G5-B5-D6 akoru (6,61 sn, döngünün %88'i). Sıfırlama görünmez: silindir
durmadan döner (D5 deneyi). Ses: `montaj.py` "kutu" tınısı. Format: sarkiyi_bil (#4).
Montaj: `--yazi-y 0.06 --yazi "CAN YOU NAME\nTHIS SONG?"`. Cevap 24 saat sonra: Brahms' Lullaby (1868).

## Video 13: Eğri Rampa Yarışı (`videolar/3d-13-egri-yaris.mp4`)

Kod: `blender3d/egri_yaris.py`. Brakistokron: aynı başlangıç/bitiş, 4 eğri (derin çukur, düz,
sikloid, sığ yay). Yuvarlanan küre v = √(10/7·g·düşüş). Kırmızı (derin) ilk %38 önde, Mavi (sikloid)
6,50 sn'de kazanır; Kırmızı 6,73, Yeşil 7,17; Sarı (düz, "en kısa yol") bitiremeden solar (kanca).
Sıfırlama: kaybolup belirme (D5 karşılaştırması). Format: hangisi_kazanir (#4).
Montaj: `--yazi-y 0.06 --yazi "WHICH RAMP\nWINS?"`.

## Video 14: Bardak Merdiveni (`videolar/3d-14-bardak-melodi.mp4`)

Kod: `blender3d/bardak_melodi.py`. Basamaklı sütunlarda 6 su bardağı (C D E F G A), parlayan top
parabolik sekmelerle bardaktan bardağa zıplar, her vuruşta su parlar ve halka dalga yayılır.
Melodi: Twinkle Twinkle (VURUŞ 0,5 sn), son nota 7,15 sn (%89). Sıfırlama görünmez: melodi C
bardağında bitip C bardağında başlar. Ses: `montaj.py` "cam" tınısı. Format: sarkiyi_bil (#5).
Montaj: `--yazi-y 0.06 --yazi "CAN YOU NAME\nTHIS SONG?"`. Cevap 24 saat sonra: Twinkle Twinkle
Little Star ("Ah! vous dirai-je, maman", 1761).

## Video 15: Yıldız Delik (`videolar/3d-15-yildiz-delik.mp4`)

Kod: `blender3d/yildiz_delik.py`. Yıldız delikli plaka, altında parlak kenarlı kase. Kırmızı küp
(1,20 sn) ve mavi silindir (3,52 sn) "bonk" ile sekip düşer; altın yıldız yavaşlayarak dönüp tam
hizalanır, 6,85 sn'de (%86) geçer, kıvılcım patlar, 7,32 sn'de kaseye düşer. Ses: bonk, bonk,
fırlat, zip, final. Format: sigacak_mi (#3). Montaj: `--yazi-y 0.06 --yazi "WILL ANY OF\nTHEM FIT?"`.

## Video 16: Plinko Yarışı (`videolar/3d-16-plinko-yaris.mp4`)

Kod: `blender3d/plinko_sim.py` (deterministik 2B çivi simülasyonu) + `blender3d/plinko_yaris.py`.
Dört renkli top, dört şerit, 10 sıra çivi. Kapılar 0,35 sn'de tahtaya geri çekilir; çiviler topun
renginde parlar ve her vuruş pentatonik "tik" çalar. Liderlik Mavi → Yeşil → Sarı → Mavi değişir;
Mavi 6,45 sn'de (%81) kazanır, sıralama rakamları şeritlerin tepesinde belirir. Format: hangisi_kazanir #5.
Ses tepesi ilk montajda -0,1 dBFS çıktı, alimiter ile -1,3 dBFS'e çekildi (-14,4 LUFS).

## Video 17: Halka Ksilofon (`videolar/3d-17-halka-ksilofon.mp4`)

Kod: `blender3d/halka_ksilofon.py`. 26 çubuklu halka ksilofon; top 8 sn'de tam bir tur atıp
"In the Hall of the Mountain King" (Grieg, 1875) temasını çalar. Çubuklar vuruşta eğilip parlar,
merkez küre notanın renginde nabız atar. Son nota 6,68 sn (%84). Format: sarkiyi_bil #6.

## Video 18: Halka Geçiş (`videolar/3d-18-halka-gecis.mp4`)

Kod: `blender3d/halka_gecis.py`. Ortak mil üzerinde beş renkli disk, farklı hız ve yönde döner (8 sn'de
2, 3, 2, 2, 1 tur); her birinde tek bir yay biçimli yarık. Top diske çarpıp seker, yarık altına gelince
iner; ikinci disk tam zamanında hizalanır, top durmadan geçer. Altta kepenk cırcır sesiyle adım adım
kapanır; son disk çok yavaş döner, top 6,35 sn'de düşer, kepenkten 0,40 açıklıkla geçer (top çapı 0,30),
kepenk 7,00 sn'de (%88) arkasından çarparak kapanır, top 7,10 sn'de (%89) kaba düşer. Sıfırlama:
kepenk geri açılır, top kapta küçülür, yenisi tepede belirip düşer. Ses: disk başına pentatonik nota,
cırcır tıkları, çarpma (bonk), final. Format: sigacak_mi #4. İlk GPU renderı (v3 profili, OptiX,
GTX 1660 Super): `--carpan 1.0 --ornek 96` (128 örnekte kare ~27 sn sürdü, kural gereği 96).
Montaj: `--yazi-y 0.06 --yazi "WILL IT MAKE IT?"` (tek satır: iki satırda yeni top yazının altında kalıyordu).

## Video 19: Hiç Dolmayan Delik (`videolar/3d-19-delik-dolmaz.mp4`)

Kod: `blender3d/delik_dolmaz.py`. Fikir 17, KALITE v4 bölüm 10'un ilk sorusuz yoğun sonsuz döngüsü (D9).
Elips biçimli petek tahta: merkeze elips uzaklığa göre en yakın 201 altıgen hücre (5,9 x 10,2 birim,
dikey kadrajı doldurur), 200 bilye + ortada tabandan geçen delik. Bilyeler dıştan içe 7 halka halinde,
her halkada tepeden başlayan spiral süpürmeyle 0,04 sn arayla yağar (-0,6..7,4 sn); her halka başka renk
(kırmızı, turuncu, sarı, yeşil, mavi), tahta gökkuşağı elipslerle dolar. Oturan bilye kısa bir an parlar,
her oturuş halkaya göre yükselen pentatonik bir cam tıkı (`montaj.py` yeni ses türü `cam_tik`). Delik
çerçevesi tahta doldukça parlar. Son (beyaz) bilye 8,17 sn'de merkezin üstünde belirir, 8,73 sn'de (%87)
deliğe düşer ve kaybolur; kamera 8,2 sn'de dik bakışa döner, deliğin içinden dalar (9,54 sn) ve 16 birim
aşağıdaki aynı tahtaya iner: orada ilk bilyeler yağmaya yeni başlamıştır, önceki son bilye de deliğe girmek üzeredir.

Döngü kurgusu: tahtalar üst üste (k = -1, 0, 1, 2); tahta k'nın zamanı τ = t - k·10 sn, böylece
t = 10'da tahta 1 = t = 0'da tahta 0 ve kamera tam bir kat aşağıda (betikte assert; önizlemede kare 301
ile kare 1 PSNR 37,5 dB, fark yalnız örnek gürültüsü). Her tahtanın kendi ışık takımı bir üstteki tahtanın
altında. Alttaki tahta, kadrajın 4 köşesi üstteki tahtaya çarptığı andan (9,02 sn) sonra kameraya açılır:
böylece bekleme sırasında tahta kenarının ötesinde görünmez.

Render: 128 örnekte 200 gerçek geçirgen cam bilye kare başı ~4 dk sürdü; bilyeler kaplamalı parlak
malzeme + bakan yüzde içten ışıkla cam görünümüne çevrildi, ışık sekmeleri 4'e indi, bilye ışığı ışık
ağacından çıkarıldı (`emission_sampling = NONE`). GPU boşken 128 örnek ~16 sn/kare; render sırasında
bilgisayarda başka bir program GPU'yu ve 13 GB RAM'i kullandığı için kare ~60 sn sürdü, kural gereği
`--carpan 1.0 --ornek 96`. Süre 10 sn (300 kare). Format: hipnotik, yazısız (yalnız imza).
Ses: her oturuşta `cam_tik` (montaj.py'ye eklendi); halka içe ilerledikçe perde yükselir. Montaj sonrası
true peak +0,3 dBFS çıktı, `alimiter=limit=0.8` ile -14,2 LUFS / -1,9 dBFS.

## Video 20: Domino Sarmalı (`videolar/3d-20-domino-sarmal.mp4`)

Kod: `blender3d/domino_sarmal.py`. Logaritmik sarmal üzerinde 60 domino/tur, renkli ahşap dominolar içe doğru
devrilir. Kamera sabit; dünya kökü her karede ölçeklenip döner (tur başına 0,72 ölçek), böylece sarmal kendine
benzer ve 12 sn'de (360 kare) dikişsiz döner (dikiş farkı normal kare adımıyla aynı). DOF devrilme cephesine
odaklı, merkezdeki moiré bulanık. Ses: her devrilmede pentatonik ahşap tıkı (`montaj.py` `ahsap` olayı).
Render: CPU, `--carpan 0.75 --ornek 20`, 3 × 120 kare (~4 saat). Ses: alimiter + 2 dB ile -14,2 LUFS,
tepe -2,4 dBFS. Format: hipnotik (sorusuz, imzalı). Fikir 20.

## Rapor: 20 Ara 2026 (kanal gidişatı)

Kanal: 136.121 toplam izlenme, 35 abone, 13 Short + 1 uzun video. Kaynak: YouTube Data API (anlık) +
Analytics API (13–20 Ara; 18 Ara sonrası videolar henüz Analytics'e düşmedi).

| Video (yayın) | İzlenme | Engaged % | Ort. izlenme % | Beğeni | Abone |
|---|---|---|---|---|---|
| Boşluk (13 Ara) | 40.784 | 37,7 | 185 | 141 | 15 |
| Şarkı (14 Ara) | 34.092 | 32,8 | 195 | 124 | 7 |
| Bilye (15 Ara) | 26.784 | 36,4 | 179 | 122 | 2 |
| Domino (16 Ara) | 11.669 | 36,0 | 159 | 38 | 2 |
| Halka atma (16 Ara) | 6.919 | 37,5 | 198 | 24 | 5 |
| Jöle (15 Ara) | 5.892 | 30,8 | 209 | 18 | 0 |
| Huni (17 Ara) | 3.969 | 34,7 | 156 | 14 | 3 |
| Zig-Zag (18 Ara) | 1.668 | – | – | 2 | – |
| Dalga (14 Ara) | 1.403 | 26,9 | 88 | 5 | 1 |
| Müzik kutusu (18 Ara) | 1.404 | – | – | 8 | – |
| Yıldız (20 Ara, +15 sa) | 1.159 | – | – | 4 | – |
| Piyano (17 Ara) | 1.051 | 31,5 | 127 | 9 | 0 |
| Eğri (19 Ara, +21 sa) | 899 | – | – | 0 | – |

**Bulgular**
1. İlk 4 günün videoları 6–41 bin alırken 17 Ara'dan beri 7 videonun hepsi 0,9–4 bin bandında. Düşüş
   saat diliminden bağımsız (02:47 ve 20:47 slotlarının ikisinde de var), dolayısıyla slot değil paketleme/içerik.
2. Üç hit de **kısa, seri numarasız tek soru** başlığı taşıyordu ("Will the ball hit the only gap?",
   "Can you name this song?", "Which marble wins?"). 16 Ara'dan sonra başlıklar uzadı ve "#2/#3/#4" eklendi.
   Seri numarası yeni izleyiciye "önceki bölümleri bilmiyorsun" sinyali verebilir → D8 deneyi.
3. Engaged oranı videolar arasında benzer (%31–38): ilk saniye sorunu yok. Fark **ortalama izlenme
   yüzdesinde**: hitler %179–195, zayıflar %88–159. Tekrar izleme (döngü merakı) dağıtımı belirliyor.
4. Kavram olarak en güçlüler: "tek boşluğa isabet" (Boşluk) ve şarkı tahmini (Şarkı, Domino).
   Eğri Rampa (fizik bilgisi isteyen yarış) 0 beğeni: soyut kavram akışta tutmuyor.

**Alınan aksiyonlar**
- Bekleyen 3 videonun başlığı hit kalıbına çekildi (kısa soru, seri no yok): D8.
- GPU kalite profili v3 (1080x1920 yerel, 128 örnek), bilgisayardaki oturum üretiyor.
- Video 18 (halka geçiş) Boşluk'un devamı gibi paketlenecek: "tek boşluk/isabet" kavramı.
- Sonraki sahne önceliği: Boşluk ve Şarkı kavramlarının yeni sahneli devamları; soyut fizik yarışları ertelendi.

## Rapor: 21 Ara 2026 (izlenmeler ~1 bin bandında: niş kıyaslaması ve plan)

**Durum.** Toplam 137.710 izlenme, 35 abone. Günlük izlenme 13–17 Ara 24–40 bin iken 18 Ara'dan beri ~2–3 bin.
17 Ara sonrası her video 0,9–1,7 bin; trafik %96 Shorts akışı (arama %2). Yani akış videoları ilk test grubundan
sonra büyütmüyor.

**Kendi verimiz (10–21 Ara, Analytics).**

| Video | İzlenme | Ort. izlenme % | Engaged % | Abone |
|---|---|---|---|---|
| Boşluk Topu (sorusuz döngü) | 40.774 | 185 | 37,7 | 15 |
| Spiral Merdiven (şarkı) | 34.055 | 194 | 32,7 | 7 |
| Bilye Yarışı | 26.804 | 178 | 36,4 | 2 |
| Domino Melodi | 11.553 | 159 | 35,9 | 2 |
| Zig-Zag Yarışı | 1.157 | 147 | 35,0 | 0 |
| Müzik Kutusu (şarkı) | 1.092 | 150 | 35,6 | 0 |
| Top Piyano (şarkı) | 1.037 | 130 | 31,4 | 0 |

- Engaged oranı hitlerde ve düşüklerde aynı (%31–38): sorun ilk saniye değil.
- Fark tekrar izlemede: hitlerin ort. izlenme yüzdesi %178–194, düşüklerin %130–150.
- Sebep sonuç anı: döngünün %87–90'ında izlenme oranı Boşluk'ta 1,72→1,22 (−%29), Zig-Zag yarışında 1,31→0,67 (−%49).
  Soru çözülünce izleyici kaydırıyor ve tekrar izlemiyor; akış da tekrar izlemeyi ödüllendiriyor.

**Niş kıyaslaması (son 30 gün, 48 Short, YouTube arama + istatistik).**

| Tür | Örnek | İzlenme |
|---|---|---|
| Sorusuz yoğun döngü, "son boşluk kapanmıyor" | Oddlume: 80 tuğla / 120 tuğla / 81 nokta / "Smaller or Deeper?" | 1,9 M / 5,2 M / 2,2 M / 40,8 M |
| Sonsuz domino/top döngüsü | Mango Lab, super boo studio, Loop Cab, Xreder | 0,7–4,1 M |
| Parçalan-birleş toplar | Bounce Theory, Grid Loops, Marble3d | 0,25–1,7 M |
| Renk seçmeli bilye yarışı | MarbleGoRound, Theo Arc, MotionLab | 5–54 bin |
| Şarkı + yarış (bize en yakın) | Marble Race Tunes | 11–17 bin |
| Ülke/marka rakipliği yarışı | Game room, Sim League, Orbit Arena | 9 bin – 0,5 M |

Sonuç: soru/yarış formatının tavanı on binler, sorusuz yoğun sonsuz döngünün tavanı milyonlar. Bizim en büyük hitimiz de
(Boşluk) bu türdendi. Kazananların ortak özellikleri: çok sayıda parça (80–432), parlak/cam/şeker malzeme, doygun renk,
9–18 sn, görüntüyü anlatan + paradoks içeren başlık, hit fikrin varyant serisi.

**Aksiyonlar (uygulandı).**
1. KALITE_STANDARDI v4: bölüm 1'e üç bulgu, bölüm 7 başlık kuralı, bölüm 10 (format ağırlığı, sonsuz döngü, yoğunluk, malzeme, süre, ses, varyant serisi), D9–D10 deneyleri.
2. Kuyruk yeniden sıralandı: Halka Geçiş (boşluk türü) 21 Ara 20:47, Halkalar (hipnotik) 22 Ara 02:47, Ksilofon (şarkı) 22 Ara 20:47. Halka Geçiş başlığı v4 kuralına göre güncellendi.
3. Yeni fikirler 17–21 eklendi (Seri fikirleri).
4. Format önceliği notu aşağıda (üretim görevi okur).

**Format önceliği (21 Ara, üretim görevi bunu uygular):** 1) sorusuz yoğun sonsuz döngü (fikir 17–20, KALITE bölüm 10),
2) sığacak mı / boşluk, 3) bayrak yarışı (D10, bir kez), 4) şarkı ve renk yarışı (haftada en fazla 2). GPU'lu PC oturumu
açıkken yoğun sahneler orada render edilir (bulutta CPU ile yoğunluk düşük tutulur).

**Ölçüm.** D9 ve D10 haftalık raporda: yayından 24 sa sonraki izlenme, ort. izlenme yüzdesi, abone/1.000 izlenme.

## Rapor: 21 Ara 2026 (haftalık analiz)

**Kaynak.** Data API (21 Ara 08:30 UTC, anlık) + Analytics API. Analytics günlük verisi 18 Ara'da bitiyor
(2–3 gün gecikme); 19–21 Ara izlenmesi toplamdan çıkarıldı.

| Gösterge | Değer |
|---|---|
| Toplam izlenme / abone | 137.710 / 35 (15 Short + 1 uzun) |
| 15–21 Ara izlenme | ~93,5 bin (13–14 Ara: 44,2 bin; kanal 13 Ara'da başladığı için yüzde değişim yanıltıcı) |
| Günlük gidiş | 15–17 Ara 24–32 bin/gün → 18 Ara 2,7 bin → 19–21 Ara ort. ~1,3 bin/gün |
| Engaged oranı (Short'lar) | %35,4 (47.690 / 134.620) |
| Abone / 1.000 izlenme | 0,25 (net abone 33: +39 / −6) |
| Trafik | Shorts akışı %97,3, arama %1,8, kanal sayfası %0,5 |

**Format bazında (Data API izlenme; ort. izlenme % Analytics, 18 Ara'ya kadar yayınlananlar).**

| Format | Video | Medyan izlenme | Son 3 video | Ort. izlenme % |
|---|---|---|---|---|
| Sığacak mı / boşluk | 4 | 6.411 | 5.897 · 6.925 · 1.185 | 197 |
| Hangisi kazanır | 5 | 1.681 | 1.681 · 1.009 · 1.154 | 160 |
| Şarkıyı bil | 5 | 1.411 | 1.068 · 1.411 · 1.347 | 158 |
| Hipnotik | 1 | 1.407 | 1.407 | 89 |
| **Kanal (15 Short)** | | **1.681** | | |

**Bulgular**
1. 18 Ara'dan beri yayınlanan 7 videonun hepsi 1,0–1,7 bin bandında; format ve slot fark etmiyor. Ölçülen her şey 21 Ara
   niş raporundaki teşhisle uyumlu (soru çözülünce kaydırma, tekrar izleme düşük).
2. Şarkıyı bil, son 3 videosunun üçünde de kanal medyanının (1.681) altında → format önceliği notu güncellendi (aşağıda).
   Sığacak mı en yüksek medyan ve izlenme yüzdesine sahip; yerini koruyor.
3. Abone dönüşümü 0,25/1.000: GELIR_PLANI'ndaki %0,1 hedefinin (1/1.000) dörtte biri. Abone kazanımı 18 Ara'dan beri ~0.

**Deneyler (KALITE bölüm 9)**
- **D8 kısa başlık:** 20 Ara sonrası 2 video (Bardak 1.347, Plinko 1.154; ~1,5 gün yaşında) medyan 1,25 bin; seri numaralı
  önceki 6 videonun medyanı ~1,2 bin. **Ret (etki yok)**; n=2, ancak fark sıfıra yakın. Kısa başlık zararsız, kural kalır.
- **D1 ölü süre ≤1 sn:** Müzik Kutusu %85–100 aralığında düşüş 1,24→1,16 (0,08; eski ~0,3), ort. izlenme %150 ≥ %150. **Kabul.**
- **D5 görünmez sıfırlama:** Müzik Kutusu %88–92 tek karelik düşüş yok (1,229→1,219). **Kabul.**
- **D4 20:47 slotu:** 18 Ara sonrası 20:47 (1.681 · 1.009) ve 02:47 (1.411 · 1.185) aynı bantta. **Ret (fark yok)**; slot kalır.
- D2, D3, D6, D7: ayrıştırılamadı (çöküş tüm videoları eşit etkiliyor). D9, D10: henüz video yok.
- **>0,15 ani düşüş:** Müzik Kutusu eğrisinde yok (düşüş %55–75 arasında yayılı, melodi ilerledikçe). Zig-Zag'da (21 Ara niş
  raporu) %87–90'da 1,31→0,67: sonuç anı; soru çözülünce kaydırma.

**Hedefe mesafe (GELIR_PLANI, 31 Ara 2026):** 15/30 Short, 1/2 uzun video, 35/150 abone (%23), 137,7/500 bin izlenme (%28).
Mevcut hızla (~1,3 bin/gün, ~0 abone/gün) 31 Ara hedefleri tutmaz; D9 (sorusuz yoğun döngü) tek büyük kaldıraç.

**Format önceliği (21 Ara haftalık rapor; önceki notun yerine geçer, üretim görevi bunu uygular):** 1) sorusuz yoğun sonsuz
döngü (fikir 17–20, KALITE bölüm 10), 2) sığacak mı / boşluk, 3) bayrak yarışı (D10, bir kez), 4) renk yarışı (haftada en
fazla 1), 5) şarkıyı bil (son 3 videosu kanal medyanının altında: **haftada en fazla 1**, kuyruktaki şarkı videoları arasında
en az 3 gün; yeni şarkı sahnesi D9 sonucu gelene kadar üretilmez). GPU'lu PC oturumu açıkken yoğun sahneler orada render edilir.

## Seri fikirleri (sıradaki videolar, aynı kodla parametre değiştirerek değil, her biri yeni sahne)

1. ~~Bilyeler spiral merdivenden iner, her basamak nota çalar~~ (Video 3)
2. ~~Yumuşak jöle küpler birbirine çarpıp şekil değiştirir~~ (Video 4)
3. ~~Domino sarmalı, kamera takip eder~~ (Video 8, melodili halka)
8. ~~Huni yarışı~~ (Video 9)
9. ~~Toplar piyano tuşlarına düşüp melodi çalar~~ (Video 10)
10. ~~Zig-zag kule yarışı~~ (Video 11)
11. ~~Müzik kutusu~~ (Video 12)
12. ~~Brakistokron eğri rampa yarışı~~ (Video 13)
13. ~~Su bardağı merdiveni melodisi~~ (Video 14)
14. ~~Yıldız delik: üç şekil, bir geçiş~~ (Video 15)
15. ~~Plinko çivi tahtası yarışı~~ (Video 16)
16. ~~Halka ksilofon melodisi~~ (Video 17)
6. ~~İç içe dönen halkalar, sarkaç dalgası~~ (Video 6)
7. ~~Halka atma: iki ıska, bir isabet~~ (Video 7)
4. Kum gibi dökülen parçacıklar bir logoyu oluşturur
5. ~~Dönen halkaların içinden geçen top (zamanlama bulmacası)~~ (Video 18)

**Dikkat (YouTube politikası):** Aynı renderı veya yalnızca rengi değişmiş kopyayı yüklemek "tekrarlayan içerik"
sayılır. Hit olan bir fikrin anlamlı varyantı (sayı, malzeme, geometri, kamera, ses değişir) serbesttir (KALITE_STANDARDI bölüm 10).

### Yeni fikirler (21 Ara niş kıyaslaması, öncelik sırasıyla)

17. ~~**Hiç dolmayan delik (Boşluk serisi #2):** 200 renkli cam bilye bir petek tahtasına yağar, her bilye bir hücreye oturur; merkezdeki son hücre hep boş kalır, kamera o boşluktan aşağı düşer ve döngü yeniden başlar. Başlık: "200 Marbles, One Hole That Never Fills 🕳️".~~ (Video 19)
18. **Bir kat eksik kule:** şeker renkli küpler spiral çizerek kule örer, tepe tamamlanacakken kule tabandan sonsuz yukarı kayar; kule hiç bitmez. Başlık: "This Tower Is Always One Block Short 🧱".
19. **Parçalan-birleş cam küreler (ASMR):** cam küreler petek zemine düşüp üçgen parçalara ayrılır, parçalar ters akışla geri birleşip yeniden yükselir; her çarpma tek cam tıkı. Başlık: "Glass Spheres Shatter, Then Rebuild Themselves 💎".
20. ~~**Sonsuz domino sarmalı (ahşap tıkı):** cilalı ahşap dominolar içe doğru sarmal devrilir, merkezde kamera içeri dalar, yeni sarmal dışarıdan başlar. Başlık: "The Domino Spiral That Never Ends 🌀".~~ (Video 20, 21 Ara)
21. **Bayrak bilye yarışı (D10):** ID, US, IN, PH, BR bayraklı 5 bilye, Plinko+rampa pisti; kazanan çizgiyi geçtiği karede yeni yarış başlar. Başlık: "5 Countries, 1 Marble Race 🏁 Which Flag Wins?".

## Paylaşım saati

**18 Ara'dan itibaren her gün 02:47 ve 20:47 TSİ** (önce 02:47 + 16:47; 16:47 slotu medyanda ~4 kat az izlendi, D4 deneyi). İlk plan: **16:45 TSİ (13:45 UTC).** Kanal verisi oluşana kadar kitle dağılımına göre seçildi:

| Bölge (aramaların payı) | Yerel saat | Not |
|---|---|---|
| Hindistan (%11) | 19:15 | Akşam yoğunluğu başlıyor |
| Pakistan (%9) | 18:45 | Akşam yoğunluğu başlıyor |
| ABD Doğu (%18) | 08:45 | Shorts 24–48 saat dağıtılır; ABD akşamına (02:00–05:00 TSİ) aynı dalgada ulaşır |

İlk tepki Güney Asya'nın akşamından gelir, video gün içinde ABD'ye yayılır. Kanal birkaç bin izlenmeye
ulaşınca YouTube Studio > Analiz > Kitle > "İzleyicilerinizin YouTube'da olduğu zamanlar" grafiğine göre
güncellenecek: en koyu sütundan 1–2 saat önce yükle.

## Yorum yönetimi

Her gün **11:37 ve 22:37 TSİ** otomatik yorum turu (Claude zamanlanmış görevi): tüm videolarda kanalın cevap
vermediği yorumlar bulunur ve Pixel Drop hesabından cevaplanır.

- Yorumun dilinde, 1–2 kısa cümle, yoruma özgü (şablon tekrarı yok), soru sorarak sohbeti sürdürür veya sıradaki videoya merak uyandırır.
- Link, söz, kişisel bilgi yok. Spam, promosyon, hakaret ve cinsel içerik atlanır.
- Şarkı videosunda doğru tahmin tebrik edilir, cevap ilk 48 saat söylenmez.
- Her turdan sonra rapor: cevaplananlar, atlananlar, dikkat gerektirenler.

### Kanal yorumları (sabitlenecek)

Her yüklemeden hemen sonra kanal kendi yorumunu yazar (otomatik). **Sabitleme API'de yok:** YouTube
uygulaması > video > yorumlar > kanal yorumunun ⋮ menüsü > **Sabitle**.

| Video | Kanal yorumu |
|---|---|
| Will the ball hit the only gap? 🎯 | How many loops did you watch? |
| 646 cubes react to one bouncing ball 🌀 | Did you spot where the loop starts? 👀 Tell me the second ⏱️ |
| Can you name this song? 🎵 | Hint: it's over 200 years old 🎼 Name the song 👇 |
| Will the big jelly fit? 😳 | Be honest: did you think it would fit? 👇 Yes or No |

**Durum (18 Ara):** Top Piyano dahil o ana kadarki tüm kanal yorumları kullanıcı tarafından sabitlendi. Sonraki videolarda yükleme raporu hatırlatır.

## Yayın günlüğü

| Tarih | Video | Link | Durum |
|---|---|---|---|
| 2026-12-13 | Will the ball hit the only gap? 🎯 | https://www.youtube.com/shorts/lyolUHxaI78 | Herkese açık |
| 2026-12-14 | 646 cubes react to one bouncing ball 🌀 | https://www.youtube.com/shorts/8k0h_EPCcUc | Herkese açık |
| 2026-12-15 02:48 TSİ | Can you name this song? 🎵 | https://www.youtube.com/shorts/co_s7MfHgMY | Herkese açık |
| 2026-12-15 16:48 TSİ | Will the big jelly fit? 😳 | https://www.youtube.com/shorts/t04kyuPX7s4 | Herkese açık |
| 2026-12-16 02:48 TSİ | Which marble wins? 🏁 | https://www.youtube.com/shorts/gPkh2qyTyBU | Herkese açık |
| 2026-12-16 15:30 TSİ | Oddly Satisfying 3D Loops to Relax 🌀 (uzun video, 10 dk) | https://www.youtube.com/watch?v=BTO54Z93OH8 | Herkese açık |
| 2026-12-16 16:48 TSİ | Will the ring land on the peg? 🎯 Will it fit? #2 | https://www.youtube.com/shorts/4WTX8CAGUq8 | Herkese açık |
| 2026-12-17 02:48 TSİ | Can you name the song these dominoes play? 🎵 | https://www.youtube.com/shorts/YhAQOP3mE4o | Herkese açık |
| 2026-12-17 16:48 TSİ | Which color falls in first? Pick one before it starts 🏁 | https://www.youtube.com/shorts/jhYB3MuAICI | Herkese açık |
| 2026-12-18 02:48 TSİ | Can you name the song these balls play? 🎵 Name the song #3 | https://www.youtube.com/shorts/yQn7Y4vJ3Sg | Herkese açık |
| 2026-12-18 20:48 TSİ | 4 towers, 4 zig-zags: which ball wins? Pick before it starts 🏁 | https://www.youtube.com/shorts/urq8uvzyzDM | Herkese açık |
| 2026-12-19 02:48 TSİ | Can you name the song this music box plays? 🎵 Name the song #4 | https://www.youtube.com/shorts/YuHM1hxSHKU | Herkese açık |
| 2026-12-19 20:49 TSİ | Straight, curved or deep: which ramp wins? Pick before it starts 🏁 | https://www.youtube.com/shorts/nFIElFabAdc | Herkese açık |
| 2026-12-20 02:48 TSİ | Will any of them fit through the star hole? ⭐ Will it fit? #3 | https://www.youtube.com/shorts/UpR8TSz6I0c | Herkese açık |
| 2026-12-20 22:33 TSİ | Can you name the song these glasses play? 🎵 | https://www.youtube.com/shorts/EE3DoJNFCr8 | Herkese açık |
| 2026-12-20 23:39 TSİ | Which color wins? Pick one before it starts 🏁 | https://www.youtube.com/shorts/k3uk30HWQjM | Herkese açık |
| 2026-12-21 20:49 TSİ | The ball never stops, but can it pass every gap? 🎯 | https://www.youtube.com/shorts/Kw4ctQpScx8 | Herkese açık |
| 2026-12-22 02:49 TSİ | 200 Marbles, One Hole That Never Fills 🕳️ | https://www.youtube.com/shorts/bzgfa3MtsZM | Herkese açık |
| 2026-12-23 18:00 TSİ | Wait for all 12 rings to line up 🌀 · Satisfying 3D Loop | https://www.youtube.com/shorts/B3bw5QMGFtk | Herkese açık |
| 2026-12-24 20:47 TSİ | The Domino Spiral That Never Ends 🌀 · Satisfying 3D Loop | https://www.youtube.com/shorts/Cma4QW8hs2g | Herkese açık |
| 2026-12-25 02:47 TSİ | Can you name the song this ring plays? 🎵 | https://www.youtube.com/shorts/0iKqpkksGaw | Herkese açık |
| 2026-12-25 16:47 TSİ | Can 320 candy balls snap into one perfect sphere? 🌈 | https://www.youtube.com/shorts/KYqAgclIJ3U | Herkese açık |
| 2026-12-26 02:47 TSİ | 0% to 100% Bouncy: Which Ball Lands in the Cup? 🏀 | https://www.youtube.com/shorts/TqrwhZtIfak | Herkese açık |
| 2026-12-26 20:47 TSİ | Will the last cube fit? 🧊 | https://www.youtube.com/shorts/mZSY_4wEne4 | Herkese açık (E1 20:47) |
| 2026-12-27 02:47 TSİ | How many corners until it rolls? 🔺⚫ | https://www.youtube.com/shorts/HwX7IzaN7EQ | Herkese açık (zamanlama) |
| 2026-12-27 16:47 TSİ | Which color fills its tube first? 🔴🟢🔵🟡 | https://www.youtube.com/shorts/EIaGC-bA4_0 | Herkese açık (zamanlama, E1 16:47) |
| 2026-12-28 02:47 TSİ | How many marbles until the bridge breaks? 🌉 | https://www.youtube.com/shorts/hgPwrCgYCII | Herkese açık (zamanlama) |
| 2026-12-28 20:47 TSİ | 0% to 100% soft: which jelly fits all 3 donuts? 🍩 | https://www.youtube.com/shorts/-Rw4ntnrwF4 | Herkese açık (zamanlama, akşam 20:47, F2) |
| 2026-12-29 02:47 TSİ | Can a 5 mm domino take down a giant? 💥 | https://www.youtube.com/shorts/eM7cTQM7fnM | Herkese açık (zamanlama, F5) |
| 2026-12-29 16:47 TSİ | How many corners until the chick stays on? 🐥 | https://www.youtube.com/shorts/imUWxZpEQSI | Herkese açık (zamanlama, E1 16:47, F1) |
| 2026-12-30 02:47 TSİ | How many legs to climb the cheese? 🐛🧀 | https://www.youtube.com/shorts/xZIo8fAhz94 | Herkese açık (zamanlama, F1) |
| 2026-12-30 20:47 TSİ | 80 tiny keys, one last CLICK ⌨️🔊 | https://www.youtube.com/shorts/W9hM28HZgtY | Herkese açık (zamanlama, E1 20:47, F8) |
| 2026-12-31 02:47 TSİ | This book spiral never stops falling 📚🌀 | https://www.youtube.com/shorts/x3H_f9PBE3Q | Herkese açık (zamanlama, F10) |
| 2026-12-31 20:47 TSİ | Infinite pink, white & gold flower layers 🌸♾️ | https://www.youtube.com/shorts/ZekBQwd9gT0 | Herkese açık (zamanlama, F9, başlıkta hashtag var) |
| 2027-01-01 02:47 TSİ | 48 tiny eggs bounce into place, one spot stays empty 🥚🔊 | https://www.youtube.com/shorts/1lqFSq-UqYY | Herkese açık (zamanlama, F8, başlıkta hashtag var) |
| 2027-01-01 20:47 TSİ | This toast spiral never runs out of jam 🍞🌀 | https://www.youtube.com/shorts/7XzxfaF2I8U | Herkese açık (zamanlama, F10, başlıkta hashtag var) |
| 2027-01-02 02:47 TSİ | Every mushroom grows another mushroom 🍄♾️ | https://www.youtube.com/shorts/m8YXOBz_H-8 | Herkese açık (zamanlama, F9, başlıkta hashtag var) |

### Ölçümler

| Video | Ölçüm anı | İzlenme | Beğeni | Yorum | Beğeni oranı |
|---|---|---|---|---|---|
| Will the ball hit the only gap? 🎯 | +5,5 saat (13 Ara 19:20 TSİ) | 2.513 | 12 | 1 | %0,48 (niş ort. ~%0,3) |
| Will the ball hit the only gap? 🎯 | +26,5 saat (14 Ara 16:25 TSİ) | 40.709 | 140 | 4 | %0,34 |
| Will the ball hit the only gap? 🎯 | +35 saat (15 Ara 02:48 TSİ) | 40.552 | 141 | 4 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +11 saat (15 Ara 02:48 TSİ) | 1.087 | 4 | 3 | %0,37 |
| Will the ball hit the only gap? 🎯 | +50 saat (15 Ara 16:48 TSİ) | 40.591 | 142 | 4 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +26 saat (15 Ara 16:48 TSİ) | 1.112 | 4 | 3 | %0,36 |
| Can you name this song? 🎵 | +14 saat (15 Ara 16:48 TSİ) | 4.411 | 30 | 2 | %0,68 |
| Will the ball hit the only gap? 🎯 | +60 saat (16 Ara 02:48 TSİ) | 40.632 | 141 | 4 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +36 saat (16 Ara 02:48 TSİ) | 1.124 | 4 | 3 | %0,36 |
| Can you name this song? 🎵 | +24 saat (16 Ara 02:48 TSİ) | 19.723 | 71 | 2 | %0,36 |
| Will the big jelly fit? 😳 | +10 saat (16 Ara 02:48 TSİ) | 1.303 | 2 | 2 | %0,15 |
| Will the ball hit the only gap? 🎯 | +69 saat (16 Ara 12:02 TSİ) | 40.649 | 141 | 4 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +45 saat (16 Ara 12:02 TSİ) | 1.135 | 5 | 3 | %0,44 |
| Can you name this song? 🎵 | +33 saat (16 Ara 12:02 TSİ) | 28.470 | 116 | 2 | %0,41 |
| Will the big jelly fit? 😳 | +19 saat (16 Ara 12:02 TSİ) | 1.561 | 3 | 2 | %0,19 |
| Will the ball hit the only gap? 🎯 | +97 saat (17 Ara 16:48 TSİ) | 40.756 | 141 | 6 | %0,35 |
| Can you name this song? 🎵 | +62 saat (17 Ara 16:48 TSİ) | 33.786 | 124 | 3 | %0,37 |
| Will the big jelly fit? 😳 | +48 saat (17 Ara 16:48 TSİ) | 5.563 | 18 | 2 | %0,32 |
| Which marble wins? 🏁 | +38 saat (17 Ara 16:48 TSİ) | 22.140 | 122 | 2 | %0,55 |
| Will the ring land on the peg? 🎯 | +24 saat (17 Ara 16:48 TSİ) | 4.666 | 21 | 2 | %0,45 |
| Can you name the song these dominoes play? 🎵 | +14 saat (17 Ara 16:48 TSİ) | 7.772 | 29 | 4 | %0,37 |
| Will the ball hit the only gap? 🎯 | +107 saat (18 Ara 02:49 TSİ) | 40.766 | 141 | 6 | %0,35 |
| Can you name this song? 🎵 | +72 saat (18 Ara 02:49 TSİ) | 33.957 | 124 | 3 | %0,37 |
| Will the big jelly fit? 😳 | +58 saat (18 Ara 02:49 TSİ) | 5.873 | 18 | 2 | %0,31 |
| Which marble wins? 🏁 | +48 saat (18 Ara 02:49 TSİ) | 26.711 | 122 | 2 | %0,46 |
| Will the ring land on the peg? 🎯 | +34 saat (18 Ara 02:49 TSİ) | 6.823 | 23 | 2 | %0,34 |
| Can you name the song these dominoes play? 🎵 | +24 saat (18 Ara 02:49 TSİ) | 11.479 | 38 | 5 | %0,33 |
| Which color falls in first? 🏁 | +10 saat (18 Ara 02:49 TSİ) | 3.593 | 13 | 2 | %0,36 |
| Will the ball hit the only gap? 🎯 | +125 saat (18 Ara 20:49 TSİ) | 40.772 | 141 | 6 | %0,35 |
| Can you name this song? 🎵 | +90 saat (18 Ara 20:49 TSİ) | 33.974 | 124 | 3 | %0,36 |
| Will the big jelly fit? 😳 | +76 saat (18 Ara 20:49 TSİ) | 5.872 | 18 | 2 | %0,31 |
| Which marble wins? 🏁 | +66 saat (18 Ara 20:49 TSİ) | 26.795 | 122 | 2 | %0,46 |
| Will the ring land on the peg? 🎯 | +52 saat (18 Ara 20:49 TSİ) | 6.917 | 24 | 2 | %0,35 |
| Can you name the song these dominoes play? 🎵 | +42 saat (18 Ara 20:49 TSİ) | 11.539 | 38 | 6 | %0,33 |
| Which color falls in first? 🏁 | +28 saat (18 Ara 20:49 TSİ) | 3.818 | 13 | 2 | %0,34 |
| Can you name the song these balls play? 🎵 | +18 saat (18 Ara 20:49 TSİ) | 941 | 7 | 8 | %0,74 |
| UZUN #1 Relax 10 dk | +53 saat (18 Ara 20:49 TSİ) | 6 | 0 | 2 | — |
| Will the ball hit the only gap? 🎯 | +131 saat (19 Ara 02:49 TSİ) | 40.774 | 141 | 6 | %0,35 |
| Can you name this song? 🎵 | +96 saat (19 Ara 02:49 TSİ) | 33.991 | 124 | 3 | %0,36 |
| Will the big jelly fit? 😳 | +82 saat (19 Ara 02:49 TSİ) | 5.875 | 18 | 2 | %0,31 |
| Which marble wins? 🏁 | +72 saat (19 Ara 02:49 TSİ) | 26.758 | 122 | 2 | %0,46 |
| Will the ring land on the peg? 🎯 | +58 saat (19 Ara 02:49 TSİ) | 6.915 | 24 | 2 | %0,35 |
| Can you name the song these dominoes play? 🎵 | +48 saat (19 Ara 02:49 TSİ) | 11.532 | 38 | 6 | %0,33 |
| Which color falls in first? 🏁 | +34 saat (19 Ara 02:49 TSİ) | 3.848 | 14 | 2 | %0,36 |
| Can you name the song these balls play? 🎵 | +24 saat (19 Ara 02:49 TSİ) | 946 | 7 | 8 | %0,74 |
| 4 towers, 4 zig-zags 🏁 | +6 saat (19 Ara 02:49 TSİ) | 1.124 | 1 | 1 | %0,09 |
| Will the ball hit the only gap? 🎯 | +149 saat (19 Ara 20:50 TSİ) | 40.780 | 141 | 6 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +125 saat (19 Ara 20:50 TSİ) | 1.403 | 5 | 3 | %0,36 |
| Can you name this song? 🎵 | +114 saat (19 Ara 20:50 TSİ) | 34.066 | 124 | 3 | %0,36 |
| Will the big jelly fit? 😳 | +100 saat (19 Ara 20:50 TSİ) | 5.891 | 18 | 2 | %0,31 |
| Which marble wins? 🏁 | +90 saat (19 Ara 20:50 TSİ) | 26.768 | 122 | 2 | %0,46 |
| Will the ring land on the peg? 🎯 | +76 saat (19 Ara 20:50 TSİ) | 6.919 | 24 | 2 | %0,35 |
| Can you name the song these dominoes play? 🎵 | +66 saat (19 Ara 20:50 TSİ) | 11.560 | 38 | 6 | %0,33 |
| Which color falls in first? 🏁 | +52 saat (19 Ara 20:50 TSİ) | 3.926 | 14 | 2 | %0,36 |
| Can you name the song these balls play? 🎵 | +42 saat (19 Ara 20:50 TSİ) | 1.040 | 9 | 9 | %0,87 |
| 4 towers, 4 zig-zags 🏁 | +24 saat (19 Ara 20:50 TSİ) | 1.308 | 2 | 1 | %0,15 |
| Can you name the song this music box plays? 🎵 | +18 saat (19 Ara 20:50 TSİ) | 1.109 | 7 | 1 | %0,63 |
| Will the ball hit the only gap? 🎯 | +155 saat (20 Ara 02:50 TSİ) | 40.781 | 141 | 6 | %0,35 |
| Can you name this song? 🎵 | +120 saat (20 Ara 02:50 TSİ) | 34.085 | 124 | 3 | %0,36 |
| Which marble wins? 🏁 | +96 saat (20 Ara 02:50 TSİ) | 26.775 | 122 | 2 | %0,46 |
| Can you name the song these dominoes play? 🎵 | +72 saat (20 Ara 02:50 TSİ) | 11.608 | 38 | 6 | %0,33 |
| Will the ring land on the peg? 🎯 | +82 saat (20 Ara 02:50 TSİ) | 6.919 | 24 | 2 | %0,35 |
| Will the big jelly fit? 😳 | +106 saat (20 Ara 02:50 TSİ) | 5.891 | 18 | 2 | %0,31 |
| Which color falls in first? 🏁 | +58 saat (20 Ara 02:50 TSİ) | 3.961 | 14 | 2 | %0,35 |
| 4 towers, 4 zig-zags 🏁 | +30 saat (20 Ara 02:50 TSİ) | 1.588 | 2 | 1 | %0,13 |
| Can you name the song this music box plays? 🎵 | +24 saat (20 Ara 02:50 TSİ) | 1.125 | 7 | 1 | %0,62 |
| Can you name the song these balls play? 🎵 | +48 saat (20 Ara 02:50 TSİ) | 1.039 | 9 | 9 | %0,87 |
| Straight, curved or deep: which ramp wins? 🏁 | +6 saat (20 Ara 02:50 TSİ) | 884 | 0 | 1 | %0,0 |
| Which marble wins? 🏁 | +9 saat (16 Ara 12:02 TSİ) | 2.335 | 16 | 2 | %0,69 |
| Will the ball hit the only gap? 🎯 | +72 saat (16 Ara 16:49 TSİ) | 40.673 | 141 | 4 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +48 saat (16 Ara 16:49 TSİ) | 1.360 | 5 | 3 | %0,37 |
| Can you name this song? 🎵 | +38 saat (16 Ara 16:49 TSİ) | 32.832 | 122 | 2 | %0,37 |
| Will the big jelly fit? 😳 | +24 saat (16 Ara 16:49 TSİ) | 2.184 | 6 | 2 | %0,27 |
| Which marble wins? 🏁 | +14 saat (16 Ara 16:49 TSİ) | 4.424 | 25 | 2 | %0,57 |
| Will the ball hit the only gap? 🎯 | +82 saat (17 Ara 02:49 TSİ) | 40.733 | 141 | 6 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +58 saat (17 Ara 02:49 TSİ) | 1.374 | 4 | 3 | %0,29 |
| Can you name this song? 🎵 | +48 saat (17 Ara 02:49 TSİ) | 33.705 | 123 | 2 | %0,36 |
| Will the big jelly fit? 😳 | +34 saat (17 Ara 02:49 TSİ) | 4.776 | 16 | 2 | %0,34 |
| Which marble wins? 🏁 | +24 saat (17 Ara 02:49 TSİ) | 11.660 | 68 | 2 | %0,58 |
| Will the ring land on the peg? 🎯 | +10 saat (17 Ara 02:49 TSİ) | 1.739 | 13 | 2 | %0,75 |
| UZUN #1 Relax 10 dk | +14 saat (17 Ara 02:49 TSİ) | 2 | 0 | 2 | — |
| Will the ball hit the only gap? 🎯 | +196 saat (21 Ara 20:51 TSİ) | 40.799 | 141 | 6 | %0,35 |
| 646 cubes react to one bouncing ball 🌀 | +172 saat (21 Ara 20:51 TSİ) | 1.407 | 5 | 3 | %0,36 |
| Can you name this song? 🎵 | +162 saat (21 Ara 20:51 TSİ) | 34.103 | 124 | 3 | %0,36 |
| Will the big jelly fit? 😳 | +148 saat (21 Ara 20:51 TSİ) | 5.897 | 18 | 2 | %0,31 |
| Which marble wins? Pick one before it starts 🏁 | +138 saat (21 Ara 20:51 TSİ) | 26.795 | 122 | 2 | %0,46 |
| Will the ring land on the peg? 🎯 Will it fit? #2 | +124 saat (21 Ara 20:51 TSİ) | 6.925 | 24 | 2 | %0,35 |
| Can you name the song these dominoes play? 🎵 | +114 saat (21 Ara 20:51 TSİ) | 11.713 | 38 | 6 | %0,32 |
| Which color falls in first? Pick one before it starts 🏁 | +100 saat (21 Ara 20:51 TSİ) | 3.992 | 14 | 2 | %0,35 |
| Can you name the song these balls play? 🎵 Name the song #3 | +90 saat (21 Ara 20:51 TSİ) | 1.068 | 9 | 9 | %0,84 |
| 4 towers, 4 zig-zags: which ball wins? Pick before it starts 🏁 | +72 saat (21 Ara 20:51 TSİ) | 1.681 | 2 | 1 | %0,12 |
| Can you name the song this music box plays? 🎵 Name the song #4 | +66 saat (21 Ara 20:51 TSİ) | 1.413 | 8 | 2 | %0,57 |
| Straight, curved or deep: which ramp wins? Pick before it starts 🏁 | +48 saat (21 Ara 20:51 TSİ) | 1.012 | 0 | 1 | %0,00 |
| Will any of them fit through the star hole? ⭐ Will it fit? #3 | +42 saat (21 Ara 20:51 TSİ) | 1.189 | 4 | 1 | %0,34 |
| Can you name the song these glasses play? 🎵 | +22 saat (21 Ara 20:51 TSİ) | 1.371 | 8 | 3 | %0,58 |
| Which color wins? Pick one before it starts 🏁 | +21 saat (21 Ara 20:51 TSİ) | 1.199 | 2 | 3 | %0,17 |
| UZUN #1 Relax 10 dk | +122 saat (21 Ara 20:51 TSİ) | 28 | 0 | 2 | — |
| The ball never stops, but can it pass every gap? 🎯 | +6 saat (22 Ara 02:50 TSİ) | 1.067 | 5 | 1 | %0,47 |
| Can you name the song these glasses play? 🎵 | +28 saat (22 Ara 02:50 TSİ) | 1.384 | 8 | 4 | %0,58 |
| Which color wins? Pick one before it starts 🏁 | +27 saat (22 Ara 02:50 TSİ) | 1.226 | 2 | 3 | %0,16 |

**İzlemeye devam / kaydırıp geçti (Studio):** Will the ball hit the only gap? 🎯 → %64,2 / %35,8 (ilk ~12 saat).
Yorum: Shorts ortalaması %60–70, çok tutanlar %75–85. İlk karede top yoktu (top 0,2 sn'de giriyor): kaydırma kararı ilk yarım saniyede.

**Kanal geneli (son 28 gün, 16 Ara):** izlemeye devam %60,2 / kaydırıp geçti %39,8. Hedef ≥ %70.

**Kural 2 (16 Ara'dan itibaren): Ekranda soru yazısı.** Her videoya `montaj.py --yazi "SORU" --yazi-y ORAN`
ile kalın, büyük harfli, 2 satırlık bir soru yazılır. Yazı baştan sona sabit durur, döngü kesintisiz kalır.
Konum: hareketi kapatmayan boş alan, %10 ile %75 arası (alt %20'de YouTube başlık şeridi var).
Halkalar ve Halka Atma bu kuralla yeniden montajlandı.

**Kural:** İlk karede hareket ve açık bir "ne olacak?" sorusu olmalı. Döngü kesintisiz olduğu için başlangıç
`montaj.py --baslangic N` ile istenen kareye kaydırılabilir. Jöle Küpler 100. kareden başlatıldı
(üç küp yerinde, bir göz boş; büyük küp 1,4 sn'de düşer).

- **16 Ara 2026 16:48 TSİ** Video 7 "Will the ring land on the peg? 🎯 Will it fit? #2": https://www.youtube.com/watch?v=4WTX8CAGUq8 (Will it fit? + Endless loops listeleri, kanal yorumu yazıldı)
- **17 Ara 2026 02:48 TSİ** Video 8 "Can you name the song these dominoes play? 🎵": https://www.youtube.com/watch?v=YhAQOP3mE4o (Name the song + Endless loops, kanal yorumu yazıldı; cevap 17 Ara 23:48 UTC'den önce verilmez)
- **17 Ara 2026 16:48 TSİ** Video 9 "Which color falls in first? Pick one before it starts 🏁": https://www.youtube.com/watch?v=jhYB3MuAICI (Which one wins? + Endless loops, id/pt/es/vi başlıklar, kanal yorumu yazıldı)
- **18 Ara 2026 02:48 TSİ** Video 10 "Can you name the song these balls play? 🎵": https://www.youtube.com/watch?v=yQn7Y4vJ3Sg (Name the song + Endless loops, id/pt/es/vi başlıklar, kanal yorumu yazıldı)
- **18 Ara 2026 20:48 TSİ** Video 11 "4 towers, 4 zig-zags: which ball wins? 🏁": https://www.youtube.com/watch?v=urq8uvzyzDM (Which one wins? + Endless loops, id/pt/es/vi başlıklar, kanal yorumu yazıldı; yeni 20:47 slotunun ilk videosu, D4)
- **19 Ara 2026 02:48 TSİ** Video 12 "Can you name the song this music box plays? 🎵": https://www.youtube.com/watch?v=YuHM1hxSHKU (Name the song + Endless loops, id/pt/es/vi başlıklar, kanal yorumu yazıldı; cevap 19 Ara 23:48 UTC'den önce verilmez)
- **19 Ara 2026 20:49 TSİ** Video 13 "Straight, curved or deep: which ramp wins? 🏁": https://www.youtube.com/watch?v=nFIElFabAdc (Which one wins? + Endless loops, id/pt/es/vi başlıklar, kanal yorumu yazıldı; D6 ilk hareket ≤0,3 sn ilk test)
- **20 Ara 2026 02:49 TSİ** Video 15 "Will any of them fit through the star hole? ⭐ Will it fit? #3": https://www.youtube.com/watch?v=UpR8TSz6I0c (Will it fit? + Endless loops, id/pt/es/vi başlıklar, kanal yorumu yazıldı; D7 format rotasyonu)
- **20 Ara 2026 22:33 TSİ** Video 14 "Can you name the song these glasses play? 🎵" (D8 kısa başlık): https://www.youtube.com/watch?v=EE3DoJNFCr8 (Name the song + Endless loops, id/pt/es/vi, kanal yorumu). 20:47 zamanlanmış yükleme ACCESS_DENIED ile çalışmadı, elle yüklendi.
- **20 Ara 2026 23:39 TSİ** Video 16 "Which color wins? Pick one before it starts 🏁" (D8 kısa başlık): https://www.youtube.com/watch?v=k3uk30HWQjM (Which one wins + Endless loops, id/pt/es/vi, kanal yorumu). Yeni oturum açan yükleme görevinin test çalıştırmasıyla yüklendi, kuyruğa işlenmemişti; Bardak'tan yalnızca 1 saat sonra çıktı. Düzeltme: 21 Ara 02:47 slotu atlanır, yükleme görevine "son yüklemeden 6 saat geçmeden ve başlık kanalda varken yükleme yapma" koruması eklendi.
- **21 Ara 2026 20:49 TSİ** Video 18 "The ball never stops, but can it pass every gap? 🎯": https://www.youtube.com/watch?v=Kw4ctQpScx8 (Will it fit? + Endless loops, id/pt/es/vi, kanal yorumu; çift yükleme koruması geçti, son video 21 saat önce)
- **22 Ara 2026 02:50 TSİ** Video 19 "200 Marbles, One Hole That Never Fills 🕳️": https://www.youtube.com/watch?v=bzgfa3MtsZM (Endless loops, id/pt/es/vi, kanal yorumu; D9 ilk sorusuz yoğun döngü; koruma geçti, son video 6 saat önce)
- **23 Ara 2026 18:00 TSİ** Video 6 v2 "Wait for all 12 rings to line up 🌀 | Satisfying 3D Loop": https://www.youtube.com/watch?v=B3bw5QMGFtk (Endless loops, id/pt/es/vi, kanal yorumu; T2 + tekrar izletme v2. 22 Ara 20:47 ve 23 Ara 02:47 slotları kaçtı: otomasyon oturumu silindi, görevler kapandı; 23 Ara 05:43–05:50 UTC yüklemeler Zapier 429/throttled. Yeni görev trig_01GpWsyw81ep5duxUexJBHDu, her çalışmada yeni oturum)
- **16 Ara 2026 15:29 TSİ: UZUN VİDEO #1** "Oddly Satisfying 3D Loops to Relax 🌀 10 Minutes of Calm (No Talking)":
  https://www.youtube.com/watch?v=BTO54Z93OH8 (1920x1080, 10:01, 9 döngü × 8 tur, bölümlü açıklama). "Endless loops"
  listesine eklendi, kanal yorumu yazıldı. Kapak: `kapaklar/uzun-01-kapak.jpg` (17 Ara vidIQ ile yüklendi).

## Otomasyon (14 Ara 2026'dan itibaren)

- **Yayın kuyruğu:** `blender3d/kuyruk.json`. Görev "Pixel Drop: kuyruktan yükle" her gün 16:47 ve 02:47 TSİ'de
  ilk `bekliyor` kaydını yükler, kanal yorumunu yazar, oynatma listesine ekler, günlüğü günceller.
- **Oynatma listeleri:** Will it fit? 🎯 (PLM8ekR8PVlI0), Name the song 🎵 (PLeGMi6tflt-w),
  Which one wins? 🏁 (PLW1syWCI7XXA), Endless loops 🌀 (PLTqwfbEhckPQ).
- **Yorum cevapları:** her gün 11:37 ve 22:37 TSİ.
- **Üretim turu:** her gün; stok 4'ün altındaysa yeni sahne yazılır, render edilir, kuyruğa eklenir.
- API ile yapılamayanlar (elle): yorum sabitleme, Shorts "İlgili video" alanı.
- **20 Ara 2026:** Ana oturum güvenilir cihazlara sınırlandığı için bu oturuma bağlı görevler ACCESS_DENIED aldı. Görevler her çalışmada yeni oturum açan sürümlerle değiştirildi: yükleme trig_0181mYrEtkWicDY2NFYHxcHE, yorum trig_01RqwqDAXivgMTmDUDYQJiGa, üretim trig_017Avr1di2w9dKFW3xfb4vyT, haftalık rapor trig_0194RsfAXn2qyWHtkcNahMaq (eskiler devre dışı). Bu görevlere Zapier bağlayıcısı claude.ai/code/routines sayfasından eklenmeli.

Zapier bağlantısı (16 Ara 2026 yeniden bağlandı): YouTube connection_id 02ce1665-1ad4-812b-8ef4-338d5ecd8f10 = Pixel Drop. Bu Zapier hesabında başka kanal bağlı değil.
- **20 Ara 2026 (2):** Yeni oturum açan görevlere Zapier aktarılamadı (routine oturumlarında bağlayıcı yüklenmiyor). Bu sürümler devre dışı bırakıldı. Yerine kalıcı **"Pixel Drop otomasyon oturumu"** (session_016oQn2YdNxscuPdGc99Lp22, Zapier çalışıyor, Pixel Drop doğrulandı) kuruldu ve görevler oraya bağlandı: yorum trig_01P4jZE7rbgiGXQXU2bLmFko (11:37, 22:37), yükleme trig_01RgPB8MR9hwUCC7bnD4SszA (02:47, 20:47), üretim trig_01Vbt5UNQZgBBQMkJF2GRzUx (12:07), haftalık rapor trig_015fDdXrmh6ZMMxJ4pWhGaMT (Pzt 11:23). Bu oturum YouTube'a yazmadan önce kullanıcının oturum içinde verdiği kalıcı yetkiyi bekler.
- **21 Ara 2026 (otomasyon oturumu, kullanıcı onayıyla):**
  - Yorum görevi trig_01P4jZE7rbgiGXQXU2bLmFko: kullanıcı kalıcı yetki verdi, cevaplar onay beklemeden gönderiliyor. Kanalın kendi ipucu/soru yorumlarının altına gelen izleyici yanıtları da cevaplanıyor (o yanıttan sonra kanal cevabı yoksa).
  - Yükleme görevi trig_01RgPB8MR9hwUCC7bnD4SszA: çift yükleme koruması eklendi ve görev yeniden açıldı. Aynı başlık kanalda varsa yükleme yok, kayıt `yayinda` yapılır; son video 5 saatten yeniyse slot atlanır (6 değil: 20:47→02:47 tam 6 saat, 6 saat kuralı her gece 02:47'yi atlatırdı). Kuyruk kaydı yüklemeden hemen sonra push edilir. 21 Ara 02:47 slotu görev kapalıyken geçti.
  - Üretim görevi trig_01Vbt5UNQZgBBQMkJF2GRzUx: format önceliği, kuyruk sırası ve sahne kuralları artık bu dosyadaki EN SON "Format önceliği" notundan ve KALITE_STANDARDI.md bölüm 10'dan okunuyor; eski sabit öncelik ve "parametre değiştirip tekrar etme" yasağı kaldırıldı. Soru yazısı ve ipucu yorumu yalnızca soru formatlarında.

## Trafik kaynağı analizi: 22 Ara 2026

Kaynak: YouTube Analytics API (insightTrafficSourceType). Günlük veri 19 Ara'da bitiyor (2–3 gün gecikme); B dönemi yalnız 18–19 Ara.

| Kaynak | A: 13–17 Ara (gün başı izlenme) | B: 18–19 Ara (gün başı) | Değişim | İzlenme süresi dk/gün A → B | Ort. izlenme % A → B |
|---|---|---|---|---|---|
| Shorts akışı | 25.654 | 2.839 | −%89 | 2.726 → 238 (−%91) | 181 → 137 |
| YouTube arama | 521 | 61 | −%88 | 55 → 5 | 160 → 117 |
| Kanal sayfası | 108 | 33 | −%70 | 36 → 5 | |
| Diğer (oynatma listesi, abone, bildirim, ses sayfası, ilgili video) | 63 | 24 | | | |

- Düşüşün tamamı Shorts akışı hacminde; kaynak karışımı değişmedi (akış payı %97,0 → %95,5).
- İzleyici başına tekrar izleme de düştü (ort. izlenme %181 → %137): akış daha az gösteriyor, gösterdiğinde daha az tekrar izleniyor.
- Arama terimleri nişle ilgisiz ve seyrek (her biri ≤14 izlenme: "bhoot", "hantu", "бабайка", "police car for kids"...); arama kanalı bir büyüme kaynağı değil, sonuç çıkarılmadı.

**Dağıtım testleri**
- **T1 (= D9):** Sorusuz yoğun döngü (Hiç dolmayan delik 22 Ara 02:47, Domino sarmalı 23 Ara 02:47). Birincil: ilk 48 sa Shorts akışı izlenmesi, karşılaştırma 18–20 Ara videoları (1,0–1,7 bin). Koruma: ort. izlenme ≥ %160.
- **T2 (arama/keşif kelimeleri):** Kazanan rakiplerin ortak ifadesi "Satisfying 3D Loop" + #oddlysatisfying. Sorusuz döngülerin başlık sonuna "| Satisfying 3D Loop", açıklamaya "oddly satisfying 3D loop" eklenir. Birincil: video başına 7 günlük YT_SEARCH izlenmesi (şu an ~8/video). Koruma: Shorts akışı izlenmesi düşmemeli. **Uygulandı (22 Ara, kullanıcı onayı):** Halkalar ve Domino sarmalı kayıtlarında başlık + id/pt/es/vi başlıkları + açıklama (kayıtta `deney: T2`). Not: T2 videoları T1 ile çakışıyor; Hiç dolmayan delik (bzgfa3MtsZM) T2'siz kontrol olarak kalır.

## Rapor: 22 Ara 2026 (sabah, video kohortu)

Kaynak: Data API anlık sayaçlar (22 Ara ~07 UTC) + Analytics (13–19 Ara verisi, gecikmeli).

| Video | Yayın | İzlenme (anlık) | Kalıp izleme % (engaged/views) | Ort. izlenme % |
|---|---|---|---|---|
| Sonsuz döngü (lyol) | 13 Ara | 40.8k | %37,7 | 185 |
| Ode to Joy merdiven | 14 Ara | 34.1k | %32,7 | 194 |
| Huni yarışı | 15 Ara | 26.8k | %36,5 | 178 |
| Sığacak mı #1 | 15 Ara | 5.9k | %30,8 | 209 |
| Fırlatma | 16 Ara | 6.9k | %37,5 | 198 |
| Renk yarışı | 17 Ara | 4.0k | %35,1 | 154 |
| 18–21 Ara 8 video | | 1,0–1,7k | %31–39 | 122–165 |
| Hiç dolmayan delik (T1) | 22 Ara 02:50 | 1.258 (~7 sa) | veri yok | veri yok |

- Kalma oranı (ilk saniyelerde kaydırmayan) hit'lerde ve son videolarda aynı (~%35). Fark tekrar izlemede: hit'ler 178–209, son videolar 122–165.
- Ancak 198–209 alan iki video da 6–7k'da kaldı: tekrar izleme tek başına yetmiyor; ilk üç video yeni kanal testi + yoğun döngü avantajı aldı.
- Son 8 videonun hepsi ilk gün ~1k'ya gelip duruyor: akış ilk test kümesinden sonra genişletmiyor.
- Yorumlar: 25 başlık kontrol edildi, cevapsız izleyici yorumu yok.

## Aksiyon: tekrar izletme (22 Ara)

- Halkalar (bugün 20:47) yeniden kesildi: hizalanma 5,0 sn'deydi, ardından 3 sn dağılma vardı; şimdi son 0,5 sn'de, döngü hareketle başa bağlanıyor. Ses -16,6 → -14,0 LUFS, tepe -1,4 dBFS. Kanal yorumu: "They line up for less than half a second 👀 Did you catch it on the first watch?"
- KALITE §11 (tekrar izletme kuralları) ve `blender3d/dongu_kontrol.py` eklendi; üretim görevi KALITE'yi okuduğu için sonraki videolara otomatik uygulanır.
- Domino sarmalı ve Ksilofon kontrolden geçti (dikiş ve son hareket OK); değişiklik gerekmedi.
- Ölçüm: Halkalar v2'nin ort. izlenme %'si (hedef ≥170) 24–25 Ara'da Analytics'te.

## Video 21: Şeker Küre (22 Ara, yoğun sahne)

- Amaç: görüntü yoğunluğu testi (KALITE §10 + §11). 320 parlak şeker bilye (8 renk), kum saati girdabında farklı hızlarda döner; alttan üste "tık tık" oturup gökkuşağı küreye dönüşür. Küre 7,65 sn'de tamamlanır (doruk son 0,35 sn), döngü başında patlar.
- Betik: `blender3d/seker_kure.py` (denetimler: döngü kare-kare eşit, doruk son 0,3-0,6 sn, kürede bilye çakışması yok, en uzun sessizlik 22 kare).
- Render: bulut CPU, `--carpan 0.75 --ornek 20`, ~24 sn/kare.

- Render tamamlandı (22 Ara): 240 kare, CPU ~78 dk. Montaj sonrası tepe -0,7 dBFS → limiter (0.80) ile -14,2 LUFS / -1,9 dBFS. dongu_kontrol: dikiş 0.869 ≥ ardışık min 0.656, son 1 sn hareketi OK. Kuyruğa eklendi (hipnotik, 4. sırada).

## Yükleme otomasyonu v3 (24 Ara)
- Sorun: Zapier upload_video, TSİ ~02:00–09:00 arası 429/throttled (23 Ara 03:15, 08:43, 24 Ara 02:48 TSİ başarısız; 20:49, 22:33, 23:39, 18:00 TSİ başarılı). Paylaşılan kota ABD günü sonunda tükeniyor, 11:00 TSİ'de sıfırlanıyor. Okuma/küçük yazmalar gece de çalışıyor.
- Çözüm: tek görev (trig_01GpWsyw81ep5duxUexJBHDu, her çalışmada yeni oturum, Zapier ekli), saate göre rol:
  - 13:47 / 15:47 / 17:47 HAZIRLIK: bugünkü 20:47 ve yarınki 02:47 slotları için private + publish_at ile yükle, lokalizasyon ekle, kuyrukta durum "zamanlandi".
  - 20:47 / 21:47 ve 02:47 / 03:47 YAYIN: video hâlâ private ise status=public yap (zamanlama desteklenmezse yedek), yoksa doğrudan yüklemeyi dene; kanal yorumu + oynatma listesi.
  - Durum her çalışmada kanaldan (uploads listesi UU-lkG_GdAat1o-_ZIFX3loA) okunur; push başarısız olsa bile çift yükleme olmaz.
- Bildirim yalnızca yükleme/yayın olduğunda veya son yedek de başarısızsa.

## Shorts performans kohortu (24 Ara, youtube-shorts-performance)
Kaynak: YouTube Analytics API (dimensions=video, 1–24 Ara; veri ~21 Ara'ya kadar dolu) + Data API anlık izlenme. Videolar 1–2. günde doyuyor, bu yüzden ömür boyu izlenme ≥2 gün yaşındaki videolar için eşit-yaş vekili. "Stayed to watch" API'de yok; engagedViews/views oranı vekil. 2025'ten beri views her başlatma/tekrarı sayar.

| Kohort | n | Medyan izlenme | Medyan engaged/views | Medyan ort. izlenme % | Abone/1k |
|---|---|---|---|---|---|
| A 13–16 Ara | 6 | 16.869 | %34,6 | 189,7 | 0,25 |
| B 17 Ara | 2 | 7.855 | %35,4 | 156,2 | 0,32 |
| C 18–22 Ara | 9 | 1.318 | %34,5 | 140,2 | 0,26 |

Bulgular:
1. Kaydırmadan kalma oranı (engaged/views) tüm kohortlarda ~%34 sabit; düşüş giriş kancasından değil.
2. Ort. izlenme % ile izlenme orta düzey ilişkili (r=0,53, log izlenme) ama tek başına yetmiyor: EE3DoJNFCr8 (Bardak şarkı, 20 Ara) kanal rekoru %222 yaptı, yine de 1,45k'da kaldı. 18 Ara'dan beri her video 1,0–1,7k tavanında: kanal düzeyinde besleme hacmi sorunu, içerik kalitesi tek açıklama değil.
3. Hipnotik format en zayıf: 8k0h (14 Ara, hit döneminde bile) 1,4k / %27 engaged / %89; bzgf %28 engaged. Halkalar v2 ~1 günde 805. Kuyrukta Domino ve Şeker Küre de hipnotik: risk.
4. Yayın saati karışık: hit dönemi 16:47 TSİ (13:47 UTC) slotu 5 videoda 1,4k–40,8k; 18 Ara'dan sonra kullanılmadı (20:47'ye geçildi). Tarih etkisiyle karışık, test gerekiyor.

Deneyler (her biri tek değişiklik):
- E1 Yayın saati: 6 gün boyunca 20:47 slotu ile 16:47 slotu dönüşümlü (formatlar dengeli). Birincil: 48 sa izlenme. Koruma: ort. izlenme %, engaged/views. 16:47 aynı zamanda kotanın taze olduğu saat (429 riski yok).
- E2 Hipnotik başlığa soru: Domino (düz "Wait/Never Ends" başlık) vs Şeker Küre başlığı soru biçiminde ("Can 320 candy balls snap into one perfect sphere? 🌈"). Birincil: engaged/views ve 48 sa izlenme. Koruma: ort. izlenme %.
- E3 Soğuk açılış: bir sonraki yeni sahnede ilk kare en yoğun an (montaj --baslangic ile doruk öncesi en kalabalık kareden başlat), içerik aynı. Birincil: engaged/views (hedef ≥%40). Koruma: ort. izlenme % ≥150, döngü dikişi.
Üretim kuralı: hipnotik en fazla 4 videoda 1; sıradaki üretimler soru formatları (sarkiyi_bil, sigacak_mi, hangisi_kazanir).

### E1 başladı (24 Ara, kullanıcı onayı)
- Akşam slotu: 25, 27, 29 Ara → 16:47 TSİ; 26, 28, 30 Ara → 20:47 TSİ (24 Ara Domino da 20:47 kolu). Gece slotu 02:47 değişmedi. 31 Ara'dan itibaren 20:47'ye döner.
- Otomasyon: trig_01GpWsyw81ep5duxUexJBHDu (cron 02,03,13,15,16,17,20,21 :47 TSİ). Kayıtların "deney" alanına "E1: 16:47 / 20:47" işlenir.
- Değerlendirme (31 Ara–1 Oca): her kolun 48 sa izlenme medyanı (birincil); ort. izlenme %, engaged/views (koruma). Formatlar iki kolda dengelenmeli; stok buna göre üretilmeli.
- Risk: stok. 24 Ara itibarıyla yalnızca Şeker Küre "bekliyor"; 26 Ara 02:47'den sonrası boş. Üretim otomasyonu (eski günlük üretim görevi) 22 Ara'da kapandı ve yeniden kurulmadı.

## Tam devir ve niş araştırması: 25 Ara 2026

Kullanıcı kanalın bütün yönetimini devretti ("bana hiç iş bırakma"); yalnızca gelir tarafıyla ilgilenecek. Sonuç: kullanıcıdan
rutin iş istenmez (yorum sabitleme hatırlatması kaldırıldı). İstisna: ödeme/hesap açma gibi yalnızca onun yapabileceği işler.

**Kanal:** 144.375 izlenme, 37 abone, 20 Short + 1 uzun. 18 Ara'dan beri her Short 1,0–1,7 bin.

**Yöntem:** YouTube Data API araması (3 sorgu, izlenmeye göre sıralı, 25 Kas sonrası), 55 kısa video + kanalları. Dikkat: izlenmeye
göre sıralı örneklem yalnızca kazananları gösterir (hayatta kalan yanlılığı); süre–izlenme ilişkisi neden değil, hipotezdir.

| Küçük / yeni kanal | Açılış | Abone | Çıkış yapan video | İzlenme | Süre |
|---|---|---|---|---|---|
| Simulated 3D | 9 Ara 2026 | 200 | "...at every viscosity, 0% to 100%" | 213 bin | 30 sn |
| Simulation Kaka | 1 Ara 2026 | 1.480 | "Marbles Fill/Build X" serisi | 184–263 bin | 41–111 sn |
| Cara3D | Kas 2026 | 593 | "0% vs 100% Softness" | 260 bin | 23 sn |
| Satissfried | Kas 2026 | 481 | "What happens when the sphere hits 1,000kg?" | 319 bin | 23 sn |
| Siju Clips | Kas 2026 | 9.030 | "When Does a Dice Become a Marble?" | 256 bin | 15 sn |

- 100 bin+ alan videoların süresi 7–111 sn, çoğu 15–44 sn; bizimkilerin hepsi 7–8 sn.
- Ortak yapı: tek değişken adım adım tırmanır (0→100%), her adım küçük bir sonuç verir, son adım merak edilir. Diğer yol: bir şey dolar/inşa edilir.
- "Top halkalardan kaçıyor" türü doymuş (çok kanal, çoğu 3–40 bin): girmiyoruz.

**E4 (yeni):** 15–25 sn, tırmanan karşılaştırma veya dolma/inşa sahnesi, sürpriz sonla. Birincil: 48 sa izlenme (kıyas: 18 Ara sonrası medyan ~1,3 bin).
Koruma: ortalama izlenme süresi ≥ 14 sn (8 sn'lik videolarda 11–14 sn). Ortalama izlenme % kısa döngülerle KIYASLANMAZ (süre farklı).
Karar: 4 E4 videosundan sonra medyan ≥ 2 kat ise üretimin çoğu E4 olur; değilse eski formatlara dönülür.
E4 videoları E1 kıyasını bozmamak için 30 Ara'ya kadar yalnızca 02:47 slotuna konur (kayıt sırası buna göre).

### Format önceliği (25 Ara, en güncel)
1. E4: tırmanan karşılaştırma / dolma-inşa (15–25 sn). İlk örnek: `ziplama_yuzde.py` (Video 25).
2. Sığacak mı, şarkıyı bil, hangisi kazanır (8–10 sn). Hipnotik en fazla 4 videoda 1.
3. Fikirler (kendi tasarımımız olmalı, başka kanalın sahnesi/karakteri kopyalanmaz): "Kaç köşede yuvarlanır?" (kare→daire rampa) ✅ 3d-27,
   "Kaç bilye köprüyü çökertir?" (1, 10, 100...) ✅ 3d-29, "Kaç derecede kayar?" (rampa eğimi 0→60°) ✅ 3d-28, şeker bilyelerle dolan saydam gitar/kalp/ev (kalp ✅ 3d-31).
   "Küçük domino devi devirir mi?" (5 mm → 126 m, x1,5) ✅ 3d-30.
   "Fili kaç balon kaldırır?" (108 balon, sakız kopar) ✅ 3d-32.
   "Engelin altından kim geçer?" (ördek, domuz, fil, limbo yapan zürafa; sigacak_mi) ✅ 3d-33.
E4 için §10–11'in "8 sn döngü" süresi uygulanmaz; doruk sonda, son 0,3–0,65 sn, ses boşluğu ≤1 sn ve §8 listesi aynen geçerli.

### Otomasyon v4 (25 Ara, tam devir)
- **Yükleme + yorum:** trig_013qDjochA66AbG68nUfaXMg (26 Ara'dan beri; öncesi trig_01GpWsyw81ep5duxUexJBHDu, kapalı). Yükleme düzeni v3 ile aynı; 13:47 ve 21:47 çalışmaları ayrıca yorumları cevaplar ve 24 saati dolan şarkı cevaplarını açıklar.
- **Günlük üretim (23:11):** trig_01PUJRDXzFu49UXeEXx13HYb; **haftalık analiz (Pzt 11:23):** trig_0161ZFPBpAEB1iTXuuD52xL5. İkisi de kalıcı üretim oturumuna bağlı: session_016oQn2W4RmgfsjE8N3jCPTR. **Bu oturum silinirse iki görev de durur** (22 Ara'da olan buydu).
- Yorum sabitleme API'de yok; artık kullanıcıdan istenmiyor.
- **Yarım kalırsa:** `taslak_kayitlar.json` içindeki videolar (3d-23 `renk_tupleri.py`, 3d-24 `diyafram.py`, 3d-25 `ziplama_yuzde.py`) ana oturumda render ediliyor. Dosyası `videolar/`de ya da kaydı kuyrukta yoksa günlük üretim önce onları render edip kontrol eder ve kuyruğa bu kayıtlarla ekler. 3d-25'in ışığı son haliyle önizlenmedi, ilk karelere bakılmalı.

## Rapor: 26 Ara 2026 (08:20 TSİ)
- Kanal: 147.144 izlenme, 39 abone, 23 video.
- **25 Ara 16:47** Video 21 Şeker Küre (KYqAgclIJ3U, E1 16:47): +15,5 saatte 7 izlenme. Ayarlar (herkese açık, çocuklara özel değil, işlendi) normal giden videolarla aynı; neden bilinmiyor. Yeniden yüklenmez, 48 saatte tekrar bakılır. E1 kıyasında aykırı değer olarak ayrıca belirtilir.
- **26 Ara 02:47** Video 25 Yüzde Kaç Zıplak (TqrwhZtIfak, E4 #1): +5,5 saatte 1.265 izlenme, 13 beğeni (%1,03). Aynı yaşta 18 Ara sonrası: 884 / 1.067 / 1.124. Tek video, sonuç yok.
- Yükleme görevi depoya push edemiyor (403, depo görevin kaynaklarında değil); kuyruk burada kanala göre eşitlendi.
- **403 düzeltildi (26 Ara 21:02 TSİ):** eski görev her çalışmada deposuz yeni oturum açıyordu. Yerine trig_013qDjochA66AbG68nUfaXMg kuruldu: takvim ve yükleme/yorum kuralları aynı, depoya yazabilen kalıcı yükleme oturumuna bağlı (session_016oQn2Ysr7k4n5FkEfeeq3d). Deneme push'u geçti (6903347). Eski trig_01GpWsyw81ep5duxUexJBHDu kapalı, yedek olarak duruyor; **ikisi aynı anda açılmamalı** (çift yükleme). **Yükleme oturumu silinirse yayın durur**: o zaman eski görev yeniden açılır.

## Rapor: 27 Ara 2026 (21:44 TSİ)
- Kanal: 154.663 izlenme (+7.519 / 37 saat), 39 abone (değişmedi).
- E4 #2 Kaç Köşe (HwX7IzaN7EQ): +19 saatte 7.248. E4 #1 Yüzde Kaç Zıplak (TqrwhZtIfak): +43 saatte 2.469. 17 Ara'dan beri en iyi iki sonuç Kaç Köşe ve Son Küp.
- E3 Son Küp (mZSY_4wEne4, 8 sn, E1 20:47): +25 saatte 6.001. Yükseliş yalnızca E4'e bağlanamaz.
- Renk Tüpleri (EIaGC-bA4_0, E1 16:47): +5 saatte 1.263.
- Şeker Küre (KYqAgclIJ3U): +53 saatte 10. Dağıtım almadı, neden bilinmiyor; yeniden yüklenmez, E1 kıyasında aykırı değer.
- E4 kararı 4 videodan sonra (sıradakiler: 3d-29, 3d-30, 3d-31).

## Niş taraması ve E5 kararı: 28 Ara 2026 (kullanıcı isteği: "hangi videolar patlamış, o tarz üret")

**Yöntem:** Data API, 4 arama (28 Kas sonrası, kısa, izlenmeye göre), 86 videonun sayacı + 13 kanalın bilgisi + 5 kanalın son yüklemeleri.
Arama sonuçları yalnız kazananları gösterir; bu yüzden formatın tutarlılığı kanalın SON videolarının tamamına bakılarak ölçüldü.
Rakiplerin para kazanıp kazanmadığı dışarıdan GÖRÜLEMEZ; yalnızca boyutları biliniyor.

| Kanal (açılış) | Abone / toplam izlenme | Format, süre | Son videolar |
|---|---|---|---|
| Bouncelegant (Mar 2026) | 146 bin / 319 M | %0 vs %100 yumuşaklık, 22–27 sn | 11 son video: 45–298 bin, **hepsi 45 bin üstü** |
| Bounce Theory (Eki 2026) | 119 bin / 305 M | yumuşak kule, 15 sn | 1 örnek: 444 bin |
| Square Derby (Ağu 2026) | 11 bin / 26,8 M | renk yarışı, 85 sn | 2 örnek: 109–165 bin |
| KidoPop (6 Ara 2026) | 957 / 3,3 M | "8 bilye 7 koltuk, kim kaçırır?" 30 sn | 1 hit 2,8 M; koltuk/araç serisinin devamı 1–76 bin (çoğu 10–19 bin) |
| Breaking Point 3D (29 Kas 2026) | 1.790 / 2,7 M | zincirleme cam/bilye | 2 hit ~1 M+, kalan 11 video 2–12 bin |
| Kinetic Turnip (16 Ara 2026) | 2.050 / 2,7 M | "How many sides until...", 60 sn | 1–284 bin, çok dalgalı |

- **Tek tutarlı format yumuşaklık karşılaştırması.** Küçük kanallarda da çalışıyor ama garanti değil (Automa 60 bin, Satisfy Labs 40 bin, Mango Sims 37 bin; Mrrr Beasto 3,6 bin, Data Gyaan 2 bin).
- "Kaç X olunca" formatı bizde de çalışıyor (Kaç Köşe +28 saatte 9,4 bin) ama nişte dalgalı.
- Uzun derleme (Simulation Kaka, 5–15 dk): 0,5–5,5 bin izlenme; Shorts'tan uzun videoya geçiş zayıf.

**E5 (yeni): yumuşaklık karşılaştırması.** Fizik motoru `jole_fizik.py` (dörtyüzlü sonlu eleman, tekrar kullanılabilir), ilk video `jole_donut.py` (3d-34).
Birincil: 48 sa izlenme, kıyas E4 ile aynı (medyan ~1,3 bin). Koruma: ort. izlenme süresi ≥ 14 sn. Karar 4 E5 videosundan sonra; ≥ 2 kat ise haftanın yarısı E5.
**Bizim imzamız (kopya değil):** gözlü jöle karakterler, yiyecek/oyuncak sahneleri, 5 basamaklı merdiven, sonda tek kazanan. Altın kapsül + mermer görünümü, başka kanalın sahnesi, adı veya karakteri kullanılmaz.
Fikirler: jöle ayı merdivenden iner; jöle dişlilerin arasından; jöle kedi kavanoza sığar mı; jöle balık file; jöle top merdaneden geçer.

### Format önceliği (28 Ara, EN GÜNCEL; 25 Ara listesinin yerine geçer)
1. **E5 yumuşaklık** ve **E4 tırmanan "kaç tane / kaç derece"**: yeni üretimlerin 4'te 3'ü, dönüşümlü.
2. "Kim dışarıda kalır?" (N karakter, N-1 yer; ör. ördekler ve kayık) ayda birkaç deneme: tek hitte tavanı yüksek, ortalaması düşük.
3. Sığacak mı, şarkıyı bil, hangisi kazanır (8–10 sn): kalan yerler.
Her video farklı sahne + farklı fikir olmalı. YouTube'un para kazanma kuralı "minimal variation across videos" ve şablon içeriği dışlıyor (support.google.com/youtube/answer/1311392); aynı sahnede yalnız parametre değiştirmek yasak.

**Shorts hakkında YouTube'un söyledikleri:** sıralama ağırlıkları yayımlanmıyor. Yayın saati, günlük sayı ve hashtag "sır" değil; silip yeniden yükleme spam riski (Todd Sherman, 2023). 1 Eki 2026'dan beri özgün içerik öne çıkarılıyor, başkasından alınan içerik geri itiliyor (üçüncü taraf aktarımı).

**Gelir eşiği:** Bugün 1.000 abone + 10 M nitelikli Shorts izlenmesi/90 gün. 1 Şub 2027'den itibaren yeni başvuruda 20 M/90 gün veya 8.000 saat/365 gün; Shorts reklam payı için ayrıca 90 günde 10 M.

### 3d-34 Jöle Donut hazır (28 Ara, ilk E5)
- 13,57 sn, 407 kare; dikiş ve son saniye hareketi OK; −13,9 LUFS, tepe −2,6 dBFS (ilk montaj −0,2 idi, alimiter 0.72 ile düzeltildi).
- Kuyrukta E4'lerin önünde; hedef 29 Ara 02:47. "deney" alanı "E4 yuvası" ile başlıyor ki E1 bitene (30 Ara) kadar yükleme görevi onu akşam slotuna koymasın. **Değerlendirmede E5 sayılır, E4 medyanına katılmaz.**
- Süre 13,6 sn olduğu için ≥ 14 sn ortalama izlenme koruması bu videoda ancak tekrar izletmeyle geçilir; burada ortalama izlenme yüzdesine (≥ %100) bakılır.

## Rapor: 28 Ara 2026 (haftalık analiz, 11:25 TSİ)

**Kaynak.** Data API (anlık) + Analytics API (günlük veri 25 Ara'da bitiyor). Yaşlar yayın saatine göredir; 48 saati dolmayan videolara hüküm verilmez.

| Gösterge | 21 Ara 11:30 | 28 Ara 11:25 | Değişim |
|---|---|---|---|
| Toplam izlenme | 137.710 | 166.272 | +28.562 (~4,1 bin/gün; önceki hafta ~93,5 bin) |
| Abone | 35 | 38 | +3 (26–27 Ara'da 39'du) |
| Video | 16 | 27 | +11 |

- 26 Ara 08:20'den beri 51 saatte +19.128 (~9 bin/gün). Bunun ~16 bini iki videodan: Kaç Köşe ve Son Küp.
- Trafik (21–25 Ara): Shorts akışı %96,4, arama %2,5. Akışta engaged %34, ort. izlenme %127 (28 günlük: %35, %175).

**Haftanın videoları**

| Video | Yaş | İzlenme | Deney |
|---|---|---|---|
| Kaç Köşe | 33 sa | 9.875 | E4 (erken) |
| Son Küp | 39 sa | 6.209 | E3, E1 20:47 (erken) |
| Yüzde Kaç Zıplak | 57 sa | 2.500 | E4 |
| Hiç dolmayan delik | 6 gün | 1.687 | D9/T1 |
| Domino Sarmalı | 87 sa | 1.376 | T2, E1 20:47 |
| Halka Ksilofon | 81 sa | 1.366 | gece |
| Renk Tüpleri | 19 sa | 1.281 | E1 16:47 (erken) |
| Halka Geçiş | 6,6 gün | 1.171 | |
| Halkalar v2 | 5 gün | 990 | T2 |
| Köprü Bilye | 9 sa | 898 | E4 (erken) |
| Şeker Küre | 67 sa | 11 | E1 16:47, E2 (dağıtım almadı) |

**Deneyler**
- **E1 (saat): sonuç yok.** 48 saati dolan yalnızca birer video var, 16:47 kolundaki de hiç dağıtım almayan Şeker Küre. Değerlendirme 1 Oca sonrası.
- **E2 (hipnotik soru başlığı): ölçülemedi.** Şeker Küre 11 izlenmede kaldı; başlıkla ilgisi gösterilemez. Kapatıldı.
- **E3 (soğuk açılış): sonuç yok.** Tek video, 39 saatlik, Analytics verisi henüz yok. İlk sayı iyi (6,2 bin).
- **E4: karar için erken.** 48 saati dolan tek video 2.500 (kıyas medyanı ~1,3 bin, 1,9 kat); ort. izlenme 14 sn, koruma sınırında. Karar 4 video olgunlaşınca.
- **D9/T1 (sorusuz yoğun döngü): ret.** 1.687 izlenme, 1,0–1,7 bin bandının içinde; ort. izlenme %126, koruma %160'tı.
- **T2 ("Satisfying 3D Loop" başlığı): etki görülmedi.** İki video 990 ve 1.376. Hipnotik yeni üretim durdu.

**Niş taraması (3 arama, 14–28 Ara, izlenmeye göre sıralı; yalnız kazananları gösterir)**
- "Kaç X olunca" araması: ilk 24 sonucun medyanı ~3 bin. En iyi üçünde nesnenin **şekli** değişiyor (kenar sayısı → yuvarlanma 39–41 bin, sivri uç → kesme 27 bin).
  Nesne **sayısını** artıranların (bilye, top, lastik) çoğu 1–5 bin (istisna: "kaç inci" 27 bin). Bizde de Kaç Köşe önde; Köprü Bilye henüz erken. Hipotez, kanıt değil.
- Yumuşaklık araması: yeni sonuçların baktığımız hepsi 49 bin üstü; 516 aboneli kanal bile 50 bin. E5 kararını destekliyor.
- **İkinci tutarlı format: akışkanlık merdiveni.** BlendRealm 3D (Eyl 2026, 7,6 bin abone): son 13 Short'un hepsi 23 bin üstü, medyan ~86 bin, 19–29 sn, yiyecek temalı.
- Satisfy-Lab37 (Kas 2026, 4 bin abone): son 15 video 1,5 bin – 3,3 M, medyan ~42 bin; çok dalgalı, hitleri şekil dönüşümü ve "deliğini bulamayan şekil".
- PulseCore (13 Ara 2026): 3,1 M izlenmenin 3,0 M'si tek video. Tek hit örneği, format kanıtı sayılmaz.

**Hedefe mesafe.** 31 Ara hedefleri (150 abone, 500 bin) tutmayacak: %25 ve %33.
- Alt seviye: 38/500 abone; 3 M/90 gün = günde ~33 bin (bizde haftalık ort. 4,1 bin, son iki gün ~9 bin).
- Tam YPP (1 Şub sonrası): 38/1.000 abone; 20 M/90 gün = günde ~222 bin, yani son iki günün ~25 katı. Bugünkü hızla gerçekçi değil.

### Format önceliği (28 Ara haftalık rapor, EN GÜNCEL; aynı günün sabah listesini sürdürür)
1. **E5 yumuşaklık** ve **E4 tırmanan karşılaştırma**: yeni üretimlerin 4'te 3'ü, dönüşümlü. E4'te artan şey nesne sayısı değil, nesnenin **şekli veya özelliği** olsun.
2. **Akışkanlık merdiveni** (%0 → %100, yiyecek/oyuncak temalı): 1 deneme; önce fizik ve görüntü kısa önizlemeyle sınanır, inandırıcı değilse yapılmaz.
3. "Kim dışarıda kalır?" (N karakter, N-1 yer): ayda birkaç deneme.
4. Sığacak mı, şarkıyı bil, hangisi kazanır (8–10 sn): kalan yerler. Yeni hipnotik yok.

**Yeni özgün fikirler**
- E4: "Kaç dişte tutunur?" Dişli gözlü oyuncak tırtıl eğik peynir rampasını tırmanır; diş 0 → 3 → 6 → 12 → 24, yalnız sonuncusu tepeye varır. ✅ 3d-36 (diş yerine bacak: 0, 2, 4, 8, 16).
- E4: "Ne kadar eğri olunca su dökülmez?" Kaşık düz tahtadan kepçeye 5 adımda bükülür, her adımda aynı renkli boncukları taşır.
- E4: "Yelken ne kadar büyük?" Fındık kabuğu tekne, aynı rüzgâr; yelken büyür, son boy adaya ulaşır.
- E5: jöle ahtapot kavanoz ağzından çıkar; %0 takılır, %75 son kolu kalır, %100 çıkar.
- E5: jöle ayı salyangoz kabuğu biçimli kaydıraktan iner; dar kıvrımda sertler sıkışır.
- Akışkanlık: gözlü pankek kulesine dökülen bal, %0 taş gibi durur, %100 bütün katları kaplar. ✅ 3d-37.
- Kim dışarıda kalır: 6 ördek, 5 kişilik kayık; son ördek kürek olur.

## Format avı: 28 Ara 2026 akşam (KULLANICI KARARI, önceki deney ve önceliklerin yerine geçer)
Kullanıcı: "Patlayan formatı bulana kadar sadece nişteki diğer kanalların patlayan formatlarını dene, patlayan formatı yakaladığında üretime o tarzdan devam et."

**Ders:** Bizim ilk haftada tek videosu patlayan formatlar tekrarlanınca düştü: "tek boşluk" 40,8 bin, "şarkıyı bil" 34,1 bin, "hangi bilye kazanır" 26,8 bin; aynı formatların sonraki videoları çoğunlukla 1–2 bin. Bu yüzden tek hit yetmez, ikinci video şart.

| Kod | Niş formatı (nerede patladı) | Bizde durum |
|---|---|---|
| **F1** | Şekil merdiveni: "kaç kenar/diş olunca olur?" (Kinetic Turnip 284 bin, Loop Forge 41 bin) | **ADAY:** Kaç Köşe 68 saatte 11.402 (29 Ara 23:12 TSİ). Doğrulama: 3d-35 civciv 6,4 saatte 992 (akşam slotu); 3d-36 tırtıl 30 Ara 02:47'de yayınlandı |
| **F2** | Yumuşaklık %0 → %100 (Bouncelegant 45–298 bin) | 3d-34: 26 saatte 1.431 (48 saat 30 Ara 20:47'de dolar) |
| **F3** | Akışkanlık %0 → %100, yiyecek (BlendRealm 3D medyan ~86 bin) | 3d-37 kuyrukta (bal/pankek, fizik önizlemesi inandırıcı) |
| **F4** | "Kim dışarıda kalır?" N karakter, N-1 yer (KidoPop 2,8 M) | denenmedi |
| **F5a** | Küçükten deve zincirleme (Breaking Point 3D ~1 M) | **ADAY, EN GÜÇLÜ:** 3d-30 domino 20,4 saatte **33.852** (29 Ara 23:12 TSİ). Doğrulama: 3d-38 ve 3d-39 kuyrukta |
| **F5b** | Dolma / yük bindirme (Simulation Kaka 269 bin) | Köprü 44 saatte 1.151 (zayıf); 3d-31, 32 sırada |
| **F6** | Yumuşak kule çöküşü, 15 sn (Bounce Theory 444 bin) | denenmedi |
| **F7** | Uzun renk yarışı, 60–85 sn, tur tur elenme (Square Derby 109–165 bin) | denenmedi (kısa yarışlarımız bu format değil) |

**Kurallar**
1. Bu tablo dışında format üretilmez ve yayınlanmaz. 3d-24, 26, 28, 33 "yedek" oldu. Stok biterse slot boş kalır, format dışı video konmaz.
2. Aday: 48 saatte ≥ 10.000 izlenme (son dönem medyanımız ~1,3 bin). Aday çıkınca sıradaki 2 üretim o formattan, farklı sahne ve fikirle.
3. **Tuttu:** adayın sonraki 2 videosundan en az biri 48 saatte ≥ 5.000. O andan sonra bütün üretim o formattan.
4. Eleme: aynı formatın 2 videosu da 48 saatte < 2.000 ise format bırakılır.
5. Tutan format da izlenir: art arda 3 video < 2.000 olursa ava dönülür, tabloya yeni niş formatı eklenir.
6. Aday yokken sıra: F1 doğrulama, F3, F4, F2, F6, F7. 48 saati dolmayan videoya "elendi" denmez (eşiği erken geçen aday olabilir).
7. Format alınır; başka kanalın sahnesi, karakteri, adı, görüntüsü alınmaz. Sahne her videoda farklı olur (YouTube para kazanma kuralı: şablon içerik).

E1 (saat) deneyi formatlar değiştiği için sonuçsuz kapatıldı; saatler aynı kalır. E4/E5 adları yerine F kodları kullanılır.

### Format önceliği (28 Ara akşam; yerini 29 Ara bölümü aldı, her tur yapılacak kontroller geçerli)
1. F1 doğrulama, 2 video: "Kaç dişte tutunur?" (gözlü tırtıl eğik peynir rampasında, diş 0 → 3 → 6 → 12 → 24) ve "Kaç kollu anahtar kapıyı çevirir?" türünde başka bir **şekil** fikri. Sahne Kaç Köşe'den belirgin farklı.
2. F3: gözlü pankek kulesine dökülen bal, %0 taş gibi durur, %100 bütün katları kaplar (önce kısa fizik önizlemesi).
3. F4: 6 ördek, 5 kişilik kayık.
4. F2: jöle ahtapot kavanozdan çıkar. 5. F6: gözlü makarna/marşmelov kulesi. 6. F7: 60+ sn oyuncak yarışı, her turda biri elenir.

**Her üretim turunda (bu önceliğin parçası):**
- Önce kazanan kontrolü: son 14 günün videolarının izlenmesi (videos.list, yalnız okuma) "Format avı" eşikleriyle kıyaslanır, tablodaki "Bizde durum" sütunu sayı ve yaşla güncellenir. Tur özetinde aday veya tutan format ilk satırda yazılır.
- Bir format aday olduysa ya da tuttuysa o formattan üretilir ve kuyrukta öne konur. Kullanıcının 28 Ara kararı gereği tutan formatta "art arda en fazla 2" sınırı uygulanmaz.
- Stok sayımında yalnız "bekliyor" kayıtlar sayılır. "deney" alanına F kodu yazılır.

**NUMARA AYRILDI: 3d-35** = F1 doğrulama 1, `civciv_araba.py` (köşeli tekerlekli araba, civciv; ana oturumda render ediliyor, kuyruğa oradan eklenecek). Yeni üretim 3d-36'dan başlar: F1 doğrulama 2 (tırtıl ve dişler), sonra F3 bal/pankek.

## Analiz: 29 Ara 2026 21:37 TSİ
Kanal 178.120 izlenme, 51 abone. Domino 18,8 saatte 33.860: tüm zamanların 3. videosu, 18 Ara'dan beri açık ara en iyisi.

- **F5 ikiye ayrıldı.** Domino ile köprü aynı kodu taşıyordu ama aynı format değil. Dominoda her adım bir öncekinin 1,5 katı, kamera uzaklaşıyor ve sonda dev var; köprüde yalnız nesne sayısı artıyor.
- **Saat (ipucu, kanıt değil):** 02:47 TSİ (ABD doğu 18:47) videolarının 5/12'si 10 binin üstünde, medyan ~2,2 bin; akşam slotlarının 1/16'sı, medyan ~1,4 bin (civciv hariç). 18 Ara sonrası 2/8'e karşı 0/11. Karıştıran etken: E4 kayıtları özellikle geceye kondu. Bu yüzden aday formatın doğrulamaları **02:47** slotuna konur; akşam slotunda düşük kalan doğrulama tek başına eleme sebebi sayılmaz, format bir kez de gece denenir.
- **Kapanış (izlenme eğrisi):** Zıplak'ta %94–95'te 0,73 → 0,50; Son Küp'te %89–90'da 1,69 → 1,35: sonuç belli olunca izleyici çıkıyor. Kaç Köşe'de böyle bir düşüş yok. Kural: sonuç videonun son ~%5'inde görülür ve doğrudan başa bağlanır; sonrasında bekleme yok.
- **Ortalama izlenme yüzdesi dağıtımı tek başına açıklamıyor:** Bardaklar %221 ile 1,5 bin, Kaç Köşe %115 ile 11 bin. Formatlar yalnız bu sayıyla seçilmez.
- Domino'nun izlenme eğrisi 31 Ara–1 Oca'da gelir; gelince buraya yazılır.

### Format önceliği (29 Ara 21:40 TSİ; yerini 30 Ara 15:00 bölümü aldı)
1. **F5a, sıradaki 2 üretim (3d-38, 3d-39):** küçücük bir şey adım adım büyüyen bir zincir başlatır, sonda dev olur. Ortak yapı: ilk 0,5 sn'de hareket; her halka öncekinden belirgin büyük (~1,5 kat); kamera uzaklaşır, tanıdık nesneler ölçek verir; dev an son ~%5'te, sonra kusursuz döngü; 14–16 sn. **Yeni bir domino dizisi yapılmaz**, sahne ve mekanizma farklı olur (şablon içerik kuralı).
   - 3d-38: "Bir damla havuzu doldurur mu?" Damla yüksüğü devirir, yüksük fincanı, fincan kovayı, kova fıçıyı... sonda dev kazan dökülür. Akışkan inandırıcı olmazsa su yerine renkli boncuk. ✅ 3d-38: 14 kap, ×1,6, su gerçek benzetim.
   - 3d-39: "Bezelye kadar bilye gülleyi oynatır mı?" Her bilye kendinden 1,5 kat büyüğünü yuvasından iter, sonda dev bilye oyuncak kaleyi yıkar. ✅ 3d-39: bilye yerine 12 meyve/sebze, bezelyeden 1,4 tonluk kabağa.
   - Yedek fikirler: balık balığı yutar (küçükten balinaya); fındık kadar kartopu yamaçta büyür.
2. F1: 3d-36 sonucu beklenir, yeni F1 üretilmez. 3. Sonra F4, F2 (jöle ahtapot), F6, F7.
- **F5a tuttu** sayılır: 3d-38 veya 3d-39 48 saatte ≥ 5.000. O zaman bütün üretim F5a.
- **Kuyruk sırası (bekliyor kayıtları):** 3d-31, **3d-38**, 3d-37, **3d-39**, 3d-32. Böylece F5a videoları 31 Ara 02:47 ve 1 Oca 02:47'ye düşer (hazırlık turu önce akşam, sonra gece slotunu doldurur). 3d-38 30 Ara 13:47 TSİ'den önce kuyrukta olmalı; yalnız biri yetişirse o öne alınır.

## Analiz ve kanal güncellemesi: 30 Ara 2026 01:10 TSİ (kullanıcı isteği)
Kaynak: YouTube Analytics API (13–27 Ara dolu; domino ve sonrası henüz yok) + Data API anlık sayaçlar.

**Bulgular**
1. **Tekrar eden sabit kare izleyiciyi kaçırıyor.** Köprü'de eğri videonun %26–45'inde (4,0–6,9 sn) 1,37 → 1,02; Zıplak'ta %26–45'te 1,16 → 0,92. Aynı aralıkta Kaç Köşe 1,32 → 1,18, belirgin kırılma yok. Köprü'nün o saniyelerinde kamera sabit, yalnız sayaç artıyor. 3 video, güçlü ipucu ama kanıt değil.
2. **Kapanış:** Zıplak'ta %94 → %95'te 0,72 → 0,50 (sonuçtan sonra bekleme). 29 Ara kuralı aynen geçerli.
3. İlk saniyede kalma (engaged/views): Kaç Köşe %44, Zıplak %45, Köprü %36; kısa videolar %22–42. Kalma oranı da tek başına dağıtımı açıklamıyor (Zıplak 2,6 bin).
4. İzlenmenin %97'si Shorts akışı, arama %2, kanal sayfası %0,5. Kanal sayfası düzenlemesi izlenmeyi büyütmez, amacı gelen kişiyi aboneye çevirmek. Büyüme videodan gelir.
5. ABD en büyük ülke (31,9 bin), sonra Endonezya, Hindistan, Filipinler, Vietnam, Brezilya. Çeviri dilleri (id, pt, es, vi) doğru.
6. Abone: 13–27 Ara'da 51 kazanıldı, 13 kaybedildi. Kazancın 39'u ilk 5 günde.

**Yeni üretim kuralı (F5a dahil her video):** 4.–7. saniye arasında yeni bir şey olur (kamera açısı/uzaklığı, nesne türü veya ölçek değişir). Yalnız sayaç artan sabit kare 3 sn'den uzun sürmez. Son dolma/bekleme bölümü 2 sn'yi geçmez.

**Yapılanlar**
- 3d-31 Şeker Kalp yeniden kesildi: 16,43 → 12,57 sn. İlk 4 sn ve 170–187. şeker arası 2x, orta bölüm aynı. Ses olaylardan yeniden üretildi (-14,4 LUFS, -1,6 dBTP), dongu_kontrol OK. Eski kesim git geçmişinde (62b9d4b).
- Yeni oynatma listesi "Tiny to giant & how many until? 💥" (PLEUiKR-Pas5Y), 6 video. kuyruk.json'da karsilastirma, tirmanan_karsilastirma ve dolma_insa artık bu listeye gider (hipnotik listesine ek ekleme aynı).
- Kanal ana sayfasına 4 bölüm: yeni liste, Will it fit, Which one wins, Name the song (önceden hiç yoktu).
- Kanal açıklaması ve anahtar kelimeler güncel formatlara çevrildi. Başlık, görsel, ülke, dil değişmedi.
- GitHub: AgriciDaniel/claude-youtube, pauling-ai/youtube-mcp-server ve benzerleri incelendi (yalnız tanım düzeyinde); eldeki analiz araçlarının tekrarı oldukları için kurulmadı.

**Ölçüm:** Şeker Kalp 48 sa izlenme + %26–45 aralığındaki düşüş (kıyas: Köprü 1,1 bin, 0,35). Farklı sahne olduğu için tempo etkisi tek başına ayrılamaz.

**Geri alma (eski kanal metni):**
```
Coded in Python, animated in Blender: endless satisfying 3D loops. 🌀

Every scene is built from scratch. No templates, no stock footage, no copyrighted music; even the sound is generated from code.

Series: 🏁 Which one wins? · 🎵 Name the song · 🎯 Will it fit? · 🌀 Endless loops

New loops every day. Pick your answer in the comments, then subscribe and drop in. 🎯
```
Eski anahtar kelimeler: "oddly satisfying" satisfying "3d animation" blender "marble race" "which one wins" "name the song" "guess the song" "perfect loop" "satisfying loops" relaxing physics shorts

## Kanal incelemesi: 30 Ara 2026 14:00 TSİ
- 207.572 izlenme, 50 abone. Domino 34.025'te durdu. F1 doğrulamaları zayıf: civciv 21 saatte 1.059, tırtıl 11 saatte 1.133 (48 saat dolmadı).
- **Küçükten deve domino nişte şu an çok sıcak** (15 Kas sonrası arama, 24 video): Thoresq 636 bin + 299 bin, SimOrbit 3D 576 bin, Jan3dCav 147 bin; en düşüğü 12,8 bin. Bizimki 34 bin ile ortalarda. Rakiplerin ortak yanı: gerçek tanıdık nesne, açık sade zemin, yazısız ekran, 11-23 sn, küçük nesneler kameraya yakın başlar.
- Marka uyarısı: rakipler iPhone/Apple logosu kullanıyor; biz kullanmayız. Tanıdık ama markasız nesne: kitap, kapı, buzdolabı, kurabiye, bavul.
- **Yeni F5a fikirleri (3d-38/39'dan sonra):** kitaplar (cep sözlüğü -> bina boyu ansiklopedi); kurabiye -> değirmen taşı; bavul -> konteyner. Mekanizma ve kamera her videoda değişir.
- 3d-37 ve 3d-31 aydınlatıldı (0,43 -> 0,52; 0,33 -> 0,50).

## YouTube bu videoları neden dağıtıyor: 30 Ara 2026 15:00 TSİ (kullanıcı isteği)
**Yöntem:** 16 rakip kanal, 374 Short (son 15 + en popüler 15), sonra dalga aramaları. Kanal içi kıyas yapıldı: kanal, kitle ve saat aynıyken farkı ne yaratıyor? Kaynak: YouTube API + RSS (`nis_tara.py`), resmi yardım sayfaları.

**Resmi olarak bilinen (YouTube Yardım 11914225, 16533387, 16559651):** sıralama sinyalleri izlemeyi seçme / geçme, ortalama izlenme süresi ve yüzdesi, beğeni ve anket. Her video kendi taze verisiyle değerlendirilir, tek zayıf video kanalı cezalandırmaz. Yayın saatinin uzun vadeli etkisi bilinmiyor. Rakip video daha iyiyse gösterim ona gider. Eşik değer açıklanmıyor.

**Ölçülen:**
1. **Format, kanaldan daha belirleyici.** SimOrbit 3D: aynı kanalda 55,3 M ile 27 bin. En iyi/medyan oranı kanalların hepsinde 5-126 kat.
2. **En temiz kanıt Snugloop** (5 Ara'da açıldı, 79 video, 14,5 M): incelenen son 50 videoda kabarcık katmanı 10/10 295 bin - 1,76 M; büyüyen küp 37-423 bin; tuğla 45-176 bin (iki kez seken sürümü 1,38 M); ahşap masa 5-86 bin.
3. **Sonsuz kendine benzer döngü en güçlü yapı:** takip edilen kanallarda son 4 günün en çok izlenen 10 videosunun en az 8'i (Xreder sarmal 10,6 M); 21-22 Ara'da SimOrbit tuğla 55 M ve 9,4 M. İzleyici bitişi fark etmez, tekrar izler.
4. **"İki kez sek, sonra TIK" dalgası (21 Ara'dan beri):** 6 ayrı kanalda ≥1 M (SimOrbit, Glass Drop 3D 6,3 M, Thoresq, WOODEN 3D LOOPS, For Some Reason Satisfying, Snugloop). 53 aboneli, 6 videolu BounceClick'te bile 7-48 bin. Tutmayanlar da var (0,8-10 bin): dalga garanti değil, taban daha yüksek.
5. **Süre:** ≤10 sn örneklerde medyan 83 bin ve 9/28 ≥1 M; 10 sn üstünde medyan 33-39 bin ve 5/73 ≥1 M. (Örnek kanalların en iyi ve en kötüleri; ipucu.) Bizim son videolar 12-17 sn.
6. **Tanıdık gerçek nesne:** Thoresq'te aynı domino zinciri telefonla 299 bin - 7,1 M, gökkuşağı/altın/düz blokla 8-36 bin.
7. **Şans payı büyük:** Marble3d'nin neredeyse aynı videoları 28-698 bin.

**Bizde eksik olan:** sonsuz iç içe döngü + 7-12 sn + yazısız + açık zemin + tanıdık nesne + her temasta eşzamanlı ses. Soru yazılı "hangisi/kaç" kurgusu bu dalgada yok.

### Format önceliği (30 Ara 15:00 TSİ; yerini aşağıdaki 15:30 bölümü aldı)
1. **F8 sek-sek-TIK, sonsuz dalış (7-10 sn):** ✅ 3d-40 klavye tuşları (`klavye_tik.py`). Sıradaki farklı nesneler: kurabiye kalıbına oturan kurabiyeler; bavula oturan eşyalar; yumurta kolisine yumurtalar. Stoklu oyuncak tuğla YAPILMAZ (herkes onu yapıyor).
2. **F9 sonsuz katman (12 sn):** ✅ 3d-41 çiçekler (`cicek_katman.py`). Sıradaki: mantarlar, şemsiyeler, makaron/krema. Yalnız renk değiştirip yayınlamak yasak (şablon içerik kuralı): nesne, büyüme biçimi ve kamera değişir.
3. **F10 sonsuz sarmal (6-9 sn):** kendine benzer domino sarmalı, tanıdık markasız nesneyle (kitap, dilim ekmek, kapı). Dev son parça yeni küçük sarmalı başlatır.
4. **F5a** doğrulaması sürer (3d-38, 3d-39). Kural aynı: 48 saatte ≥5.000 ise tuttu.
- Üretim turu her gece F8/F9/F10'dan sıradaki 2'yi yapar; F1-F4, F6, F7 üretimi durdu.
- **Ortak zorunluluk:** soru yazısı YOK, `--imza-yok`; ilk karede hareket; döngü matematiksel olarak birebir (kodda assert); parlaklık ≥0,50; her temasın sesi görüntüyle aynı karede.
- Ölçüt: F8 veya F9'da bir video 48 saatte ≥10.000 → aday; sonraki ikiden biri ≥5.000 → tuttu, üretim o formata döner. İkisi de <2.000 → elenir.
- **Her pazartesi** `python3 blender3d/nis_tara.py --gun 7`: "kat" ≥5 ve ≥2 kanalda görülen yeni format tabloya eklenir. Dalga ~10 gün sürüyor, geç kalan format atlanır.
- **Yayın sırası:** 30 Ara 20:47 klavye · 31 Ara 02:47 damla · 31 Ara 20:47 çiçek · 1 Oca 02:47 bezelye · 1 Oca 20:47 şeker kalp.

### Format önceliği (30 Ara 15:30 TSİ, EN GÜNCEL; kullanıcı talimatı, öncekilerin YERİNE geçer)
**Kullanıcı:** "Eski izlenmeyen konseptlerin üretimini durdur, sadece nişte tutan, milyonlar görüntülenmiş içerikleri üret ve paylaş."
**Üretilecek ve yayınlanacak TEK format ailesi** (hepsinin nişte ≥1 M örnekleri var):
| Kod | kuyruk "format" | Nişteki kanıt | Bizde yapılan | Sıradaki nesneler (sırayla) |
|---|---|---|---|---|
| F8 sek-sek-TIK + sonsuz dalış, 9 sn | `sek_tik` | SimOrbit 55,3 M; Glass Drop 6,3 M; 4 kanalda daha ≥1 M | 3d-40 klavye; ✅ 3d-43 yumurta kolisi (`yumurta_koli.py`); ✅ 3d-46 kurabiye (`kurabiye_kalip.py`: şekil eşleştirme, girdap akış, kuyrukta) | çikolata kutusu |
| F10 sonsuz büyüyen domino sarmalı, 6-9 sn | `sonsuz_sarmal` | SimOrbit 29,5 M; Xreder 13,8 M ve 10,6 M | 3d-42 kitap; ✅ 3d-44 tost (`tost_sarmal.py`: iki kol, devrilince sürülmüş yüz açılır, kuyrukta) | kapı, çikolata tablet |
| F9 sonsuz katman, 12 sn | `sonsuz_katman` | Snugloop 1,1-1,8 M (4 video) | 3d-41 çiçek; ✅ 3d-45 mantar (`mantar_katman.py`: saplı büyüme, halka dalga, dönen kamera); ✅ 3d-47 şemsiye (`semsiye_katman.py`: dönerek açılma, V dalga, ileri giden kamera, kuyrukta); ✅ 3d-48 makaron (`makaron_sarmal.py`: para gibi dönüp yatma, dönen üç kollu sarmal, kuyrukta) | donut, yelpaze, hediye kutusu |
- **Kazanan kontrolü (30 Ara 23:12 TSİ):** yeni formatlardan yayında yalnız 3d-40 klavye var (2,4 saatlik, sayaç henüz 1; değerlendirme 1 Oca 20:47). 3d-42 kitap 31 Ara 02:47'de. Eskiler: domino 34.000 (44 sa), civciv 1.073 (30 sa), tırtıl 1.288 (20 sa).
- **31 Ara 04:00 TSİ:** 3d-40 klavye 7,2 saatte yalnız 7 izlenme (olağan video 5-6 saatte ~900-1.250). Şeker Küre'deki (KYqAgclIJ3U) dağıtım almama durumuna benziyor. Herkese açık, işlendi, çocuklara özel değil; ses dili "en" normal giden tırtılda da var, neden o değil. 3d-42 kitap 1,2 saatte 7, erken. Klavye ve kitabın eskilerden farkı: başlıkta hashtag yok, ekranda yazı yok, format yeni; hangisinin (varsa) etkili olduğu bilinmiyor. Dağıtım almayan video formatın başarısızlığı sayılmaz; eleme kuralına katılmaz. 31 Ara 23:11 üretiminde klavye ve kitap yeniden ölçülür; ikisi de <100 ise sonraki yüklemelerde başlığa ` #satisfying #shorts` geri konur (tek değişiklik).
- **31 Ara 13:55 TSİ, başlık kuralı UYGULANDI (23:11 beklenmedi):** API ölçümü: klavye 20 saatte 13, kitap 11 saatte 30 izlenme; ikisi de <100. Yeni yüklemelerde başlığın sonuna ` #satisfying #shorts` konur (KALITE §15'teki "başlıkta hashtag yok" maddesinin yerine geçer). Tek değişiklik budur; açıklama ve etiketler aynı kalır. 3d-44 kuyrukta güncellendi. 3d-41 (ZekBQwd9gT0) ve 3d-43 (1lqFSq-UqYY) YouTube'da zamanlı: başlıklarını kanalda ve kuyrukta BİRLİKTE yükleme oturumu değiştirir (eşleştirme başlıkla yapılıyor). Nedenin hashtag olduğu kanıtlı değil: ekranda yazı olmaması ve yeni format da olası. 3d-41 de 6 saatte <100 kalırsa sıradaki sınama ilk karede kısa yazı.
- **Ölçüm (31 Ara 23:12 TSİ):** 3d-41 çiçek 2,4 saatte 788 (ilk 1 saatte 746); klavye 26 saatte 13, kitap 20 saatte 51; domino 34.090. Yazısız ekran tek başına dağıtımı engellemiyor; hashtag etkisi olası, kanıtlı değil. Temiz sınama 3d-43 (F8, hashtagli).
- **Ölçüm (1 Oca 13:50 TSİ):** 3d-43 yumurta (F8, hashtagli) 11 saatte 2; çiçek (F9, hashtagli) 17 saatte 953; kitap (F10, hashtagsiz) 35 saatte 66; klavye (F8, hashtagsiz) 43 saatte 13; domino 34.279. Hashtag tek başına dağıtım getirmiyor. İki F8 de neredeyse hiç gösterilmedi; neden bilinmiyor (2 örnek: format, ilk kare ya da rastlantı). Dağıtım almayan video eleme sayılmaz, ama yeni F8 üretimi 3d-44 tost (1 Oca 20:47) ve 3d-45 mantar (2 Oca 02:47) ölçülene kadar BEKLER. 1 Oca gecesi: 3d-47 F10, 3d-48 F9; ikisi kuyrukta 3d-46 kurabiyenin (F8) ÖNÜNE yazılır.
- **Ölçüm (1 Oca 19:20 TSİ):** yumurta 16,5 saatte 3; çiçek 22,5 saatte 964; kitap 40,5 saatte 69; klavye 46,5 saatte 14; domino 34.299. F1 doğrulamaları 48 saati <2.000 ile geçti (civciv 1.123, tırtıl 1.504): F1 elenir. F5a doğrulama videoları (3d-38, 3d-39) 30 Ara'da hiç sınanmadan yedeğe alınmıştı; geri alınması kullanıcıya SORULDU. Cevap gelene kadar yedekte kalırlar, plan değişmez.
- **1 Oca 23:15 TSİ, 3d-47/48 kararı:** 3d-44 tost (F10, hashtagli) 2,4 saatte 0; yumurta 20 saatte 3; çiçek 26 saatte 976. Gerçek dağıtım alan tek yeni format F9, bu yüzden 3d-47 ve 3d-48 İKİSİ DE F9 yapıldı (üstteki "3d-47 F10" planı geçersiz). Yayın sırası mantar, şemsiye (F9), kurabiye (F8), makaron (F9): art arda en fazla 2 kuralı korunur. 3d-45 mantar da <100 kalırsa sorun formatta değil kanalda aranır.
- **2 Oca 03:50 TSİ ölçümü (yükleme oturumundan):** mantar (F9) 1 saatte 817, 6 beğeni; çiçek (F9) 30 saatte ~1.000'de durdu; tost (F10) 7 saatte 0; yumurta (F8) 25 saatte 3. İlk dağıtımı alan: F9 2/2, F8 0/2, F10 0/2 (örnek küçük). F9'un ~1.000'i aşıp büyüdüğü henüz görülmedi. Kuyruk sırası değişmedi: kurabiye (F8) arada kalıyor, yoksa 3 F9 art arda gelir. Yeni üretimden önce mantarın 11 saatlik ölçümüne bak.
- **2 Oca 13:51 TSİ ölçümü (yükleme oturumundan):** mantar (F9) 11 saatte 1.043 (1. saatte 817), çiçek (F9) 41 saatte 1.014: F9 ilk dağıtımı alıyor ama ~1.000'de duruyor. Tost 17 saatte 0, yumurta 35 saatte 3, kitap 71, klavye 14. Çiçek ve mantarın izlenme yüzdesi 1-3 gün içinde Analytics'e gelir; gelince F9'un süresi ve açılışı ona göre gözden geçirilecek.
- Sıra: F8 → F10 → F9 → F8 ... Her gece bu sıradaki 2 video. Numaralar 3d-40–48 DOLU; yeni üretim 3d-49'den başlar (sıra F10, sonra F9). Şablon kod: `klavye_tik.py`, `kitap_sarmal.py`, `cicek_katman.py` (nesne, kamera ve hareket değişir; yalnız renk değiştirmek YASAK).
- **DURDU, üretilmez ve kuyruğa konmaz:** kaç köşe/kaç tane, %0-100 (yumuşaklık, akışkanlık), sığacak mı, hangisi kazanır, şarkıyı bil, dolma, F5a zinciri, sorulu eski hipnotikler. Bitmiş olanlar "yedek"; stok bitse de yayınlanmaz.
- "hipnotik en fazla 4 videoda 1" kuralı ESKİ sorulu hipnotik videolar içindi; bu üç yeni format etiketi ona girmez. "hipnotik" etiketi artık kullanılmaz.
- Ortak zorunluluklar 15:00 bölümündeki gibi: yazı YOK, `--imza-yok`, ilk karede hareket, kodda döngü assert'i, parlaklık ≥0,50, her temasa eşzamanlı ses. Paketleme: KALITE §15.
- Eleme: bir formatın 2 videosu da 48 saatte <2.000 → o format durur, `nis_tara.py` ile ≥1 M alan yeni bir formatla değiştirilir. Tutan: 48 saatte ≥10.000 → üretimin yarısı o format.
- Kuyrukta "hazirlaniyor" = render sürüyor; dosya push edilince "bekliyor" ya da "zamanlandi" olur.
- Kanal açıklaması ve anahtar kelimeleri 30 Ara'da "sonsuz 3D döngü" kimliğine çevrildi.

