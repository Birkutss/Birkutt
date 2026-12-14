# Pixel Drop büyüme planı (14 Aralık 2026)

## 1. Şu anki veri

| Video | Yaş | İzlenme | Beğeni | Not |
|---|---|---|---|---|
| Will the ball hit the only gap? 🎯 | 5,5 sa | 2.513 | 12 | |
| | 26,5 sa | 40.709 | 140 | 2. dağıtım dalgası |
| | 49 sa | 40.539 | 140 | **Durdu.** Hafif düşüş = YouTube'un geçersiz izlenme temizliği (normal) |
| 646 cubes react to one bouncing ball 🌀 | 1 sa | 176 | 1 | Henüz test grubunda |

Kanal: 9 abone. İzlenme → abone dönüşümü ≈ %0,02 (40 bin izlenmede 9 abone).

**İkinci video düşük mü?** Henüz bilinmez. Shorts önce küçük bir test grubuna gösterilir, izlemeye devam
oranı iyiyse saatler sonra daha büyük gruplara açılır. İlk video 5,5. saatte 2.513'teydi ve 40 bine
26. saatte sıçradı; ilk saatini ölçmedik. Karar için 24. saat beklenir. 24 saatte 5 binin altında kalırsa
formül (12 sn, koyu, sorusuz başlık) zayıf demektir.

**Asıl önemli bulgu:** İlk video 40 binde durdu. Bu nişte tek bir video birkaç gün yaşar; kanal büyümesi
videoların **sayısından ve isabet oranından** gelir. Günde 1 video bu yüzden yavaş kalıyor.

## 2. Para kazanma eşikleri ve gerçekçi gelir

| Eşik | Şart | Ne açılır |
|---|---|---|
| YPP alt seviye | 500 abone + 90 günde 3M Shorts izlenme | Süper Teşekkür, kanal üyeliği (reklam yok) |
| YPP tam | **1.000 abone + 90 günde 10M Shorts izlenme** | Shorts reklam payı |

- 10M / 90 gün = **günde ~111 bin izlenme**. Şu an en iyi günde ~40 bin.
- Darboğaz abone: %0,02 dönüşümle 1.000 abone için ~5M izlenme gerekir. Dönüşümü artırmak şart.
- Shorts reklam geliri bu nişte düşük: tahminen 1.000 izlenme başına 0,02–0,06 $ (10M ≈ 200–600 $). Kesin
  değil; kitlenin ABD payı arttıkça yükselir.
- **Daha hızlı ve büyük gelir uzun videodan gelir:** "1 hour of satisfying 3D loops" tarzı rahatlama/uyku
  videolarında 1.000 izlenme başına tahminen 1–4 $. Shorts'larımızı birleştirerek ek maliyetsiz üretilir.

## 3. Plan

### A. Yayın sıklığı: günde 2 Short
| Slot | TSİ | Kime denk gelir |
|---|---|---|
| 1 | **16:47** | Hindistan/Pakistan akşamı (19:17 / 18:47) |
| 2 | **02:47** | ABD akşamı (Doğu 18:47, Batı 15:47) |

Günde 3+ önerilmez: üretim kalitesi düşer ve aynı kalıbın seri basılması "tekrarlayan içerik" sayılıp
para kazanma başvurusunu reddettirebilir. 2 slotun performansını 1 hafta karşılaştırıp kazananı ağırlıklandırırız.

### B. İçerik formülü (veriye göre)
- **Her video soru/gerilim başlığıyla:** "Will X fit?", "Can you name this song?", "Which one wins?"
- 6–8 sn, ilk karede hareket ve açık merak (`montaj.py --baslangic`).
- Dönüşümlü 4 format, her biri yeni sahne:
  1. **Sığacak mı?** (boşluk, jöle) - ilk video bu formatta 40 bin aldı
  2. **Şarkıyı bil** (nota çalan sahneler: merdiven, ksilofon, damla) - yorum üretir
  3. **Hangisi kazanır?** (bilye yarışı, renk yarışı) - bu nişin en çok izlenen formatı, izleyici seçim yapıp tekrar izler
  4. **Hipnotik döngü** (dalga, halka) - kontrol grubu
- **Seri isimleri:** "Will it fit? #3", "Name the song #2". Seri, abone olma sebebi verir.

### C. Abone dönüşümü
- Her Short'ta Studio'dan **"İlgili video"** alanına en çok izlenen videoyu bağla (izleyiciyi kanala taşır).
- Sabitlenen yorumlar soru sorar (otomatik yazılıyor, sabitleme sende).
- Kanal sayfasında "Will it fit?" ve "Name the song" **oynatma listeleri**.
- Otomatik yorum turları: günde 2 (11:37, 22:37 TSİ). Hızlı cevap = daha çok yorum = daha fazla dağıtım.

### D. Uzun video (asıl gelir kapısı)
- 10 Short birikince: **"10 minutes of satisfying 3D loops to relax"** (yatay 16:9 veya dikey kaplama).
- Ardından haftalık **1 saatlik** "Satisfying 3D loops for sleep / study" derlemesi.
- Uzun video izlenme saatleri YPP'nin ikinci yoluna (4.000 saat) da sayılır ve abone dönüşümü Shorts'tan çok daha yüksektir.

### E. Çapraz paylaşım (ücretsiz erişim)
- Aynı videolar Instagram Reels ve TikTok'a. Doğrudan gelir küçük, ama kitle ve marka büyür,
  YouTube'a abone taşır. Hesaplar açılınca vidIQ/Zapier ile otomatikleştirilebilir.

## 4. Ölçüm (her hafta)

| Ölçü | Hedef |
|---|---|
| İzlemeye devam oranı | ≥ %70 |
| Video başına 24 saat izlenme | ≥ 20 bin |
| Abone / 1.000 izlenme | ≥ 0,5 (şu an 0,2) |
| Günlük toplam izlenme | 4. haftada ≥ 111 bin |

## 5. Üretim kapasitesi

Her yeni sahne: tasarım + önizleme ~1 saat, render 20–40 dk (bu sunucuda, CPU). Günde 2 video için
stokta her zaman 3–4 hazır video tutulur. Şu an stok: 2 (Spiral Merdiven, Jöle Küpler).

## 6. Uygulama durumu (14 Ara 2026, 18:00 TSİ)

- [x] Yayın kuyruğu (`kuyruk.json`) + otomatik yükleme 16:47 / 02:47 TSİ
- [x] 4 oynatma listesi açıldı, mevcut videolar eklendi
- [x] "Which one wins?" serisinin ilk videosu: Bilye Yarışı (`bilye_yarisi.py`)
- [x] Günlük üretim turu 12:07 TSİ (stok < 4 ise yeni sahne)
- [x] Yorum cevapları 11:37 / 22:37 TSİ
- [ ] Instagram / TikTok: vidIQ'da bağlı hesap yok. Hesaplar açılıp vidIQ'ya bağlanınca otomatik çapraz paylaşım eklenecek.
- [ ] Elle (API desteklemiyor): kanal yorumunu sabitleme, Shorts "İlgili video" alanı
- [ ] 10 Short sonrası yatay derleme videosu
