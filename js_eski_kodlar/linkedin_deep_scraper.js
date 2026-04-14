/**
 * LinkedIn GÜVENLİ (BAN KORUMALI) Derin Profil Çekici - V4 (IFRAME ŞOK DALGASI)
 * Pop-up veya Fetch engellerini aşmak için profilleri "Hayalet Ekran" olarak
 * tamamen senin aktif, açık pencerende okur.
 */

function createDeepScraperUI() {
    if (document.getElementById('deep-scraper-ui')) return;

    const uiBox = document.createElement('div');
    uiBox.id = 'deep-scraper-ui';
    uiBox.style.cssText = "position: fixed; bottom: 20px; right: 20px; width: 350px; background: #1e1e1e; color: #fff; border-radius: 10px; padding: 20px; z-index: 100000; font-family: sans-serif; box-shadow: 0 10px 30px rgba(0,0,0,0.5);";

    const title = document.createElement('h3');
    title.innerText = 'LinkedIn Derin Tarayıcı V4';
    title.style.cssText = "margin: 0 0 10px 0; color: #0a66c2;";
    uiBox.appendChild(title);

    const desc = document.createElement('p');
    desc.innerText = 'İlk aramadan indirdiğin CSV\'deki "Profil_URL" sütununu kopyala ve buraya yapıştır.';
    desc.style.cssText = "font-size: 12px; margin-bottom: 10px; color: #ccc;";
    uiBox.appendChild(desc);

    const textArea = document.createElement('textarea');
    textArea.id = 'scraper-urls';
    textArea.rows = 6;
    textArea.placeholder = "https://www.linkedin.com/in/ozan-ornek/\nhttps://www.linkedin.com/in/ayse-ornek/";
    textArea.style.cssText = "width: 100%; box-sizing: border-box; background: #333; color: #fff; border: 1px solid #555; padding: 8px; font-size: 11px; margin-bottom: 10px;";
    uiBox.appendChild(textArea);

    const limitDiv = document.createElement('div');
    limitDiv.style.cssText = "font-size: 11px; background: #333; padding: 8px; border-radius: 5px; margin-bottom: 15px;";
    
    const limitLabel = document.createElement('label');
    limitLabel.innerText = "Limit (Örn: İlk 20 kişiyi tara): ";
    limitDiv.appendChild(limitLabel);

    const limitInput = document.createElement('input');
    limitInput.type = "number";
    limitInput.id = 'scraper-limit';
    limitInput.value = "20";
    limitInput.style.cssText = "width: 50px; background: #222; color: #fff; border: 1px solid #555; text-align: center; margin-left: 5px;";
    limitDiv.appendChild(limitInput);
    uiBox.appendChild(limitDiv);

    const btn = document.createElement('button');
    btn.id = 'scraper-start';
    btn.innerText = 'TARAMAYI BAŞLAT';
    btn.style.cssText = "width: 100%; padding: 10px; background: #0a66c2; color: white; border: none; font-weight: bold; cursor: pointer; border-radius: 5px;";
    uiBox.appendChild(btn);

    const statusP = document.createElement('p');
    statusP.id = 'scraper-status';
    statusP.style.cssText = "font-size: 12px; margin-top: 10px; color: #ffeb3b; text-align: center; font-weight: bold;";
    uiBox.appendChild(statusP);

    document.body.appendChild(uiBox);
    btn.addEventListener('click', startDeepScraping);
}

const wait = (ms) => new Promise(resolve => setTimeout(resolve, ms));

