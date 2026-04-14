import asyncio
import os
import json
import urllib.parse
import random
from dotenv import load_dotenv
from playwright.async_api import async_playwright

# --- GÜVENLİK VE YAPILANDIRMA ---
BASE_DIR = r"e:\Programming\linkedin_checker_april"
load_dotenv(os.path.join(BASE_DIR, ".env"))

PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_ultimate_report.json")

async def human_delay(min_s=4, max_s=10):
    await asyncio.sleep(random.uniform(min_s, max_s))

async def human_scroll(page):
    """Doğal görünen, kavisli kaydırma simülasyonu."""
    for _ in range(random.randint(3, 5)):
        amount = random.randint(350, 750)
        await page.evaluate(f"window.scrollBy({{top: {amount}, behavior: 'smooth'}})")
        await human_delay(2, 4)

async def run_safe_mode_search():
    async with async_playwright() as p:
        print("🛡️ Playwright Ultimate Stealth Aktif Ediliyor (Asıl Hesabı Koruma Modu)...")
        
        # En Güvenli Yöntem: Mevcut Tarayıcı Profilini Kullan (Cookies + Session)
        # Bu yöntem LinkedIn'in 'Sherlock' motoru için tamamen insan olarak görünür.
        context = await p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False, # LinkedIn ban yememek için GÖRÜNÜR pencere zorunlu
            args=[
                "--disable-blink-features=AutomationControlled",
                "--start-maximized"
            ]
        )
        
        page = await context.new_page()
        
        # 🛡️ Tarayıcı Parmak İzini Manuel Olarak 'İnsanileştir' (Stealth kütüphanesi yerine daha güvenli manuel yöntem)
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Arama Sorgusu: Koç Üniversitesi + Almanya Bölgeleri
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
        
        try:
            print("🔍 Arama Sayfası Yükleniyor...")
            await page.goto(query_url)
            await human_delay(10, 18) # Doğal bir 'okuma' beklemesi
            
            # Oturum kontrolü
            if "login" in page.url:
                print("🔑 Oturum kapalı görünüyor. Lütfen tarayıcıda manuel giriş yapın (60 saniye bekliyorum).")
                await asyncio.sleep(60)
            
            await human_scroll(page)
            
            all_people = []
            
            # LinkedIn Sonuç Kartlarını Yakala
            containers = await page.query_selector_all(".reusable-search__result-container")
            
            if len(containers) == 0:
                print("⚠️ Sayfada sonuç kartı bulunamadı. LinkedIn farklı bir HTML şablonu sunuyor olabilir.")
            else:
                print(f"📊 {len(containers)} kişi tespit edildi. Veriler işleniyor...")

            for res in containers:
                try:
                    # İsim Çıkarımı
                    name_elem = await res.query_selector("span[aria-hidden='true']")
                    name = (await name_elem.inner_text()).strip() if name_elem else "N/A"
                    
                    # Headline
                    headline_elem = await res.query_selector(".entity-result__primary-subtitle")
                    headline = (await headline_elem.inner_text()).strip() if headline_elem else "N/A"
                    
                    # Location
                    location_elem = await res.query_selector(".entity-result__secondary-subtitle")
                    location = (await location_elem.inner_text()).strip() if location_elem else "N/A"
                    
                    # Profil Linki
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
            
            print(f"\n📂 Final raporu hazır: {OUTPUT_FILE}")

        except Exception as e:
            print(f"❌ Beklenmedik Hata: {e}")
        
        finally:
            print("\n🛡️ Güvenlik için tarayıcı açık bırakıldı. İşlem bitince terminali kapatabilirsiniz.")

if __name__ == "__main__":
    asyncio.run(run_safe_mode_search())
