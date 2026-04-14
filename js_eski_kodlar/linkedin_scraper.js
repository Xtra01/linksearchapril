/**
 * LinkedIn Gelişmiş Kişi Toplama Aracı
 * Bu dosya, LinkedIn arama sonuçları sayfasındaki kişileri
 * sınıf (class) isimlerinden bağımsız agnostik bir yaklaşımla çeker.
 * 
 * KULLANIM:
 * 1. LinkedIn'de aramanızı yapın (örn: Kişiler -> Tüm Filtreler -> Koç Üniversitesi + Berlin).
 * 2. Sonuçlar ilk sayfadayken F12'ye basarak Geliştirici Konsolunu (Console) açın.
 * 3. Bu kodun tamamını konsola yapıştırıp Enter'a basın.
 * 4. Kod bitene kadar (CSV inene kadar) sekmeyi kapatmayın.
 */

async function scrapeLinkedInSmarter() {
    console.log("Zeki Scraping başladı... Sayfa yavaşça kaydırılıyor...");
    let allData = [];
    let hasNextPage = true;

    // Rastgele bekleme fonksiyonu (insan gibi davranmak için bot algılamasını önler)
    const wait = (ms) => new Promise(resolve => setTimeout(resolve, ms));

    // Kapsamlı ve daha yavaş kaydırma (Elemanların kesin yüklenmesi için)
    async function scrollDown() {
        let scrolls = 0;
        while (scrolls < 8) {
            window.scrollBy(0, window.innerHeight * 0.7); // Ekranın %70'i kadar aşağı in
            await wait(800);
            scrolls++;
        }
        window.scrollTo(0, document.body.scrollHeight);
        await wait(1500); // Son elemanların yüklenmesi için ekstra bekle
    }

    while (hasNextPage) {
        await scrollDown();

        // 1. ADIM: Sınıf isimlerine (Class) bağlı kalmadan '/in/' barındıran tüm linkleri bul
        const profileLinks = Array.from(document.querySelectorAll('a')).filter(a =>
            a.href.includes('linkedin.com/in/') &&
            a.innerText.trim().length > 2 &&
            !a.innerText.includes("LinkedIn Üyesi") && // Gizli profilleri atla
            !a.innerText.includes("LinkedIn Member") &&
            !a.querySelector('img') && // Resimli linkleri değil, direkt isim yazan metin linklerini al
            !a.querySelector('.presence-entity__image')
        );

        let foundOnThisPage = 0;
        let uniqueProfiles = new Set();

        profileLinks.forEach(linkNode => {
            try {
                // Soru işaretinden sonraki gereksiz parametreleri atalım
                const profileUrl = linkNode.href.split('?')[0];
                const name = linkNode.innerText.split('\n')[0].trim();

                // Sayfada birden fazla aynı link olabiliyor, sadece ilkini al
                if (uniqueProfiles.has(profileUrl)) return;
                uniqueProfiles.add(profileUrl);

                // Bu linkin ait olduğu ana kutuyu (kartı) bulmaya çalış
                const card = linkNode.closest('li') || linkNode.closest('div.mb1') || linkNode.parentElement.parentElement.parentElement;

                let title = "";
                let location = "";

                if (card) {
                    // LinkedIn Unvanlar için genelde primary-subtitle kullanır ama yoksa düz metin içinden çekmeyi dener
                    const titleNode = card.querySelector('.entity-result__primary-subtitle') || card.querySelector('.t-14.t-black');
                    const locationNode = card.querySelector('.entity-result__secondary-subtitle') || card.querySelector('.t-14.t-black--light');

                    if (titleNode) title = titleNode.innerText.trim();
                    if (locationNode) location = locationNode.innerText.trim();
                }

                allData.push({ İsim: name, Unvan: title, Konum: location, Profil_URL: profileUrl });
                foundOnThisPage++;

            } catch (e) {
                console.error("Kart detaylarını çekerken minik hata:", e);
            }
        });

        console.log(`Bu sayfada ${foundOnThisPage} kişi bulundu. Genel Toplam: ${allData.length}`);

        // 2. ADIM: Her türlü senaryo için 'Sonraki' butonunu zorlu arama
        const nextButton =
            document.querySelector('button[aria-label="Next"]') ||
            document.querySelector('button[aria-label="Sonraki"]') ||
            document.querySelector('.artdeco-pagination__button--next') ||
            Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Sonraki') || b.innerText.includes('Next'));

        const isDisabled = nextButton && (nextButton.disabled || nextButton.classList.contains('artdeco-button--disabled'));

        if (nextButton && !isDisabled) {
            console.log("Sıradaki sayfaya geçiliyor...");
            nextButton.click();
            await wait(Math.random() * 2000 + 3500); // Rastgele 3.5 - 5.5 sn bekle (Bot korumasına karşı hayati öneme sahip)
        } else {
            console.log("Son sayfaya geldik veya buton bulunamadı. İşlem bitiriliyor.");
            hasNextPage = false;
        }
    }

    if (allData.length > 0) {
        console.log("Bitti! CSV Dosyası indiriliyor...");
        downloadCSV(allData);
    } else {
        console.log("Hiç kişi bulamadım. Lütfen doğru arama sayfasında olduğundan emin ol.");
    }
}

function downloadCSV(dataArray) {
    const headers = ["İsim", "Unvan", "Konum", "Profil_URL"];
    const csvRows = [];
    csvRows.push(headers.join(','));

    for (const row of dataArray) {
        const values = headers.map(header => {
            const escaped = ('' + row[header]).replace(/"/g, '""');
            return `"${escaped}"`;
        });
        csvRows.push(values.join(','));
    }

    const csvString = csvRows.join('\n');
    // Excel ile doğrudan Türkçe uyumlu (BOM'lu UTF-8)
    const blob = new Blob(['\uFEFF' + csvString], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");
    link.setAttribute("href", url);
    link.setAttribute("download", "linkedin_arama_sonuclari.csv");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

scrapeLinkedInSmarter();