async function startDeepScraping() {
    const urlText = document.getElementById('scraper-urls').value;
    let urls = [...new Set(urlText.split('\n').map(u => u.trim()).filter(u => u.includes('linkedin.com/in/')))];
    
    const limit = parseInt(document.getElementById('scraper-limit').value) || 20;
    urls = urls.slice(0, limit); 

    if (urls.length === 0) {
        alert("Lütfen geçerli profil URL'leri yapıştırın.");
        return;
    }

    const statusEl = document.getElementById('scraper-status');
    const startBtn = document.getElementById('scraper-start');
    startBtn.disabled = true;
    startBtn.style.background = "#555";

async function startDeepScraping() {
    const urlText = document.getElementById('scraper-urls').value;
    let urls = [...new Set(urlText.split('\n').map(u => u.trim()).filter(u => u.includes('linkedin.com/in/')))];

    const limit = parseInt(document.getElementById('scraper-limit').value) || 20;
    urls = urls.slice(0, limit);

    if (urls.length === 0) {
        alert("Lütfen geçerli profil URL'leri yapıştırın.");
        return;
    }

    const statusEl = document.getElementById('scraper-status');
    const startBtn = document.getElementById('scraper-start');
    startBtn.disabled = true;
    startBtn.style.background = "#555";

    let results = [];
    statusEl.innerText = "KUSURSUZ POPUP MODU. (Pop-up engeline izin verdiğinden emin ol!)";

    for (let i = 0; i < urls.length; i++) {
        const url = urls[i];
        statusEl.innerText = `Okunuyor: ${i + 1} / ${urls.length}\n${url.split('?')[0]}`;
        let profileData = { Profil_URL: url };
        let newWin = null;

        try {
            // Sürekli yüzlerce sekme açmamak için tek bir sekme ismi kullanıyoruz:
            newWin = window.open(url, "LinkedInDeepScraperTarget");

            if (!newWin) {
                statusEl.innerText = "HATA: Chrome Pop-up'ı engelledi! Adres çubuğundaki çarpıya tıklayıp izin verin.";
                startBtn.disabled = false;
                startBtn.style.background = "#0a66c2";
                return;
            }

            // Önce sekmenin yüklenmesini zorlamak için sekme odaklama (Opsiyonel ama iyi niyetli)
            newWin.focus();

            let doc = newWin.document;
            let waitLimit = 0;

            // --- 1. SİHİRLİ BEKLEME (H1 GELENE KADAR) ---
            // Eski V2'deki gibi kör 6 saniye beklemek yerine, sayfanın iskeletinin dolmasını bekliyoruz.
            while (waitLimit < 15) {
                doc = newWin.document;
                if (doc && doc.querySelector('h1')) {
                    break;
                }
                await wait(1000);
                waitLimit++;
                statusEl.innerText = `Sayfa iskeletinin yüklenmesi bekleniyor... ${waitLimit}/15`;
            }

            if (!doc || !doc.querySelector('h1')) {
                profileData.Durum = "Boş (Sayfa Yüklenmedi veya H1 Bulunamadı)";
                newWin.close();
                results.push(profileData);
                continue;
            }

            profileData.Sayfa_Basligi = doc.title;

            // --- 2. LAZY LOAD (TEMBEL YÜKLEME) CANAVARI ---
            // Sayfanın en aşağısındaki sertifikalar vb. sadece aşağı inildikçe yüklenir.
            // Eski kod sadece tek bir "scrollTo" yapıyordu ve ıskalıyordu. 
            // Şimdi santim santim tarayacağız.
            statusEl.innerText = `Profil açıldı! Modüller yüklenmesi için sayfa taranıyor...`;
            for (let step = 0; step < 8; step++) {
                if (newWin.closed) break;
                // scrollBy mekaniktir, body yapısından bağımsız olarak pencereyi 600px aşağı iteler.
                newWin.scrollBy(0, 600);
                await wait(1200); // Elemanların ağdan inmesi için bekle
            }

            // --- 3. VERİ ÇIKARMA (2026 AGNOSTİK) ---
            const h1 = doc.querySelector('h1');
            const topCard = h1 ? h1.closest('section.artdeco-card') || h1.closest('section') || h1.parentElement?.parentElement : null;
            profileData.Raw_TopCard = topCard ? topCard.innerText.trim() : "";

            const extractSection = (id, keywords) => {
                let anchor = doc.querySelector(`#${id}`);
                if (!anchor) {
                    const h2s = Array.from(doc.querySelectorAll('h2, .pvs-header__title span[aria-hidden="true"]'));
                    const foundH2 = h2s.find(node => keywords.some(k => node.innerText.toLowerCase().includes(k.toLowerCase())));
                    if (foundH2) anchor = foundH2;
                }
                if (anchor) {
                    const card = anchor.closest('section.artdeco-card') || anchor.closest('.pvs-list__outer-container') || anchor.closest('section') || anchor.parentElement?.parentElement;
                    return card ? card.innerText.trim() : "";
                }
                return "";
            };

            profileData.Raw_About = extractSection('about', ['about', 'hakkında', 'özet']);
            profileData.Raw_Experience = extractSection('experience', ['experience', 'deneyim']);
            profileData.Raw_Education = extractSection('education', ['education', 'eğitim']);
            profileData.Raw_Licenses = extractSection('licenses_and_certifications', ['licenses', 'sertifikalar', 'certifications', 'lisans']);
            profileData.Raw_Skills = extractSection('skills', ['skills', 'yetenekler']);

            if (!profileData.Raw_Experience && !profileData.Raw_Education && !profileData.Raw_About && !profileData.Raw_Skills) {
                profileData.Durum = "Eksik (Sayfa tam kazınamadı)";
            } else {
                profileData.Durum = "Kusursuz (Eksiksiz Çekildi)";
            }

        } catch (err) {
            console.error("Popup Error:", err);
            profileData.Durum = "Hata (Okunamadan kapatıldı)";
        } finally {
            if (newWin && !newWin.closed) {
                newWin.close();
            }
        }

        results.push(profileData);
        console.log(`Tamamlandı (${i+1}/${urls.length}):`, url);

        if (i < urls.length - 1) {
            const safeGap = Math.random() * 5000 + 8000;
            statusEl.innerText = `Anti-Ban molası: ${Math.floor(safeGap/1000)} sn bekleniyor...`;
            await wait(safeGap);
        }
    }

    statusEl.innerText = "İşlem Tamam! JSON indiriliyor...";

    const blob = new Blob([JSON.stringify(results, null, 2)], { type: 'application/json' });
    const blobUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.setAttribute("href", blobUrl);
    link.setAttribute("download", "linkedin_tam_derin_veri_FINAL.json");
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    startBtn.disabled = false;
    startBtn.style.background = "#0a66c2";
    statusEl.innerText = `ZAFER! ${results.length} profil JSON'a çıkarıldı.`;
}

createDeepScraperUI();
