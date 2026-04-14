# LinkedIn Gelişmiş Arama Sonucu Çekici (Scraper)

Bu dokümantasyon, LinkedIn arama sonuçları sayfasından otomatik olarak kişi verilerini (İsim, Unvan, Konum, Profil Linki) çekerek Excel (CSV) dosyasına kaydeden JavaScript aracının nasıl çalıştığını ve kullanırken nelere dikkat edilmesi gerektiğini detaylandırır.

## 🚀 Nasıl Kullanılır?

1. Chrome'da arama sonuçlarının olduğu LinkedIn sekmesini açın.
   * Örnek: Arama kutusuna tıklayıp Enter'a basın -> **Kişiler** -> **Tüm Filtreler** -> Konum: Berlin, Okul: Koç Üniversitesi -> Sonuçları Göster.
2. Sonuçlar ilk sayfadayken klavyenizden **F12** tuşuna basarak Geliştirici Araçları'nı açın (Veya sağ tıklayıp İncele deyin).
3. Açılan yan/alt pencereden **Console (Konsol)** sekmesine geçin.
4. Kaydedilen `linkedin_scraper.js` dosyasının içindeki kodun tümünü kopyalayıp Console ekranındaki boş satıra yapıştırın ve **Enter**'a basın.
5. İşlem bitene kadar sekmeyi **KAPATMAYIN**. Sayfa kendi kendine aşağı kayacak, diğer sayfalara geçecek ve en son sayfada bir `CSV` dosyası indirecektir.

---

## ⚙️ Sistem Nasıl Çalışır? (Agnostik Yaklaşım)

Eski nesil veri çekme (scraping) araçları, LinkedIn'in HTML yapısındaki spesifik div/class isimlerini (örn: `li.reusable-search__result-container`) arar. LinkedIn sürekli tasarım güncellemesi ve A/B testi yaptığı için bu araçlar hızla bozulur. Bizim kodumuz sınıf isimlerine bağımlı değildir; **"Agnostik" (kalıplardan bağımsız ve davranışsal)** çalışır:

1. **Bağlantı Odaklı Tespit:** Bütün HTML kutularını taramak yerine, sayfadaki tüm `<a>` (bağlantı) etiketlerini seçer.
2. **Profil Tespiti:** Bir hiperlinkin içinde `/in/` (LinkedIn profil URL formatı) geçiyorsa, bunun bir profil linki olduğunu anlar. İçinde fotoğraf (`img`) barındıran linkleri eleyerek sadece *isim yazan* metin linklerine odaklanır. Bu sayede kişinin ismine ve profil linkine kesin olarak ulaşır.
3. **Yukarı Doğru Tırmanma (DOM Traversal):** Bir ismin linkini bulduğunda sayfada HTML yapısında geriye (yukarı) doğru tırmanır (`linkNode.closest()`). Linkin dahil olduğu kutuyu (kişi kartını) bir bütün olarak saptar.
4. **Tahmin Yürütme:** O kutunun içindeki alt başlıklardan (Subtitle) Unvan ve Konum bilgilerini tahmin ederek çıkarır.
5. **Otomatik Dil Desteği:** Sayfa Türkçe de olsa İngilizce de olsa "Sonraki/Next" butonunu metin ve "aria-label" (Görme engelli standartları) üzerinden bulur.

---

## ⚠️ Nelere Dikkat Edilmesi Gereklidir (Kritik Dinamikler)

Sistemi kullanırken ve bot korumasına takılmamak için aşağıdaki sınırlandırmaları mutlaka göz önünde bulundurun:

### 1. Sayfanın Göz Önünde (Focus) Kalması
Tarayıcı sekmesi tamamen arka planda veya küçültülmüş durumda kaldığında Chrome performans tasarrufu için JavaScript'i yavaşlatabilir veya durdurabilir. Mümkün olduğunca işlem bitene kadar LinkedIn sekmesini açık tutun veya ayrı bir çift ekranda bekletin.

### 2. Bot Koruması ve Esnek Bekleme Süreleri
LinkedIn, saniyede 10 sayfa atlayan birinin insan olmadığını anlar. Kodun içinde `await wait(Math.random() * 2000 + 3500);` mantığı mevcuttur. Kod her sayfayı geçişte arka planda elementleri yüklemek için yavaşça aşağı kayar, butonlara tıklarken ise **3.5 ile 5.5 saniye arası RASTGELE** bir bekleme yapar. Bu durum tamamen insan taklidi içindir. Süreleri kesinlikle hızlandırmaya çalışmayın.

### 3. Ücretsiz Hesap Limitleri (Commercial Use Limit)
Arama yaparken arka planda eğer çok fazla şirket veya kişi limitlerini zorlarsanız, ücretsiz veya standart LinkedIn hesaplarına "Ticari Kullanım Sınırına Ulaştınız" blokesi konur (Her ayin 1'inde yenilenir). Bu olduğunda arama sonuçlarının 3. kişiden sonrası bulanıklaşır. Kod çalışmaya devam etse bile isimleri "LinkedIn Üyesi" (Gizli Profil) olarak okuyacağı için dosyaya kaydetmez. Scripti büyük kitlelerde kullanmak için bir Premium/Sales Navigator hesabı avantajlı olacaktır.

### 4. 100 Sayfa / 1000 Kişi Katı Sınırı
LinkedIn aramalarında sol üstte "Eşleşen 4.500 kişi var" yazsa bile, LinkedIn dünyanın en pahalı Premium paketini de alsanız arama listelemesinde **en fazla 100 sayfa (1000 kişi)** gösterir. Sizi 101. sayfaya geçirmez. Bu nedenle çok geniş bir arama yerine (Örn: Avrupa'daki Mezunlar), aramalarınızı spesifik alt dallara bölmelisiniz (Örn: İngiltere Mezunları ayrı, Almanya ayrı).

### 5. Excel ve Türkçe Karakter (UTF-8 BOM)
Çıkarılan CSV dosyası Excel'de bozulmasın diye özel olarak BOM (`\uFEFF`) ile işaretlenmiştir. Bilgisayarına indirdiğin excel tablosu standart bir Windows Excel'inde çoğunlukla kusursuz sütunlarla açılır. Nadiren bilgisayarın bölgesel virgül ayarlarından dolayı düz bir metin gibi açılırsa; Excel içinden **Veri -> Metni Sütunlara Dönüştür (Data -> Text to Columns) -> Sınırlandırılmış -> Virgül** yaparak veriyi mükemmel tablo görünümüne döndürebilirsin.
