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
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_detected_people.json")

async def human_delay(min_s=2, max_s=5):
    """İnsan beklemesini taklit eder."""
    await asyncio.sleep(random.uniform(min_s, max_s))

async def human_scroll(page):
    """Doğal görünen, parçalı kaydırma."""
    for _ in range(random.randint(3, 5)):
        scroll_amount = random.randint(300, 600)
        await page.evaluate(f"window.scrollBy(0, {scroll_amount})")
        await human_delay(1, 2)

async def run_secure_search():
    async with async_playwright() as p:
        print("🚀 Playwright Stealth Modu Başlatılıyor...")
        
        # Mevcut Chrome profilini kullanarak 'Login Wall'u aşma
        context = await p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False,  # LinkedIn ban yememek için GÖRÜNÜR mod şart
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ],
            viewport={"width": 1920, "height": 1080}
        )
        
        page = await context.new_page()
        
        # 🛡️ STEALTH AKTİF ET (Parmak izini gizler)
        await stealth_async(page)
        
        # Arama Sorgusu
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
        
        try:
            print(f"📡 LinkedIn Arama Sayfasına Gidiliyor...")
            await page.goto(query_url, wait_until="networkidle")
            await human_delay(5, 8)
            
            # Giriş kontrolü
            if "login" in page.url:
                print("🔑 Oturum kapalı görünüyor. Lütfen tarayıcıda giriş yapın (60sn bekleniyor).")
                await asyncio.sleep(60)
            
            await human_scroll(page)
            
            # Veri Toplama (Agnostik Yaklaşım)
            all_people = []
            
            # LinkedIn arama sonuç kartlarını bul
            # Not: Seçiciler dinamik olabilir, o yüzden daha geniş kapsamlı arıyoruz.
            selectors = [
                ".reusable-search__result-container",
                ".entity-result",
                "li.reusable-search__result-container"
            ]
            
            containers = []
            for selector in selectors:
                containers = await page.query_selector_all(selector)
                if containers:
                    break
            
            print(f"📊 Sayfada {len(containers)} kart bulundu. İşleniyor...")

            for container in containers:
                try:
                    # İsim (Daha güvenilir bir aria-label veya span üzerinden)
                    name_elem = await container.query_selector("span[aria-hidden='true']")
                    name = (await name_elem.inner_text()).strip() if name_elem else "N/A"
                    
                    # Unvan (Headline)
                    headline_elem = await container.query_selector(".entity-result__primary-subtitle")
                    headline = (await headline_elem.inner_text()).strip() if headline_elem else "N/A"
                    
                    # Konum (Location)
                    location_elem = await container.query_selector(".entity-result__secondary-subtitle")
                    location = (await location_elem.inner_text()).strip() if location_elem else "N/A"
                    
                    # Profil Linki
                    link_elem = await container.query_selector("a.app-aware-link")
                    url = (await link_elem.get_attribute("href")).split("?")[0] if link_elem else "N/A"

                    if name != "N/A" and "LinkedIn Member" not in name:
                        all_people.append({
                            "Name": name,
                            "Headline": headline,
                            "Location": location,
                            "URL": url
                        })
                except Exception as e:
                    continue

            # Sonuçları Kaydet
            print(f"\n✅ Toplam {len(all_people)} kişi listelendi.")
            for i, p in enumerate(all_people, 1):
                print(f"{i}. {p['Name']} | {p['Headline']} | {p['Location']}")

            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(all_people, f, ensure_ascii=False, indent=4)
            
            print(f"\n📂 Sonuçlar kaydedildi: {OUTPUT_FILE}")

        except Exception as ex:
            print(f"❌ Beklenmedik bir hata oluştu: {ex}")
        
        finally:
            print("\n🛡️ Güvenlik için tarayıcı açık bırakıldı. İşleminiz bitince terminali kapatabilirsiniz.")
            # await context.close()

if __name__ == "__main__":
    asyncio.run(run_secure_search())
