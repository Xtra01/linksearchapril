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
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_final_report.json")

async def human_delay(min_s=3, max_s=7):
    await asyncio.sleep(random.uniform(min_s, max_s))

async def human_scroll(page):
    """LinkedIn lazy-load için doğal kaydırma."""
    for _ in range(random.randint(2, 4)):
        amount = random.randint(400, 800)
        await page.evaluate(f"window.scrollBy(0, {amount})")
        await human_delay(1, 2)

async def run_safe_search():
    async with async_playwright() as p:
        print("🛡️ Playwright Stealth Aktif Ediliyor (Gold Standard)...")
        
        # Mevcut profil kullanımı
        context = await p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--start-maximized"
            ]
        )
        
        page = await context.new_page()
        await stealth_async(page)
        
        # LinkedIn Arama: Koç University + Germany
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
        
        try:
            print("🔍 Arama sayfası yükleniyor...")
            await page.goto(query_url)
            await human_delay(6, 10)
            
            # Sayfa yapısının yüklenmesini bekle
            try:
                await page.wait_for_selector(".reusable-search__result-container", timeout=15000)
            except:
                print("⚠️ Sonuç kartları bulunamadı. Lütfen tarayıcıda giriş yapıldığından emin olun.")
            
            await human_scroll(page)
            
            all_people = []
            containers = await page.query_selector_all(".reusable-search__result-container")
            
            print(f"📊 {len(containers)} kart tespit edildi. Bilgiler ayıklanıyor...")

            for res in containers:
                try:
                    # İsim (Span içindeki gizli metne odaklanalım)
                    name_elem = await res.query_selector("span[aria-hidden='true']")
                    name = (await name_elem.inner_text()).strip() if name_elem else "N/A"
                    
                    # Headline
                    headline_elem = await res.query_selector(".entity-result__primary-subtitle")
                    headline = (await headline_elem.inner_text()).strip() if headline_elem else "N/A"
                    
                    # Location
                    location_elem = await res.query_selector(".entity-result__secondary-subtitle")
                    location = (await location_elem.inner_text()).strip() if location_elem else "N/A"
                    
                    # URL
                    url_elem = await res.query_selector("a.app-aware-link")
                    url = (await url_elem.get_attribute("href")).split("?")[0] if url_elem else "N/A"

                    if name != "N/A" and "LinkedIn Member" not in name:
                        all_people.append({
                            "Name": name,
                            "Headline": headline,
                            "Location": location,
                            "URL": url
                        })
                except:
                    continue

            # Raporlama
            print(f"\n✅ Sonuç: {len(all_people)} kişi listelendi.")
            for i, p in enumerate(all_people, 1):
                print(f"{i}. {p['Name']} | {p['Headline']} | {p['Location']}")

            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(all_people, f, ensure_ascii=False, indent=4)
            
            print(f"\n📂 Final raporu oluşturuldu: {OUTPUT_FILE}")

        except Exception as e:
            print(f"❌ Kritik Hata: {e}")
        
        finally:
            print("\n🔒 Güvenlik için tarayıcı açık bırakıldı. Terminali kapatabilirsiniz.")

if __name__ == "__main__":
    asyncio.run(run_safe_search())
