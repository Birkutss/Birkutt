# Pixel Drop Kalite Standardı (v4, 21 Aralık 2026; niş kıyaslaması eklendi)

Bu dosya her yeni videonun geçmesi gereken çıtadır. Üretim turu (zamanlanmış görev) bu listeyi uygular.
Kurallar kanalın kendi verisinden çıkarıldı (YouTube Analytics API, 13–14 Ara verisi; analiz verisi 2–3 gün geriden gelir).

## 1. Veriden çıkan bulgular

| Bulgu | Kanıt | Sonuç |
|---|---|---|
| İzleyici, sonuç gösterildikten sonraki **ölü sürede** kaydırıp gidiyor | İki farklı videoda (Boşluk, Şarkı) izlenme oranı döngünün %89→%90 noktasında birden düşüyor (Boşluk 1,48→1,19; Şarkı 1,62→1,43). İkisinde de o anda sahne "bitmiş", yeni olay yok. | Sonuç/doruk döngünün **son %15'ine** konur; sonuçtan sonra en fazla ~1 sn kutlama, sonra hemen sıradaki tur başlar. Döngünün hiçbir anında 1 sn'den uzun olaysız boşluk olmaz. |
| Kalanlar videoyu **2–2,6 kez** izliyor | Döngü başında izlenme oranı 2,54 (Boşluk) ve 2,62 (Şarkı); ortalama izlenme yüzdesi %182–184 | Kusursuz döngü en güçlü silahımız; ek yeri asla belli olmamalı (ilk kare = son kare kontrolü zorunlu). |
| Görüntülemelerin yalnız **%29–37'si "engaged"** (kaydırılmadan izlenen) | Boşluk 15.268/40.836, Şarkı 760/2.613, Dalga 291/1.106 | İlk 0,5 sn belirleyici: ilk karede hareket + ekranda soru. |
| Trafik **%96 Shorts akışı**, %2,2 arama | Shorts 43.116, YT arama 983 | Başlık önce akışta merak, sonra arama kelimesi (ör. "marble race", "name the song"). |
| **Abone dönüşümü çok düşük** | Boşluk: 40.836 izlenmede 12 abone (%0,03) | Marka hatırlanırlığı: videoda `@pixeldrop.3d` imzası, numaralı seri adı, sabitlenmiş yorum. |
| Dağılım **ikili**: bir video ya ilk gün 20–40 bin alıyor ya 1–7 binde kalıyor | 19 Ara: 10 Short'un 3'ü 26–41 bin, 7'si 0,9–11,5 bin. Patlayan videolar izlenmelerinin %95+'ını ilk 24 saatte, %96 Shorts akışından alıyor; sonra durur. | Sonucu ilk saatlerdeki engaged oranı belirliyor. Her videoya en güçlü açılış; zayıf video için "yeniden yükleme" yok (tekrarlayan içerik riski), bir sonraki videoyu güçlendiririz. |
| **Engaged oranı patlayanlarda daha yüksek** | Boşluk %37,7, Bilye %36,2, Halka %35,9 vs Jöle %30,6, Dalga %26,8 (10–16 Ara, Analytics) | İlk saniye kuralı sıkılaştırıldı (bölüm 3, kural 7). |
| **Aynı formatın arka arkaya tekrarı** düşük | Bilye (yarış) 26,8 bin; sonra Huni (yarış) 3,8 bin, Zig-Zag (yarış) 1,1 bin/6 sa | Aynı format art arda 2 günden fazla çıkmaz; formatlar dönüşümlü (yarış → şarkı → sığacak mı → hipnotik). |
| **Sonuç anı izleyiciyi kaybettiriyor** (21 Ara) | Döngünün %87–90'ında izlenme oranı: Boşluk (hit) 1,72→1,22 (−%29), Zig-Zag yarışı (düz) 1,31→0,67 (−%49). Soru çözülünce izleyici kaydırıyor, tekrar izlemiyor. | Ana formatta **çözülen soru yok**: döngü sonsuz merak (boşluk hiç kapanmaz, kule hiç bitmez). Yarış/şarkıda sonuç anı doğrudan yeni tura akar. |
| **Nişin tavanı formata göre 100 kat farklı** (21 Ara) | Son 30 günün "satisfying 3D loop" Short'ları (48 video): sorusuz, yoğun nesneli döngülerin medyanı ~0,9 M, en iyisi 40,8 M (80 tuğla, "son boşluk hiç kapanmıyor"). Soru/yarış formatı: renk yarışları 5–50 bin, şarkı+yarış kanalı 11–17 bin; yalnızca ülke/marka rakipliği olanlar 0,3–0,5 M. | Üretim ağırlığı sorusuz, yoğun "sonsuz döngü"lere kayar (bölüm 10). Bizim en büyük hitimiz (Boşluk, 40,8 bin) da bu türdendi. |
| **Kazananlar ne yapıyor** (21 Ara) | Nesne sayısı yüksek (80–432 parça), parlak/şeker/cam malzeme, doygun renk, 9–18 sn; başlık görüntüyü anlatıp paradoks ekliyor ("81 Spots but Only 80 Bricks", "Smaller or Deeper?"); aynı fikrin anlamlı varyantlarını seri yapıyorlar (80 → 120 tuğla → 81 nokta). | Bölüm 2, 7 ve 10'a kural olarak eklendi. |
| Ses seviyesi videodan videoya **5 dB** oynuyordu | Ölçüm: Piyano -18,4, Zig-Zag -13,1, Boşluk -18,6 LUFS | Tüm videolar -14 LUFS'ye sabitlenir (YouTube hedefi). |

