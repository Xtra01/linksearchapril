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

REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_stealth_results.json")

async def human_delay(min_s=2, max_s=5):
    await asyncio.sleep(random.uniform(min_s, max_s))

async def human_scroll(page):
    """LinkedIn lazy-load yüklemesi için yumuşak kaydırma."""
    for _ in range(random.randint(2, 4)):
        amount = random.randint(400, 900)
        await page.evaluate(f"window.scrollBy({{top: {amount}, behavior: 'smooth'}})")
        await human_delay(2, 4)

async def run_safe_search():
    async with async_playwright() as p:
        print("🛡️ Playwright Başlatılıyor (Stealth + Manual)...")
        
        # SİSTEMSEL ÇAKIŞMAYI ÖNLEMEK İÇİN: 
        # launch_persistent_context yerine normal launch kullanarak sorunu izole ettik.
        # Şimdi normal launch üzerinden stabil aramaya geçiyoruz.
        browser = await p.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--start-maximized",
                "--no-sandbox"
            ]
        )
        
        # Görünürlüğü ve bot tespitini engellemek için context ayarları
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        page = await context.new_page()
        
        # 🧪 Bot bayrağını manuel olarak temizleyelim
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Arama Sorgusu: Koç University + Germany
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
        
        try:
            print("📡 LinkedIn'e Gidiliyor...")
            # Timeout süresini artırıyoruz (30s -> 60s)
            await page.goto(query_url, wait_until="domcontentloaded", timeout=60000)
            await human_delay(10, 15) # Sayfanın tam oturması için bekleme
            
            # Eğer login ekranı çıkarsa, kullanıcıya manuel müdahale için 2 dakika tanıyalım
            if "login" in page.url or await page.locator("#username").is_visible():
                print("🔑 OTURUM AÇIK DEĞİL! Lütfen açılan tarayıcıda manuel giriş yapın (120sn bekleniyor).")
                print("⚠️ Giriş yaptıktan sonra script otomatik olarak aramaya devam edecektir.")
                try:
                    # 'Kişiler' arama sayfasını görene kadar bekle
                    await page.wait_for_selector(".reusable-search__result-container", timeout=120000)
                    print("✅ Oturum algılandı. Arama yapılıyor...")
                except:
                    print("❌ Oturum açılamadı. İşlem durduruldu.")
                    return

            await human_scroll(page)
            
            all_people = []
            
            # Kartları tespit et
            containers = await page.query_selector_all(".reusable-search__result-container")
            
            if not containers:
                # Alternatif seçiciler
                containers = await page.query_selector_all(".entity-result")
            
            print(f"📊 Sayfada {len(containers)} kişi bulundu. İşleniyor...")

            for res in containers:
                try:
                    name_elem = await res.query_selector("span[aria-hidden='true']")
                    name = (await name_elem.inner_text()).strip() if name_elem else "N/A"
                    
                    headline_elem = await res.query_selector(".entity-result__primary-subtitle")
                    headline = (await headline_elem.inner_text()).strip() if headline_elem else "N/A"
                    
                    location_elem = await res.query_selector(".entity-result__secondary-subtitle")
                    location = (await location_elem.inner_text()).strip() if location_elem else "N/A"
                    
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
            
            print(f"\n📂 Final Sonuçları: {OUTPUT_FILE}")

        except Exception as e:
            print(f"❌ Çalışma Zamanı Hatası: {e}")
        
        finally:
            print("\n🛡️ Güvenlik ve kontrol için tarayıcı açık bırakıldı. Terminali durdurarak kapatabilirsiniz.")
            # browser.close()

if __name__ == "__main__":
    asyncio.run(run_safe_search())
