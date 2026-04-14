# LinkedIn Ban Korumalı (Hibrit) Derin Filtreleme Ekosistemi

Bu sistemin en temel felsefesi: **Yüzde 100 Güvenlik.** Otomasyon araçları ve Python kütüphaneleri (Selenium gibi) doğrudan LinkedIn'e bağlandıklarında şifrenizi girmeniz veya cookie kullanmanızı isterler; bu en yüksek banlanma riskini barındıran durumdur. 

Senin istediğin *"Asla banlanmamalı, hem güncel hem geçmiş şirketine / eğitimine baksın"* mantığı için **Tarayıcı (Console) + Python (Post-process) Hibrit Modeli** inşa ettik.

### 🧬 Mimari İlerleme (Adım Adım Çalışma Mantığı)

Burada iki fazlı bir sistem kurgulanmıştır:

#### Faz 1: Keşif (Toplama) Aşaması
*   **Filtreler:** Arama motorunda her zaman kullandığın o *"Koç University"* ve *"Berlin"* (veya sektör vb.) sınırlandırmalarını önce tarayıcı arayüzünden manuel yapıyorsun.
*   **Aksiyon:** Önceki dosyamız olan `linkedin_scraper.js` yi F12 konsoluna yapıştırırsın.
*   **Sonuç:** İçinde `Profil_URL` lerin olduğu genel bir Excel liste (`linkedin_arama_sonuclari.csv`) çıkar.

#### Faz 2: Derin Kazı (Deep Scrape) Aşaması
Python'a sayfaları bot gibi gezdirmiyoruz. Sayfaları o an zaten oturum açık ve tamamen güvenli olduğun Chrome sekmen geziyor!
1. LinkedIn'de herhangi bir yerde F12(Konsol) açın.
2. Bu klasördeki **`linkedin_deep_scraper.js`** isimli yeni kodu çalıştırın.
3. Sağ altta senin için Mavi bir panel (UI Ekranı) fırlayacaktır!
4. Faz 1'deki profil url'lerinin bir kısmını (Örn: İlk 30 tanesini) o kutuya yapıştırıp başlat diyorsun.
5. Kod, insan gibi bir profil sekmesi açar -> Bekler -> Sayfayı aşağı okur (Yetenekler ve Eğitim Yüklensin diye) -> Verilerin metnini çalar -> Sekmeyi Kapatır -> Ve en önemlisi **10-15 SANİYE RASTGELE BEKLER** (Bot yakalanma sisteminin kalbi burasıdır). 
6. Sonunda sana `linkedin_ham_derin_veri.json` adında bir dosya indirir.

#### Faz 3: Temizlik ve Filtreleme (Python Aşaması)
Scriptlerin HTML'lerden çaldığı metin yığınları düzensizdir. Şablonlarda Class isimleri aramadığı için "Agnostik" çalmıştır (Geçmiş ve Güncel şirketler birbirine karışıktır, ki bu harikadır! Çünkü satır veya dizin değişikliğinde patlamaz).
1. Eklediğim **`json_to_excel_processor.py`** dosyasını çalıştırırsın.
2. Bu kod JSON'u alır, başlıkları atar ve geriye tek bir döküm verir: **`Temizlenmis_Derin_Profiller.xlsx`**
3. **Nasıl Filtreleyeceğiz (Geçmiş Şirketler vs.)**: Excel'de "Tüm Deneyim (Şu an & Geçmiş)" Excel kolonu vardır. "Apple" ismini arıyorsan excel'de bu kolona filtre atıp *İçerir: Apple* yaparsın. Hem şu andaki güncel şirketi Apple olan, hem de geçmiş hayatında bir kere Apple'da bulunmuş kişi hemen karşına saf halde (ban sorunu dahi olmadan) listelenmiş olur.

---

### ⚠️ ÇOK KRİTİK GÜVENLİK KURALLARI (Kesinlikle Oku)

1. **LinkedIn'de 1 Günlük İnsan Limiti:** Kesin kez sayılara dikkat edin! Bir insan günde maksimum 50-80 arası kişiyi tek tek açıp okur. Python olsa ban yer, burada kendi Chrome'un okuduğu için sistem "şüpheli davranış" uyarısı verir. Bu yüzden, Mavi Paneldeki **"Limit: 20"** olayını günde maksimum 1-2 kere yapın. (Yüzlerce url yapıştırıp 1 saatte çekmeyi sakın denemeyin).
2. **Sekmelerin Kapanıp Açılması Eğilimi:** Eğer tarayıcınız "Pop-up pencereleri engellendi" ibaresi verirse adres çubuğunun sağ üstünden "Her zaman izin ver" demelisiniz. 
3. **Hibrit'te Sabır:** Bu bir otomasyon botu değildir. Profil profilleri sizin adınıza açan bir "İyi niyetli Asistandır". İşlemin sürmesine izin verin. Gündüz 30 kişi, Akşam 30 kişi çekmek yıllık planda en sağlıklı veri madenciliğidir.
4. Python tarafındaki Scripti geliştirmek veya "Sadece Apple yazanları süzüp yeni excelle versin" demek oldukça kolaydır (Script içinde buna değindim). İlk verileri json olarak indirdikten sonra pandas üzerinden her türlü yapıyı güvenle süzeriz.
