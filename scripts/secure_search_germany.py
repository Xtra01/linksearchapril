import os
import json
import urllib.parse
import time
import random
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --- GÜVENLİK AYARLARI ---
def human_delay(min_s=3, max_s=8):
    """İnsan davranışını taklit etmek için rastgele bekleme."""
    time.sleep(random.uniform(min_s, max_s))

# --- KONFİGÜRASYON ---
BASE_DIR = r"e:\Programming\linkedin_checker_april"
load_dotenv(os.path.join(BASE_DIR, ".env"))

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD")

PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "detected_people_final.json")

def setup_browser():
    options = webdriver.ChromeOptions()
    # Otomasyon tespitini engellemek için kritik ayarlar
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument(f"user-data-dir={PROFILE_DIR}")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    # navigator.webdriver bayrağını temizle
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def login_if_needed(driver):
    driver.get("https://www.linkedin.com/login")
    human_delay(2, 4)
    
    try:
        # Global nav varsa zaten giriş yapılmıştır
        WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "global-nav")))
        print("✅ Oturum zaten açık.")
    except:
        print("🔑 Giriş yapılıyor...")
        try:
            email_field = driver.find_element(By.ID, "username")
            pass_field = driver.find_element(By.ID, "password")
            
            # İnsan gibi yazma simülasyonu
            for char in LINKEDIN_EMAIL:
                email_field.send_keys(char)
                time.sleep(random.uniform(0.1, 0.3))
            
            human_delay(1, 2)
            
            for char in LINKEDIN_PASSWORD:
                pass_field.send_keys(char)
                time.sleep(random.uniform(0.1, 0.3))
            
            human_delay(1, 2)
            driver.find_element(By.XPATH, "//button[@type='submit']").click()
            
            print("⚠️ Güvenlik onayı gerekirse lütfen tarayıcıda işlemi tamamlayın (45sn beklenecek).")
            WebDriverWait(driver, 45).until(EC.presence_of_element_located((By.ID, "global-nav")))
        except Exception as e:
            print(f"❌ Giriş denemesi sırasında hata oluştu: {e}")

def main():
    driver = setup_browser()
    try:
        login_if_needed(driver)
        
        # Filtre: Koç University + Hedef Şehirler
        keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
        query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
        
        print(f"🔍 Hedef profil listesi çekiliyor...")
        driver.get(query_url)
        human_delay(5, 10)

        # Lazy loading tetikleme
        for _ in range(3):
            driver.execute_script("window.scrollBy(0, 500);")
            human_delay(1, 2)

        all_people = []
        
        wait = WebDriverWait(driver, 20)
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".reusable-search__result-container")))
            containers = driver.find_elements(By.CSS_SELECTOR, ".reusable-search__result-container")
            
            for res in containers:
                try:
                    name = res.find_element(By.CSS_SELECTOR, "span[aria-hidden='true']").text.strip()
                    headline = res.find_element(By.CSS_SELECTOR, ".entity-result__primary-subtitle").text.strip()
                    location = res.find_element(By.CSS_SELECTOR, ".entity-result__secondary-subtitle").text.strip()
                    url = res.find_element(By.CSS_SELECTOR, "a.app-aware-link").get_attribute("href").split("?")[0]

                    if name and "LinkedIn Member" not in name:
                        all_people.append({
                            "Name": name,
                            "Headline": headline,
                            "Location": location,
                            "URL": url
                        })
                except: continue

            print(f"\n✅ Sonuç: {len(all_people)} kişi listelendi.")
            for i, p in enumerate(all_people, 1):
                print(f"{i}. {p['Name']} | {p['Headline']} | {p['Location']}")

            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(all_people, f, ensure_ascii=False, indent=4)
                
        except Exception as e:
            print(f"⚠️ Sonuçlar yüklenemedi (Sayfada veri olmayabilir): {e}")

    finally:
        print("\n🔒 Güvenlik için tarayıcıyı kapatmadım. Terminali durdurarak kapatabilirsiniz.")

if __name__ == "__main__":
    main()
