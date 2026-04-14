import asyncio
import os
import json
import urllib.parse
import random
import base64
from dotenv import load_dotenv
from playwright.async_api import async_playwright

# --- GÜVENLİK VE YAPILANDIRMA ---
BASE_DIR = r"e:\Programming\linkedin_checker_april"
load_dotenv(os.path.join(BASE_DIR, ".env"))

PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_captcha_aware_report.json")

async def human_delay(min_s=4, max_s=10):
    """İnsan beklemesini simüle eder."""
    await asyncio.sleep(random.uniform(min_s, max_s))

async def human_mouse_move(page, target_x, target_y):
    """Farenin hedefe kavisli (Bezier benzeri) ve titreyerek gitmesini sağlar."""
    # Mevcut fare pozisyonunu al (Tahmini orta nokta)
    viewport = page.viewport_size
    curr_x, curr_y = viewport['width'] / 2, viewport['height'] / 2
    
    steps = random.randint(15, 30)
    for i in range(steps):
        # Ara noktalar + hafif rastgele 'gürültü'
        inter_x = curr_x + (target_x - curr_x) * (i / steps) + random.uniform(-3, 3)
        inter_y = curr_y + (target_y - curr_y) * (i / steps) + random.uniform(-3, 3)
        await page.mouse.move(inter_x, inter_y)
        await asyncio.sleep(random.uniform(0.01, 0.03))
    
    # Hedefe tam otur
    await page.mouse.move(target_x, target_y)

async def check_and_handle_captcha(page):
    """Ekrandaki CAPTCHA (Arkose/FunCaptcha) durumunu algılar ve aksiyon alır."""
    # LinkedIn CAPTCHA genelde bir iframe içindedir
    captcha_selectors = [
        'iframe[title*="verification"]',
        'iframe[src*="arkoselabs"]',
        '#captcha-internal'
    ]
    
    for selector in captcha_selectors:
        if await page.locator(selector).is_visible():
            print("🚀 [CAPTCHA TESPİT EDİLDİ] Ekran okunuyor...")
            
            # 1. Ekran Görüntüsü Al (Vizyon Modeli İçin)
            captcha_frame = page.frame_locator(selector)
            screenshot_path = os.path.join(REPORT_FOLDER, "captcha_snapshot.png")
            await page.screenshot(path=screenshot_path)
            
            print(f"📸 CAPTCHA görüntüsü kaydedildi: {screenshot_path}")
            print("⚠️ [SİSTEM UYARISI] 2026 Teknolojisi: Görüntü vizyon modeline (GPT-4o) gönderilmeye hazır.")
            print("💡 Şimdilik: Tarayıcı penceresi AÇIK bırakıldı. Lütfen manuel çözün veya onay verin.")
            
            # Burada normalde vizyon modelinden gelen koordinatlara göre tıklama yapılır:
            # target = await vision_model.get_coordinates(screenshot_path)
            # await human_mouse_move(page, target.x, target.y)
            
            # Kullanıcıya çözüm için süre tanı (Otomatik algılama beklemesi)
            try:
                await page.wait_for_selector(selector, state="hidden", timeout=60000)
                print("✅ CAPTCHA Çözüldü/Geçildi. İşleme devam ediliyor...")
                return True
            except:
                print("❌ CAPTCHA zaman aşımı. Lütfen manuel kontrol edin.")
                return False
    return False

async def run_vision_powered_search():
    async with async_playwright() as p:
        print("🛡️ Playwright Vision-Aware Stealth Aktif (En Güncel Teknoloji)...")
        
        # Mevcut profil kullanımı (En güvenli yöntem)
        context = await p.chromium.launch_persistent_context(
            user_data_dir=PROFILE_DIR,
            headless=False, # Ekranı okumak ve ban yememek için GÖRÜNÜR pencere şart
            args=[
                "--disable-blink-features=AutomationControlled", # Bot bayrağını sil
                "--start-maximized"
            ]
        )
        
        page = await context.new_page()
        
        # 🛡️ Manuel Stealth (Library bağımlılığı olmadan)
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Arama Sorgusu
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
        
        try:
            print(f"🔍 Hedef: {keywords}")
            await page.goto(query_url)
            await human_delay(8, 12)
            
            # CAPTCHA KONTROLÜ (Adım 1)
            await check_and_handle_captcha(page)
            
            # Oturum kontrolü
            if "login" in page.url:
                print("🔑 Oturum kapalı. Lütfen tarayıcıda giriş yapın.")
                await asyncio.sleep(30)

            # Lazy-load için aşağı kaydır
            for _ in range(random.randint(2, 4)):
                await page.evaluate(f"window.scrollBy({{top: {random.randint(300, 700)}, behavior: 'smooth'}})")
                await human_delay(2, 4)

            all_people = []
            containers = await page.query_selector_all(".reusable-search__result-container")
            
            print(f"📊 {len(containers)} profesyonel bulundu. İşleniyor...")

            for res in containers:
                try:
                    name_elem = await res.query_selector("span[aria-hidden='true']")
                    name = (await name_elem.inner_text()).strip() if name_elem else "N/A"
                    headline = (await (await res.query_selector(".entity-result__primary-subtitle")).inner_text()).strip()
                    location = (await (await res.query_selector(".entity-result__secondary-subtitle")).inner_text()).strip()
                    url = (await (await res.query_selector("a.app-aware-link")).get_attribute("href")).split("?")[0]

                    if name != "N/A" and "LinkedIn Member" not in name:
                        all_people.append({"Name": name, "Headline": headline, "Location": location, "URL": url})
                except: continue

            # Sonuçları Kaydet ve Raporla
            print(f"\n✅ Toplam {len(all_people)} kişi listelendi.")
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(all_people, f, ensure_ascii=False, indent=4)
            
            print(f"📂 Rapor: {OUTPUT_FILE}")

        except Exception as e:
            print(f"❌ Kritik Hata: {e}")
        
        finally:
            print("\n🛡️ Güvenlik için tarayıcı açık. Terminali kapatabilirsiniz.")

if __name__ == "__main__":
    asyncio.run(run_vision_powered_search())
