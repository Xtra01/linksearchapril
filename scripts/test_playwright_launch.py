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

# Geçici bir klasör kullanarak çakışmaları önleyelim
TEMP_PROFILE_DIR = os.path.join(BASE_DIR, "temp_playwright_profile")
REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_final_test.json")

async def human_delay(min_s=4, max_s=8):
    await asyncio.sleep(random.uniform(min_s, max_s))

async def run_standalone_test():
    async with async_playwright() as p:
        print("🚀 [TEST BAŞLADI] Bağımsız Tarayıcı Başlatılıyor...")
        
        # Persistent context yerine normal launch kullanarak sorunu izole edelim
        browser = await p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"]
        )
        
        # Yeni bir context ve sayfa
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        # Stealth Manuel
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        try:
            print("📡 LinkedIn Ana Sayfasına Gidiliyor...")
            await page.goto("https://www.linkedin.com", wait_until="networkidle")
            await human_delay(3, 5)
            
            print(f"✅ Sayfa başlığı: {await page.title()}")
            
            # Arama Testi
            keywords = '"Koç University" AND "Germany"'
            query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}"
            
            print(f"🔍 Arama test ediliyor: {query_url}")
            await page.goto(query_url)
            await human_delay(5, 8)
            
            # Sonuçları Kaydet
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump({"status": "success", "title": await page.title()}, f)
            
            print("🎯 Test Başarıyla Tamamlandı!")

        except Exception as e:
            print(f"❌ Test sırasında hata: {e}")
        
        finally:
            print("Tarayıcı 10 saniye sonra kapanacak...")
            await asyncio.sleep(10)
            await browser.close()

if __name__ == "__main__":
    asyncio.run(run_standalone_test())
