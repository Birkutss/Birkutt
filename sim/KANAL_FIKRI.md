# Kanal fikri: BALL LEAGUE (kodla üretilen, her gün yeni sonuçlu simülasyon ligi)

> Yöntem: `youtube-agent:yt-viral` (her videonun **kendi kanalının medyanına göre katı**), YouTube'dan herkese açık
> listeler (yt-dlp), 16 Aralık 2026. Üretim: `sim/ball_battle.py` (Python + numpy + PIL + ffmpeg, GPU gerekmez).

---

## 1. Veri ne diyor?

### Niş taraması (YouTube araması, kodla üretilebilir 12 niş)
- **3D boyut karşılaştırma** ve **"ülke misket yarışı"**: büyük rakamlar var ama büyük kanalların çoğunun **Shorts sekmesi yok**. Bu nişler uzun videoda yaşıyor.
- **Zıplayan top / fizik simülasyonu**: Shorts filtresiyle 40 videonun **medyanı 1,28 milyon** izlenme, 21 farklı kanal. Kodla üretilebilen ve Shorts'ta gerçekten yaşayan niş bu.
- **Bilgi testi, veri karşılaştırma, matematik görselleri**: aramada izlenme medyanı birkaç yüzü geçmedi.

### Kanallar (her birinin son 15 Short'u)

| Kanal | Abone | Medyan izlenme | Ritim | Yorum / 1.000 izlenme |
|---|---|---|---|---|
| GreyHaT Sim | **14.200** | **166.823** | 15 video / 50 gün | 0,01 |
| bouncyball | 307.000 | 57.209 | 15 video / 22 gün | 0,10 |
| Satisfying Shapes | 346.000 | 41.582 | Mayıs 2025'ten beri yükleme yok | 0,50 |
| Music Bouncing Ball | 136.000 | 12.559 | her gün | 0,64 |
| Bouncing Circles | 156.000 | 6.856 | 3 ayda 12 video | 0,07 |

**En önemli bulgu:** 14 bin aboneli GreyHaT Sim, 300 bin aboneli kanallardan **3 kat daha fazla** medyan izlenme alıyor. Bu nişte abone sayısı değil, **mekanik** kazanıyor. Yeni bir kanal hâlâ girebilir.

### Kendi medyanını en çok aşan 5 video

| Kat | İzlenme | Kanal | Başlık | Formül |
|---|---|---|---|---|
| **12,7x** | 2,12 M | GreyHaT Sim | Bouncing Emoji Balls **Multiply & Merge** in a Spiral! | Sınıflandırılamadı |
| **11,3x** | 647 B | bouncyball | **Guess the meme?** | Sınıflandırılamadı |
| **11,0x** | 628 B | bouncyball | **Which song** is the bouncing balls playing? | Sınıflandırılamadı |
| 5,2x | 874 B | GreyHaT Sim | Bouncing Emoji Balls **Multiply** in a Spiral Under Gravity | Sınıflandırılamadı |
| 4,7x | 58 B | Music Bouncing Ball | **Will the Ball Multiply?** | Soru |

*(Formül sütunu yalnızca başlığın yapısına dair bir yargı. Videonun neden tuttuğunu kanıtlamaz.)*

**Hepsinin ortak yapısı:** İzleyiciye **cevaplayacağı bir soru** veriliyor ("hangi şarkı?", "hangi mem?", "çoğalacak mı?") ve sayı ya da gerilim **büyüyor** (çoğalma, birleşme). Sıradan "top zıplıyor" videoları (Bouncing Circles, medyan 6.856) sönüyor.

**Fırsat:** Bu nişte yorum oranı çok düşük (1.000 izlenmede 0,01–0,64 yorum). İzleyici seyrediyor ama konuşmuyor. İzleyiciyi **kendi kimliğiyle** oyuna sokan bir format yorum yazdırır, yorum da öneriyi büyütür.

---

## 2. Fikir: BALL LEAGUE

**Tek cümle:** Her gün yeni bir top savaşı. Takımlar izleyicinin kendisi: **doğum ayı, burç, ülke, isminin baş harfi**. Son top kazanır, kazanan **lig tablosuna** puan yazar.