## 2. Görüntü standardı

- **v3 GPU profili (varsayılan, kullanıcının bilgisayarı, GTX 1660 Super):** `--carpan 1.0 --ornek 128`,
  yani tam **1080x1920** render (büyütme yok) ve 128 örnek + OIDN. Cihazı `blender3d/gpu_ayar.py` seçer
  (önce OptiX, sonra CUDA, yoksa CPU). Komut:
  `blender --background --python blender3d/<betik>.py -- --cikti cikti/<ad> --carpan 1.0 --ornek 128`.
  Bir karenin süresi 20 sn'yi geçerse önce `--ornek 96`'ya inilir; çarpan 1,0'ın altına inilmez.
  Cam, su ve metal içeren sahnelerde ışık sekmeleri (`max_bounces`) 6–8'e çıkarılabilir.
- Yedek CPU profili (bulut, GPU yoksa): Cycles CPU, **çarpan 0,75 (810x1440)** + lanczos ile 1080x1920, 20 örnek + OIDN gürültü giderme.
  0,5'e göre kenarlar belirgin şekilde daha net; süre 1,8 kat (kare başı ~15 sn, 240 kare ~1 saat).
- **Hareket bulanıklığı açık** (`use_motion_blur`, shutter 0,5): hızlı nesneler akıcı görünür.
- Renkler: AgX Punchy, doygun ana renkler, koyu ve sade arka plan (nesneler öne çıksın). Pastel/soluk sahne yok.
- Kadraj: bütün seçenekler (yarışan toplar, tuşlar, kuleler) her karede tamamen görünür. Üst %5 YouTube
  arama çubuğu, alt %20 başlık şeridi, sağ %12 düğmeler: önemli hareket bu bölgelere konmaz.
- Kamera: statik sahnelerde döngü periyodunda hafif salınım (sahne canlı dursun); yarışlarda okunabilirlik için sabit.
- Döngü: ilk kare = son kare; ölçek, konum ve renk keyframe'leri döngü modunda hesaplanır (betikte assert).

## 3. Zamanlama standardı (retention)

1. **0–0,5 sn:** hareket var ve soru ekranda (ör. top düşüyor, kapılar açılmak üzere).
2. **Gerilim:** sonuç belirsiz kalır; yarışlarda lider en az bir kez değişir.
3. **Doruk döngünün %80–95'inde:** kazanan, son nota, isabet.
4. **Sonuçtan sonra ≤1 sn:** kutlama (parlama, akor) ve hemen yeni tur: sıfırlama hareketli olmalı
   (küçülüp kaybolma, yeni nesnelerin belirmesi).
5. Döngü süresi içeriğe göre 6–9 sn; şarkıda döngü melodinin kendisi kadar (boş vuruş eklenmez).
6. **Sıfırlama görünmez olsun (18 Ara verisi):** Boşluk, Şarkı ve Bilye'nin üçünde de izleme oranı
   döngünün %89–90'ında tek karede ~%12 düşüyor: tam toplar kaybolup sahne "bitti" dediği an.
   Mümkünse sıfırlamayı sürekli bir hareketin içine göm (müzik kutusunda silindir hiç durmaz,
   yalnızca döner; yeni turun ilk hareketi sonuç parlaması sönmeden başlasın). "Kaybol-belir" son çare.
