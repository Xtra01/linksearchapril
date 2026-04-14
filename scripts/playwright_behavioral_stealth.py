import asyncio
import os
import json
import random
from datetime import datetime
from dotenv import load_dotenv
from playwright.async_api import async_playwright

# --- GÜVENLİK VE YAPILANDIRMA ---
BASE_DIR = r"e:\Programming\linkedin_checker_april"
load_dotenv(os.path.join(BASE_DIR, ".env"))

REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "playwright_stealth_results.json")

# KÜRESEL GÜVENLİK SAYAÇLARI
MAX_DAILY_VIEWS = 45 # LinkedIn Sherlock limitini aşmamak için güvenli sınır
view_count = 0

async def jitter_delay(min_s=2, max_s=5):
    """Statik olmayan, Gauss dağılımına yakın rastgele bekleme."""
    delay = random.uniform(min_s, max_s)
    await asyncio.sleep(delay)

async def human_type(page, selector, text):
    """Karakterler arası değişken hızda (IKI) yazma simülasyonu."""
    await page.wait_for_selector(selector)
    await page.focus(selector)
    for char in text:
        await page.keyboard.type(char)
        # İnsan hızı: 50ms - 250ms arası rastgele gecikme
        await asyncio.sleep(random.uniform(0.05, 0.25))

async def human_mouse_behavior(page):
    """Rastgele fare sarsıntıları ve mikro hareketler."""
    x = random.randint(100, 800)
    y = random.randint(100, 600)
    # 10-20 adımda yavaşça hareket et (Bezier benzeri)
    await page.mouse.move(x, y, steps=random.randint(10, 20))

async def human_scroll_with_reading(page):
    """İçeriği 'okuyormuş' gibi parçalı ve duraksamalı kaydırma."""
    for _ in range(random.randint(3, 6)):
        # Rastgele kaydırma miktarı
        scroll_y = random.randint(350, 750)
        await page.evaluate(f"window.scrollBy({{top: {scroll_y}, behavior: 'smooth'}})")
        # 'Okuma' beklemesi (Dwell time)
        await jitter_delay(3, 7)
        # Kaydırma arası ufak fare hareketi
        await human_mouse_behavior(page)

async def start_human_flow(page, keywords):
    """
    Doğrudan URL'ye gitmek yerine (Direct Navigation - Red Flag), 
    ana sayfadan arama kutusuna yazarak ilerleme (Natural Flow).
    """
    print("🏠 Ana sayfaya gidiliyor (Isınma turu)...")
    await page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
    await jitter_delay(5, 10)
    
    # Arama kutusunu bul ve yaz
    search_box_selector = "input.search-global-typeahead__input"
    try:
        await page.wait_for_selector(search_box_selector, timeout=10000)
        print(f"⌨️ Arama kutusuna yazılıyor: {keywords}")
        await human_type(page, search_box_selector, keywords)
        await page.keyboard.press("Enter")
        await jitter_delay(5, 8)
    except:
        print("⚠️ Arama kutusu bulunamadı, doğrudan arama sayfasına geçiliyor (Güvenlik seviyesi düşebilir).")
        query_encoded = str(keywords).replace(' ', '%20') # Basit encode
        await page.goto(f"https://www.linkedin.com/search/results/people/?keywords={query_encoded}")
        await jitter_delay(8, 12)

async def run_secure_extraction():
    global view_count
    async with async_playwright() as p:
        print("🛡️ Playwright Stealth + Human Logic Aktif Ediliyor...")
        
        # USER DATA DIR KULLANIMI: Oturum kilidini aşmak için 'Normal' Chrome değil, izole bir klasör.
        user_data_dir = os.path.join(BASE_DIR, "secure_playwright_profile")
        
        context = await p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            args=["--disable-blink-features=AutomationControlled", "--start-maximized"],
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        page = context.pages[0] if context.pages else await context.new_page()
        
        # 🧪 WebDriver bayrağını temizle
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Filtre: Koç University + Germany
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        
        try:
            print("🏠 LinkedIn Giriş Kontrolü...")
            await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
            await jitter_delay(3, 6)

            # Eğer zaten giriş yapılmışsa FEED'e yönlenir
            if "feed" not in page.url and await page.locator("#username").is_visible():
                print("🔑 LÜTFEN GİRİŞ YAPIN! (300 saniye süreniz var - SADECE BİR KEZ GEREKİR)")
                try:
                    # Feed sayfasının yüklenmesini bekle (Giriş başarılı demektir)
                    await page.wait_for_selector(".global-nav__primary-link", timeout=300000)
                    print("✅ Giriş Algılandı!")
                except:
                    print("❌ Giriş yapılamadı.")
                    return

            # 1. Aşama: Doğal Akış (Arama Kutusu Simülasyonu)
            await start_human_flow(page, keywords)
            
            # Arama sonuçlarının gelmesini bekle
            await page.wait_for_selector(".reusable-search__result-container", timeout=30000)

            # 3. Aşama: İçerik Kazıma (Okuma simülasyonu ile)
            await human_scroll_with_reading(page)
            
            all_people = []
            containers = await page.query_selector_all(".reusable-search__result-container")
            
            print(f"📊 {len(containers)} profesyonel tespit edildi. Agnostik veri ayıklama başlıyor...")

            for res in containers:
                try:
                    # 'Detaylı görünen' metinlerden ayıklama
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
                            "URL": url,
                            "Capture_Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        })
                        view_count += 1

                except: continue

            # Raporlama
            print(f"\n✅ İşlem Tamamlandı. {len(all_people)} kişi listelendi.")
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(all_people, f, ensure_ascii=False, indent=4)
            
            print(f"📂 Sonuçlar kaydedildi: {OUTPUT_FILE}")
            print(f"🛡️ Güvenlik Baremi: Bugün toplam {view_count} profil 'görüldü'.")

        except Exception as e:
            print(f"❌ Akış hatası: {e}")
        
        finally:
            print("\n🛡️ Güvenlik için tarayıcıyı senin kontrolünde açık bıraktım. Kapatmak için terminali durdur.")

if __name__ == "__main__":
    asyncio.run(run_secure_extraction())
