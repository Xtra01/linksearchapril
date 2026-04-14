import asyncio
import os
import json
import urllib.parse
import random
from dotenv import load_dotenv
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async

# --- GÜVENLİK VE YAPILANDIRMA ---
BASE_DIR = r"e:\Programming\linkedin_checker_april"
load_dotenv(os.path.join(BASE_DIR, ".env"))

PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_stealth_results.json")

async def human_delay(min_s=3, max_s=8):
    """İnsan davranışını taklit eder."""
    await asyncio.sleep(random.uniform(min_s, max_s))

async def human_scroll(page):
    """Doğal görünen parçalı kaydırma."""
    for _ in range(random.randint(2, 4)):
        amount = random.randint(400, 900)
        await page.evaluate(f"window.scrollBy(0, {amount})")
        await human_delay(2, 4)

async def run_secure_search():
    async with async_playwright() as p:
        print("🛡️ Playwright Stealth Aktif Ediliyor (Güvenlik Öncelikli)...")
        
        # Mevcut Chrome profilini kullanarak ban riskini minimize etme
        # Bu yöntem LinkedIn'in 'Sherlock' sistemini atlatmak için en iyisidir.
        context = await p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False, # LinkedIn ban yememek için GÖRÜNÜR pencere şart!
            args=[
                "--disable-blink-features=AutomationControlled", # Otomasyon bayrağını sil
                "--start-maximized",
                "--no-sandbox"
            ],
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        page = await context.new_page()
        
        # 🛡️ STEALTH AKTİF ET (Parmak izini gizler)
        # Not: stealth_async fonksiyonuna direkt page nesnesini gönderiyoruz.
        await stealth_async(page)
        
        # LinkedIn Arama Sorgusu: Koç University + Germany
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
        
        try:
            print(f"🔍 LinkedIn Arama Sayfası Yükleniyor...")
            await page.goto(query_url)
            await human_delay(8, 12) # Sayfanın doğal yüklenmesi için bekleyelim
            
            # Eğer login ekranı gelirse durdur (Asıl hesabı korumak için)
            if "login" in page.url:
                print("⚠️ Oturum kapalı görünüyor. Lütfen tarayıcıda manuel giriş yapın veya profili kontrol edin.")
                await asyncio.sleep(60) # Kullanıcıya müdahale süresi
            
            # Lazy loading için yavaş kaydır
            await human_scroll(page)
            
            all_people = []
            
            # Kartları tespit et (Geniş seçici yelpazesi)
            containers = await page.query_selector_all(".reusable-search__result-container, .entity-result")
            
            print(f"📊 Sayfada {len(containers)} profesyonel tespit edildi. İşleniyor...")

            for res in containers:
                try:
                    # İsim Çıkarımı
                    name_elem = await res.query_selector("span[aria-hidden='true']")
                    name = (await name_elem.inner_text()).strip() if name_elem else "N/A"
                    
                    # Headline (Ünvan)
                    headline_elem = await res.query_selector(".entity-result__primary-subtitle")
                    headline = (await headline_elem.inner_text()).strip() if headline_elem else "N/A"
                    
                    # Location (Konum)
                    location_elem = await res.query_selector(".entity-result__secondary-subtitle")
                    location = (await location_elem.inner_text()).strip() if location_elem else "N/A"
                    
                    # URL (Profil Linki)
                    url_elem = await res.query_selector("a.app-aware-link")
                    url = (await url_elem.get_attribute("href")).split("?")[0] if url_elem else "N/A"

                    if name != "N/A" and "LinkedIn Member" not in name:
                        all_people.append({
                            "Name": name,
                            "Headline": headline,
                            "Location": location,
                            "URL": url
                        })
                except Exception as inner_e:
                    continue

            # Raporlama
            print(f"\n✅ Sonuç: {len(all_people)} kişi listelendi.")
            for i, p in enumerate(all_people, 1):
                print(f"{i}. {p['Name']} | {p['Headline']} | {p['Location']}")

            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(all_people, f, ensure_ascii=False, indent=4)
            
            print(f"\n📂 Sonuçlar kaydedildi: {OUTPUT_FILE}")

        except Exception as e:
            print(f"❌ Kritik Hata: {e}")
        
        finally:
            print("\n🛡️ Güvenlik için tarayıcıyı kapatmadım. Terminali durdurana kadar açık kalacaktır.")

if __name__ == "__main__":
    asyncio.run(run_secure_search())