7. **İlk hareket ≤0,3 sn (19 Ara):** ilk kare durağan olmamalı. Kapı/başlangıç beklemesi olan sahnelerde
   `montaj.py --baslangic N` ile döngü, hareketin başlamasına ≤0,3 sn kalacak kareye kaydırılır
   (Eğri Rampa: kapı 0,45 sn'de açılıyordu, `--baslangic 10` ile ilk 0,15 sn'ye çekildi).

## 4. Ses standardı (montaj.py, otomatik)

- Her olay koddan sentezlenen sesle eşleşir (telif yok); olaysız an yok.
- **Dairesel stereo yankı** (1,4 sn, %22 ıslak): döngü sonundaki kuyruk başa sarılır, ek yeri duyulmaz.
- **-14 LUFS** ölçüp seviyeleme (ffmpeg ebur128) + yumuşak sınırlayıcı, tepe ≤ -1 dBFS.
- Kontrol: `ffmpeg -i video.mp4 -af ebur128=peak=true -f null -` → I: -14,0 LUFS (±0,5).
- Şarkıyı bil videolarında melodi temposu ORİJİNAL hızda olmalı (en az ~150 BPM hissi). Top Piyano'da izleyici "2x hızda doğru geliyor" yazdı: düşüş süresi tempoyu yavaşlattı. Çözüm: topları daha yüksek g ile ya da tuşa yakın noktadan düşür, notayı yavaşlatma.

## 5. Ekran yazısı ve marka

- Soru: büyük harf, en fazla 2 kısa satır, İngilizce, Inter Display Bold 78 px, yarı saydam kontur.
- `@pixeldrop.3d` imzası sorunun hemen üstünde, küçük (34 px) ve %72 opak (montaj.py varsayılanı).
- Yazı hareketi kapatmaz: montaj sonrası 4–6 kare çıkarılıp kontrol edilir.

## 6. Kodlama

- libx264 preset slow, **CRF 16**, high profile, yuv420p, 30 fps, AAC 192k, faststart.

## 7. Paketleme (ESKİ; yerini §15 aldı)

- Başlık (v4): görüntüyü somut anlatan kısa cümle + paradoks/merak (`200 Marbles, One Hole That Never Fills`) + 1 emoji + `#satisfying #shorts`; ≤70 karakter, seri numarası yok (D8). Soru formatlarında soru kalır ama nesne ve sayı içerir.
- Açıklama: soru + "Coded in Python, animated and rendered in Blender. Sound generated from code." + 6–8 hashtag.
- id/pt/es/vi yerel başlık ve açıklama (izleyicinin çoğu Endonezya, ABD, Filipinler, Brezilya, Hindistan, Vietnam, Meksika).
- Kanal yorumu: tahmin isteyen soru (cevabı vermez), kullanıcı tarafından sabitlenir.

## 8. Kontrol listesi (her video, yükleme öncesi)

- [ ] Önizleme kareleri yan yana: kadraj, okunurluk, çakışma yok, ipucu yok
- [ ] Doruk %80–95'te, sonrasında ≤1 sn, hiçbir yerde >1 sn ölü an yok
- [ ] İlk kare = son kare
- [ ] ffprobe: 1080x1920, süre, ses akışı var
- [ ] ebur128: -14 LUFS ±0,5, tepe ≤ -1 dBFS
- [ ] Yazı + imza hareketi kapatmıyor
- [ ] Raw URL 200

## 9. Açık deneyler (haftalık raporda ölçülür)