| Bileşen | Neden |
|---|---|
| **Kimlik takımı** ("Comment your birth month") | Her izleyicinin bir tarafı var. Yorum yazdırır ve videoyu sonuna kadar izletir. |
| **Soru + büyüyen gerilim** ("12 LEFT … 2 LEFT") | Verideki 11–13x videoların ortak yapısı. |
| **Telifsiz melodi** (her sekme bir nota, Ode to Joy gibi kamu malı eserler) | bouncyball'un "Which song?" formatı 11x yaptı. Haftada bir "Guess the song" bölümü. |
| **Lig tablosu** (devamlılık) | Tek seferlik video değil, sürekli bir hikâye: *"Day 14: APRIL takes the lead"*. İzleyici kendi ayını takip etmek için abone olur. Uzun bir senaryo gerekmeden dizi bağlılığı yaratır. |
| **Kodla sonsuz üretim** | Her tohum yeni bir maç demek. Tohum araması, gerilimli maçları otomatik seçiyor (120 tohumdan 36'sı uygun çıktı). |

**Kanal adı önerisi:** **Ball League** (`@ballleague`, alınmışsa `@theballleague`, `@ballleaguesim`)

### Haftalık takvim (tekrar eden içerik politikasına takılmamak için her gün farklı mekanik)

| Gün | Bölüm | Mekanik |
|---|---|---|
| Pzt | Birth Month Battle | Boşluktan kaçan elenir *(prototip hazır)* |
| Sal | Zodiac Battle | Aynı mekanik, burçlar *(kodda hazır: `--takim burc`)* |
| Çar | Country Battle | Bayrak renkli toplar, 16 ülke |
| Per | Guess The Song | Sekmeler tanınmış, telifsiz bir melodi çalar. Cevap sonda. |
| Cum | Multiply & Merge | Her sekme bir kopya doğurur, aynı takımdan iki top birleşip büyür *(GreyHaT'in 12,7x mekaniği)* |
| Cmt | Rematch | Yorumlardan seçilen istek: "FEB vs OCT rövanş" |
| Paz | **League Table** | Haftanın puan durumu, bir sonraki haftanın favorisi |

---

## 3. Riskler (dürüstçe)
- **Doymuş niş:** Aramada çok sayıda sıfır izlenmeli küçük kanal var. Sıradan top videosu tutmuyor, fark yaratmak şart (kimlik, lig, mekanik).
- **Düşük gelir:** "Satisfying" içerikte reklam geliri düşük. Gelir için büyük izlenme hacmi gerekir.
- **Tekrar eden içerik politikası:** Aynı şablonu her gün basmak tehlikeli. Haftalık mekanik rotasyonu ve lig anlatısı bu yüzden var.
- **Sınırlı veri:** YouTube bazı istekleri bot kontrolüyle engelledi. Analiz 5 kanal ve 72 videoya dayanıyor, kesin değil. Asıl kanıt ilk 10 videonun rakamları olacak.

## 4. Test planı
10 gün, günde 1 video (render bu bilgisayarda ~4 dk/video). 48 saat sonra bakılacak rakamlar:
**kaydırmadan izleme oranı ≥ %75**, **ortalama izlenme ≥ %90** (döngü sayesinde %100 üstü mümkün), **1.000 izlenmede yorum ≥ 1** (nişin 2 katı).
Hangi gün formatı kazanırsa haftada ona daha fazla yer verilir.

---

## 5. İlk video: kopyala, yapıştır

```
Başlık:   Birth Month Battle: Which Month Survives? 🏆
Açıklama: 12 birth months. 1 ring. Last ball inside wins.
          Comment your birth month and see if it survives!
          Every day a new battle. The league table updates every Sunday.
          #shorts #simulation #satisfying #birthmonth
Sabit yorum: Your month got knocked out? Comment REMATCH + your month 👇 Most requested rematch plays Saturday.
Video:    videolar/sim-birth-month-battle.mp4 (seed 40, winner: APR)
```
