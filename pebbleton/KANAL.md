# Pebbleton: İngilizce 3D çizgi film Shorts kanalı

> Referans: "segmentzerostories" tarzı (kodla üretilmiş kil görünümlü 3D kasaba + kısa komik hikâyeler).
> Onların dünyasını, karakterlerini ya da şakalarını **kopyalamıyoruz**: kendi kasabamız, kendi kadromuz, kendi esprimiz var.
> Kanal dili: **İngilizce** (küresel kitle, Türkçe Shorts'a göre 5–10 kat daha yüksek gelir).

---

## 1. Fikir tek cümlede

**Pebbleton: 312 nüfuslu, tek trafik lambalı, minicik bir kil kasaba. Her Short, bu kasabada yaşanan saçma bir küçük-kasaba krizini 30 saniyede anlatır ve beklenmedik bir son cümleyle biter.**

Neden tutar?
- **Tekrar eden karakterler = abone sebebi.** İnsanlar tek bir videoya değil, *Nana Pearl'ün bir sonraki macerasına* abone olur. Referans kanalda bu eksik (her video bağımsız), bizim avantajımız bu.
- **Dil bariyeri düşük.** Görsel komedi + büyük altyazı. Sesi kapalı izleyen de anlar.
- **Kodla üretim:** Sahne, karakter, ışık ve kamera Python + Blender ile kuruluyor. Yeni bölüm = yeni animasyon anahtarları + yeni senaryo. Kasaba ve karakterler hazır.
- **"İnauthentic content" politikasına takılmaz:** Her bölümün senaryosu ve şakası özgün. Aynı şablonu metin değiştirip basmıyoruz.

---

## 2. Kanal kimliği

| | |
|---|---|
| **Ad** | Pebbleton |
| **Kullanıcı adı** | `@pebbleton` → alınmışsa `@pebbletontown`, `@pebbleton3d`, `@welcometopebbleton` |
| **Slogan** | *Population 312. One traffic light. Zero chill.* |
| **Görsel dil** | Pastel kil/oyuncak görünüm, yumuşak güneş, büyük kafalı tombul karakterler |
| **Altyazı stili** | Beyaz + sarı vurgu, kalın siyah kontur (Inter ExtraBold), alt üçte birlik bölümde |

**Kanal açıklaması (İngilizce, YouTube'a bu yapıştırılır):**

```
Welcome to Pebbleton. Population 312. One traffic light. Zero chill.

Tiny clay town, very big problems. New episode every day:
Nana Pearl breaks the rules, Mayor Pudding makes it worse,
and Sir Reginald (the pigeon) is quietly in charge of everything.

Every scene is built and animated from code. No stock footage, no templates.
```

Türkçesi: *"Pebbleton'a hoş geldiniz. Nüfus 312. Tek trafik lambası. Sıfır sakinlik. Minicik kil kasaba, kocaman dertler. Her gün yeni bölüm: Nana Pearl kuralları çiğner, Başkan Pudding işleri daha da kötüleştirir, Sir Reginald (güvercin) sessizce her şeyi yönetir. Her sahne koddan kurulup canlandırılır."*

---

## 3. Kadro (hepsi `sahne.py` içinde hazır)

| Karakter | Kim? | Espri motoru | Kod |
|---|---|---|---|
| **Nana Pearl** (87) | Mor hırka, beyaz topuz, kocaman gözlük, kırmızı akülü scooter, sepetinde hep bir baget | Her kurala uymaz ve **her zaman kazanır.** Hiç konuşmaz, sadece kameraya bakar. | `nana_pearl()` |
| **Mayor Pudding** | Ufak tefek, dev silindir şapka | Her soruna yeni bir "çözüm" bulur, her çözüm işi daha da kötü yapar | `kasabali(..., sapka="silindir")` |
| **Sir Reginald** | Lambanın tepesinde oturan güvercin | **Her bölümde bir yerde saklıdır** ("Find Reginald" yorum oyunu). Kasabanın gerçek patronu. | `guvercin()` |
| **Gus** | Kasketli otobüs/kamyonet şoförü | Herkesin felaketine ilk o yakalanır | `kasabali(..., sapka="kasket")` |
| **Dot** | Turkuaz hırkalı, dedikoducu komşu | Olayı kasabaya yayan kişi, hep fısıldar | `kasabali(...)` |

**Bölüm kalıbı (her Short, 25–35 sn):**
1. **0–2 sn KANCA:** Olayı tek cümleyle ver. ("Pebbleton got its first traffic light.")
2. **2–20 sn TIRMANMA:** 2–3 vuruş; her vuruşta durum biraz daha saçmalaşır.
3. **20–28 sn TERS KÖŞE:** Beklenmedik çözüm. Genelde Nana ya da Reginald.
4. **28–30 sn KAPANIŞ CÜMLESİ:** Hep aynı formül: *"Pebbleton has had zero ___ since 2026."* Bu bir imza olur, insanlar bekler.
5. Son kare ilk kareye benzer, böylece video **döngü** yapar (tekrar izlenme sinyali).

---

## 4. İlk 3 bölümün senaryosu

> **Güncelleme:** Kanal artık fantastik + bilimkurgu bir **dizi** olarak ilerliyor. Sezon 1'in 10 bölümlük senaryosu, dünya kuralları ve görsel dil için **`DIZI.md`**'ye bak. Aşağıdaki komedi senaryoları yedek / ara bölüm havuzu olarak duruyor.

### Bölüm 1: "The Traffic Light" (30 sn) · *prototipi render edildi: ilk 8 sn*

| Sn | Görüntü | Altyazı (anlatıcı) |
|---|---|---|
| 0–2.6 | Kavşak, kamera içeri kayar, lamba yeşil | **Pebbleton got its FIRST TRAFFIC LIGHT.** |
| 2.7–4.4 | Sarı → kırmızı, mavi araba fren yapıp durur | **Everyone obeyed it.** |
| 4.5–6.3 | Nana scooter'la kırmızıda geçer, durup kameraya bakar, araba korna çalar | **Except NANA PEARL.** |
| 6.4–8 | Nana sağdan çıkar, Reginald başıyla izler | **She's 87. RED IS A SUGGESTION.** |
| 8–13 | Mayor Pudding merdivenle lambanın altına ikinci, dev bir lamba takar | **So the Mayor installed a SECOND LIGHT. Just for her.** |
| 13–18 | Nana yine gelir. Dev lamba kırmızı yanar, üstünde "PLEASE, NANA" yazar. Nana **durur.** Kasabalılar alkışlar | **And for the first time… SHE STOPPED.** |
| 18–25 | Nana scooter'dan iner, direğe yürür, kırmızı ampulü söküp sepetine, bagetin yanına koyar ve gider | **She just needed a NEW BULB for her kitchen.** |
| 25–30 | Lamba artık sadece yeşil-sarı yanıyor. Reginald başını sallar. Açılış karesi | **Pebbleton has had ZERO red lights since 2026.** |

**Başlık:** `Nana Pearl vs The Town's First Traffic Light 🚦`
**Açıklama:** `Pebbleton installed one traffic light. Nana Pearl had other plans. Where's Sir Reginald? 👀 #shorts #animation #funny`

### Bölüm 2: "The Speed Camera" (30 sn)

| Sn | Görüntü | Altyazı |
|---|---|---|
| 0–3 | Mayor Pudding kurdeleyle bir hız kamerasını açar | **The Mayor bought a SPEED CAMERA to fix the town budget.** |
| 3–8 | Kamera bekler. Bir salyangoz geçer. Nana 6 km/sa ile geçer. Kamera uyur (Z z z) | **Problem: nothing in Pebbleton goes over 6 km/h.** |
| 8–14 | Mayor açılış törenine geç kalmış, koşarak kameranın önünden geçer. FLAŞ! | **The first ticket went to… THE MAYOR.** |
| 14–21 | Reginald 40 km/sa ile alçaktan uçar. FLAŞ! Ceza zarfı güvercinin önüne düşer | **The second went to SIR REGINALD.** |
| 21–27 | Reginald zarfın içine bir avuç ekmek kırıntısı koyar. Mayor kasaya koyar | **He paid. In BREADCRUMBS.** |
| 27–30 | Belediye kasası dolusu kırıntı, etrafında güvercinler | **Pebbleton's budget is now 100% BREADCRUMBS.** |

**Başlık:** `The Mayor Bought A Speed Camera. Big Mistake. 📸`

### Bölüm 3: "The Self-Checkout" (30 sn)

| Sn | Görüntü | Altyazı |
|---|---|---|
| 0–3 | Kasabanın tek dükkânına yeni kasa makinesi geliyor | **Pebbleton's only shop got a SELF-CHECKOUT.** |
| 3–9 | Nana bageti okutur. Ekran: "UNEXPECTED ITEM IN BAGGING AREA" | **Nana had ONE baguette.** |
| 9–13 | Kamera poşete iner: içinde Sir Reginald | **The unexpected item was REGINALD.** |
| 13–20 | Ekran: "PLEASE WAIT FOR ASSISTANCE." Nana bekler. Hızlandırılmış zaman: gün/gece, kar yağar, Gus çorba getirir | **So she waited. And waited.** |
| 20–27 | 4. gün: Mayor Pudding gelir, makineye bakar, kafasını kaşır ve... **kendisi de sıraya girer** | **Day 4: the Mayor came to help. He's now IN THE QUEUE.** |
| 27–30 | Reginald gagasıyla ekrana dokunur: "THANK YOU FOR SHOPPING." | **Pebbleton has had ZERO cashiers since 2026.** |

**Başlık:** `Nana Pearl vs Self-Checkout (Day 4) 🛒`

**Sonraki bölüm fikirleri (havuz):** Kasabaya ilk Wi-Fi gelir (şifre Nana'da) · Belediye başkanlığı seçimi (rakip: Reginald) · Kasabanın tek otobüsü 3 gün gecikir · Kasaba festivali havai fişeği yanlış yöne gider · İlk drone kargo (Reginald onu kendi bölgesi sanar) · Nana'nın scooter'ına "hız sınırlayıcı" takılır · Kasaba yarışması "en güzel bahçe".

---

## 5. Üretim hattı (bu klasördeki kod)

```
pebbleton/
  sahne.py        kasaba, evler, ağaçlar, trafik lambası, araba, Nana, Reginald, kasabalılar, ışık, kamera
  bolum_01.py     Bölüm 1 animasyonu (her bölüm kendi dosyası: bolum_02.py ...)
  bolum_01.json   altyazılar + başlık
  montaj.py       kareler -> 1080x1920 MP4 + altyazı + koddan sentezlenmiş ses (müzik, korna, fren, scooter)
```

```bash
pip install bpy                                   # Blender 5.3 Python modülü
# 1) hızlı kontrol: çeyrek çözünürlük, birkaç kare (saniyeler sürer)
python3 pebbleton/bolum_01.py --cikti cikti/p01t --carpan 0.25 --ornek 8 --kareler 1,120,165
# 2) tam render: 540x960, 24 örnek, Cycles CPU (4 çekirdekte ~1 saat / 8 sn; GPU'lu bilgisayarda birkaç dakika)
python3 pebbleton/bolum_01.py --cikti cikti/p01
# 3) montaj: 1080x1920 + altyazı + ses
python3 pebbleton/montaj.py cikti/p01 pebbleton/bolum_01.json --video videolar/pebbleton-01-acilis.mp4
# Blender'da açıp elle düzenlemek için:
python3 pebbleton/bolum_01.py --blend cikti/p01.blend --render-yok
```

**Yeni bölüm nasıl eklenir:** `bolum_01.py`'yi kopyala → `kur()` içinde karakterleri yerleştir ve `S.anahtar(...)` ile hareketleri yaz → `ses_olaylari()`'na sesleri ekle → yeni bir `bolum_XX.json` dosyasına altyazıları yaz. Kasaba ve karakter kütüphanesi ortak.

### Seslendirme (önerilen sonraki adım)
Şu an altyazı + müzik + efekt var, anlatıcı sesi yok. Shorts'ta anlatıcı sesi izlenme süresini belirgin artırır. Seçenekler:
1. **Kendi sesin** (en iyisi: özgünlük + YPP için en güvenli). Deadpan, sakin, İngiliz belgesel anlatıcısı tonu. Telefonla, dolap içinde kaydedilir.
2. **Yapay zekâ sesi** (ElevenLabs / HeyGen TTS). Tek bir sabit "Pebbleton anlatıcısı" sesi seçilir. API anahtarı gerekir.

---

## 6. Gerçekçi beklenti ve gelir

| | |
|---|---|
| Para kazanma şartı | **1.000 abone + son 90 günde 10 milyon Shorts izlenmesi** |
| Shorts reklam geliri (İngilizce kitle) | 1.000 izlenme ≈ **0,05–0,15 $**. Referans kanal: 3,96 milyon izlenme ≈ 584 €, 45 videonun toplamı ≈ 85 € |
| Sonuç | Reklam geliri **bonus**. Asıl gelir: karakterler tutarsa **sponsorluk**, **ürün** (Nana Pearl çıkartma/kupa) ve **"How I make it" içeriği** (referans kanalın yaptığı gibi şablon/kurs satışı) |

**Yayın ritmi:** İlk 30 gün haftada 4–5 bölüm. Her gün aynı saatte, ABD kitlesi için **TSİ 20:00–22:00**. 30 günün sonunda en çok izlenen 3 bölümün formülünü çoğaltırız.

**Ölçüm (her bölümden 48 saat sonra):** Kaydırıp geçmeyen izleyici oranı ("Viewed vs swiped away") **%70+** ve ortalama izlenme yüzdesi **%90+** (döngü sayesinde %100'ü geçebilir) hedeflenir. Altındaysa ilk 2 saniyelik kanca değişir.

---

## 7. Kanal kurulumu: yapılacaklar (senin işin, ~30 dk)

1. YouTube → profil → **Kanal oluştur** (aynı Google hesabının altında "Marka hesabı" olarak açabilirsin).
2. Ad: **Pebbleton**. Kullanıcı adı: yukarıdaki listeden boş olanı seç (youtube.com/@pebbleton adresine bakarak dene).
3. Açıklamayı yukarıdan yapıştır. Ülke: hedef kitle için ayar fark etmez, kendi ülkeni seçebilirsin.
4. Ayarlar → Kanal → **Gelişmiş: "Çocuklara yönelik değil"** seç. Çizgi film olsa da kitle genel; "çocuklara yönelik" seçmek yorumları ve öneriyi kapatır.
5. Telefon doğrulaması: Ayarlar → Kanal → Uygunluk.
6. Profil resmi ve banner: Nana Pearl'ün yakın plan render'ını bir sonraki adımda üretebilirim.