| # | Değişiklik (tek değişken) | Birincil metrik | Koruma metriği |
|---|---|---|---|
| D1 | Sonuç sonrası ölü süre ≤1 sn (Piyano 7 sn döngü, Zig-Zag yarışı döngüye yayıldı) | %85–100 aralığındaki izlenme oranı düşüşü (eski videolarda ~0,3) | Ortalama izlenme yüzdesi ≥ %150 |
| D2 | `@pixeldrop.3d` imzası | 1.000 izlenme başına kazanılan abone (şu an ~0,3) | Engaged view oranı düşmemeli |
| D3 | -14 LUFS + yankı | Beğeni oranı ve engaged view oranı | Ortalama izlenme yüzdesi |
| D4 | Öğleden sonra yayını 16:47 → **20:47 TSİ** (18 Ara'dan itibaren) | Yayından 24 saat sonraki izlenme (16:47 slotunun medyanı ~4,8 bin; 02:47 slotu ~19 bin) | Beğeni oranı |
| D5 | Görünmez sıfırlama (Müzik Kutusu: kesintisiz dönen silindir) vs kaybol-belir (Eğri Yarış) | %88–92 aralığındaki tek karelik düşüş | Ortalama izlenme yüzdesi |
| D6 | İlk hareket ≤0,3 sn (Eğri Rampa `--baslangic 10`) | Engaged view oranı (hedef ≥ %36) | Ortalama izlenme yüzdesi |
| D8 | Kısa başlık, seri numarası yok (20 Ara'dan itibaren; 3 hit de seri numarasız, ≤50 karakter soruydu) | Yayından 24 sa sonraki izlenme (seri numaralı 6 videonun medyanı ~1,2 bin) | Engaged view oranı |
| D9 | Sorusuz yoğun sonsuz döngü (bölüm 10 türü) vs soru formatları | Yayından 24 sa sonraki izlenme ve ortalama izlenme yüzdesi | Abone/1.000 izlenme |
| D10 | Ülke bayraklı yarış (izleyici ilk 5: ID, US, IN, PH, BR) vs renkli yarış | Yayından 24 sa sonraki izlenme | Yorum sayısı |
| D7 | Format dönüşümü: aynı format art arda en fazla 2 video | Yayından 24 sa sonraki izlenme | Yorum sayısı |

**Durum (21 Ara haftalık rapor):** D1 kabul · D5 kabul · D4 ret (slot farkı yok, 20:47 kalır) · D8 ret (etki yok, kısa başlık kuralı zararsız olduğu için kalır) · D2, D3, D6, D7 ayrıştırılamadı · D9, D10 bekliyor. Ayrıntı: KANAL_3D.md "Rapor: 21 Ara 2026 (haftalık analiz)".

## 10. Format ağırlığı ve sonsuz döngü kuralları (v4, 21 Ara)

- **Haftalık karışım (14 yayın):** 8 sorusuz yoğun sonsuz döngü (hipnotik v2), 3 "sığacak mı / boşluk", 2 şarkı veya yarış, 1 deney (D10 bayrak yarışı gibi).
- **Sonsuz döngü tasarımı:** sahne hiç "bitmez". Ya hedef asla tamamlanmaz (son boşluk açık kalır, kule her seferinde bir kat eksik), ya bitiş anı aynı karede yeni başlangıçtır (kamera içine düşer, parçalar geri birleşir). Sonuçtan sonra durgun kare 0 sn.
- **Yoğunluk:** ekranda en az 40 hareketli parça veya sürekli dolan/akan bir yüzey; ilk karede hareket. GPU profili bunu mümkün kılıyor (OptiX, 96–128 örnek).
- **Malzeme ve renk:** parlak plastik/şeker, cam, cilalı ahşap; doygun 3–5 renklik palet, koyu veya pastel düz arka plan; nesneler kadrajın %70'ini doldurur.
- **Süre:** 9–15 sn (hipnotik), soru formatı 8–10 sn.
- **Ses:** nesne başına kısa, temiz ASMR tıkı (ahşap/cam/plastik); melodi şart değil.
- **Varyant serisi serbest:** hit olan bir fikrin anlamlı varyantı (sayı, malzeme, geometri, kamera, ses değişir) yeni video sayılır; nişin liderleri de böyle çalışıyor. Yasak olan: aynı renderı ya da yalnızca renk değişmiş kopyayı yeniden yüklemek.

## 11. Tekrar izletme kuralları (v5, 22 Ara)

Kanıt: kalma oranı (engaged/views) hit'lerde ve son videolarda aynı (~%35); fark tekrar izlemede (hit'ler ort. izlenme %178–209, son 8 video %122–165). Sonuç anından sonra izleyici kayboluyor (§1). Zorunlu:

1. **Doruk sonda.** Hizalanma, sığma, sonuç gibi "doruk an" videonun son 0,3–0,6 sn'sine denk gelir; video doruktan hemen sonra kesilir ve döngü hareketle başa bağlanır. Doruktan sonra 0,5 sn'den uzun kalan sahne olmaz. Döngülü sahnede bu, render gerektirmez: videoyu doruk+0,2 sn noktasından döndürerek kes (Halkalar v2 örneği, `trim`+`concat`).
2. **Doruk kısa.** Doruk anı ≤0,5 sn sürer: izleyici "kaçırdım mı?" diye tekrar izler.
3. **İlk kare hareket içinde**, sonuç görünmez halde.
4. **Kanal yorumu tekrar izleme ister**: ilk izlemede cevaplanamayan soru (tam saniyeyi yakala, say, döngünün başladığı yeri bul). "Hangisini seçtin?" gibi tek izlemede biten sorular yerine.
5. **Ekran yazısı bir görev verir** ("Wait for…", "Count…", "Find the loop") ve görevin cevabı son saniyededir.
6. **Kontrol:** her video yüklemeden önce `python3 blender3d/dongu_kontrol.py videolar/X.mp4` geçer (dikiş SSIM ≥ ardışık kare min.; son 1 sn hareket ≥ genel ortalamanın %30'u, aksi uyarı).
7. Ölçüm: ort. izlenme % ≥ 170 hedef; 48 sa sonunda Analytics'ten video bazında kontrol edilir.

## 12. E5: yumuşaklık karşılaştırması kuralları (28 Ara)

1. Fizik `jole_fizik.py` ile hesaplanır; kimin nerede takıldığı elle yazılmaz, `denetle()` beklenen sırayı doğrular.
2. İçi dolu model şart: yalnız yüzey hesaplayan jöle buruşuk naylon gibi görünür (3d-34 ilk denemesi bu yüzden elendi).
3. 4–5 basamak, her basamak bir engel daha ileri; %75 "az kalsın" anı olur; yalnız son basamak başarır (doruk son 0,3–0,65 sn).
4. Yüzde rozeti jölenin renginde, durduğu anda yüzü kapatmaz. Süre 13–25 sn.
5. Karakter gözlü ve yüzü kameraya dönük; sahne yiyecek/oyuncak temalı ve her videoda farklı.
Not: numba yeni kapsayıcıda kurulu olmayabilir (`pip install numba`).

## 13. E4 değişken seçimi (28 Ara haftalık rapor)

1. Basamaklarda nesnenin şekli veya özelliği değişsin (köşe, diş, eğrilik, yelken boyu); yalnızca daha çok bilye/top ekleyen sahne son tercih.
   Dayanak zayıf (24 videoluk arama + kendi tek örneğimiz Kaç Köşe); E4'ün 4 videosu olgunlaşınca yeniden bakılır.
2. Deney durumu: D9 ret, E2 ölçülemedi (kapalı), T2 etki yok. Yeni hipnotik üretilmez; §10'daki haftalık karışım yerine KANAL_3D.md'deki en son "Format önceliği" geçerlidir.

## 14. Işık ve sade ekran (30 Ara 2026, 30 videomuz + 12 rakip videonun kareleri ölçüldü)

Orta bölge (yüksekliğin %18-80'i) ortalama parlaklığı, 0-1:

| | Medyan parlaklık | 10 bini geçen |
|---|---|---|
| Rakiplerin patlayanları (0,15-2,9 M) | 0,53 | |
| Bizim aydınlık videolar (≥ 0,45) | | 5/8, medyan izlenme ~19 bin |
| Bizim koyu videolar (< 0,45) | | 1/22, medyan izlenme ~1,4 bin |

Kesin kanıt değil: aydınlık videoların çoğu ilk haftada çıktı, format ve dönem de değişti (tırtıl aydınlık ama 1,1 bin; Kaç Köşe koyu ama 11,4 bin). Yine de rakiplerle aynı yönü gösteren en ucuz düzeltme.

1. **Parlaklık ≥ 0,45, hedef 0,52.** `montaj.py` bunu otomatik yapar (`isik.py`, `--isik`). Sahne yine de aydınlık kurulur: en fazla 1,6 gama kurtarır, simsiyah zemin kurtulmaz. Yeni sahnede koyu lacivert/siyah zemin YOK; açık, düz, az desenli zemin.
2. **Beyaz gerçekten beyaz görünür** (AgX Punchy beyazı 0,75-0,80'de grileştirir; montaj beyaz noktasını açar).
3. **Ekran yazısı en fazla 1 kısa satır**, hareketli nesnenin üstüne binmez. İlk hitlerin üçünde (40,8 / 34,1 / 26,8 bin) hiç yazı yoktu, rakiplerin çoğunda da soru yazısı yok; yalnız sayaç/ölçü var. **Deney T3:** 3d-40'tan itibaren iki videodan biri soru yazısız (sayaç veya ölçü kalabilir), `deney` alanına T3 yazılır.
4. **Arka plan sade:** kahraman nesne tek bakışta seçilir; petek/kapitone/desenli duvar kullanılmaz.
5. **Yükleme öncesi zorunlu:** `python3 blender3d/goruntu_kontrol.py videolar/x.mp4` GEÇTİ vermeli (bir kez `bash blender3d/araclar_kur.sh`: Netflix VMAF'ın bantlaşma ölçümü). UYARI satırı gözle bakılıp gerekçelenir (3d-39'daki kararma kameranın göze dalışı, bilinçli).

**GitHub taraması (30 Ara):** kuruldu ve kullanılıyor: Netflix/vmaf (CAMBI bantlaşma). Bakıldı, gerekmedi: EatTheFuture/camera_shakify (el kamerası sarsıntısı kusursuz döngüyü bozar), PySceneDetect (videolarımız tek plan), pyloudnorm / pedalboard / librosa (ffmpeg aynı işi yapıyor). Hazır "Shorts üretici" depoları (ShortGPT, autoshorts vb.) kullanılmaz: şablon içerik para kazanma kuralına takılır.

## 15. Paketleme v5 (30 Ara 2026; nişte ≥1 M alan 15 videonun üst verisinden)
**Ölçüm:** 15 videonun kategorisi 24 (6), 1 (5), 22 (3), 28 (1); etiketi olmayan 5 video da 1,6-10,6 M aldı; başlıkta hashtag 10'unda yok. Yani üst veri tek başına patlatmıyor; görevi videoyu doğru sınıflandırmak. Asıl kaldıraç ilk kare, döngü ve ses. Bizim arama trafiğimiz ihmal edilebilir (ifade başına ≤15 izlenme).
- **Başlık:** ne olduğunu anlatan kısa cümle, ≤70 karakter, 1-2 emoji, sonda ` #satisfying #shorts` (31 Ara'dan beri; bkz. KANAL_3D 31 Ara 13:55 notu; ≤70 sınırı hashtag hariç), soru zorunlu değil. Rakibin başlığı birebir alınmaz.
- **Açıklama:** 1) videoda olan biten, anahtar kelimeler doğal cümlede (nesne, bounce/click/spiral/layers, loop); 2) "Sound on 🔊" + sesin eşleştiği; 3) döngüyü arat ("Can you spot where the loop restarts?"); 4) "Original scene: coded in Python, animated in Blender."; 5) en fazla 5 hashtag: #satisfying #oddlysatisfying #asmr #3danimation #shorts.
- **Etiketler (toplam ≤480 karakter):** 4-5 sahneye özel + ortak 14 (kuyruktaki 3d-40 kaydından kopyala). YouTube otomatik tamamlamada aranan ifadeler: satisfying 3d loops, oddly satisfying 3d animation, satisfying loop, satisfying domino spiral, keyboard satisfying sound. Marka adı ve videoda olmayan şey etiketlenmez.
- **Yorum:** döngüyü ya da rengi soran tek kısa cümle. **Yerel dil:** id, pt, es, vi başlık + açıklama. Kategori 1, çocuklara özel değil.

**Not (30 Ara, denendi):** `defaultAudioLanguage: "zxx"` içeren snippet güncellemesi 400 `invalidVideoMetadata` döndü. Aynı metinler `part=localizations` ile tek başına 200 aldı. zxx'i API ile göndermeyin; yerelleştirmeyi yalnız `part=localizations` ile yazın.

## 16. Tam render'dan ÖNCE dikiş denetimi (31 Ara, zorunlu)

3d-41'in ilk render'ı (360 kare, ~4 saat) boşa gitti: koddaki döngü `assert`i konum ve ölçeğe baktı, dönmeye bakmadı;
çiçekler başa dönünce 30° atladı. Bundan sonra her döngülü sahnede tam render'dan önce:

1. `--onizleme --kareler 1,2,KARE+1` ile üç küçük kare al.
2. (KARE+1) ile 1 arasındaki ortalama piksel farkı, 1 ile 2 arasındaki farkın %20'sinden KÜÇÜK olmalı. Değilse render başlatma.
3. Koddaki döngü `assert`i konum, ölçek, DÖNME ve RENGİ birlikte karşılaştırmalı.
