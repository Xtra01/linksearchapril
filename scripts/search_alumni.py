import os
import time
import json
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import urllib.parse

# --- ORTAM DEĞİŞKENLERİ ---
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path=env_path)

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASS = os.getenv("LINKEDIN_PASSWORD")

# --- KLASÖR YOLLARI ---
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
OUTPUT_DIR = os.path.join(BASE_DIR, "almanya_mezun_filtresi")
os.makedirs(OUTPUT_DIR, exist_ok=True)
OUTPUT_JSON = os.path.join(OUTPUT_DIR, "linkedin_arama_sonuclari.json")

def main():
    print("==========================================================")
    print(" ANTIGRAVITY SEARCH BOT BAŞLATILIYOR ")
    print("==========================================================")
    
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument(f"user-data-dir={PROFILE_DIR}")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
        'source': "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })
    driver.maximize_window()
    
    print("\n[!] Linkedin'e bağlanılıyor...")
    driver.get("https://www.linkedin.com/login")
    time.sleep(4)
    
    # Giriş kontrolü
    if "login" in driver.current_url or "checkpoint" in driver.current_url:
        print("   - Oturum bulunamadı, .env ile giriş yapılıyor...")
        try:
            email_field = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "username")))
            email_field.send_keys(LINKEDIN_EMAIL)
            pass_field = driver.find_element(By.ID, "password")
            pass_field.send_keys(LINKEDIN_PASS)
            driver.find_element(By.XPATH, "//button[@type='submit']").click()
            time.sleep(5)
        except Exception as e:
            print("   [!] Captcha/Login formu engeli algılandı veya zaten giriş yapıldı.")
            
    # Arama URL'si oluşturma
    # Şehir bazlı arama yapıyoruz:
    keywords = '"Koç University" AND (Frankfurt OR Heidelberg OR Mannheim OR Darmstadt)'
    query = urllib.parse.quote(keywords)
    search_url = f"https://www.linkedin.com/search/results/people/?keywords={query}"
    
    print(f"\n[+] Arama sayfası açılıyor: {search_url}")
    driver.get(search_url)
    time.sleep(6)
    
    all_results = []
    
    for page in range(1, 4):  # İlk 3 sayfa
        print(f"[*] Sayfa {page} taranıyor...")
        # Sayfayı yavaşça kaydır
        last_height = driver.execute_script("return document.body.scrollHeight")
        for i in range(1, 6):
            driver.execute_script(f"window.scrollTo(0, {i * int(last_height/6)});")
            time.sleep(1)
            
        time.sleep(3)
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Kişi listesini bul
        # LinkedIn genel "reusable-search__result-container" class'ı kullanıyor
        containers = soup.find_all("li", class_="reusable-search__result-container")
        for c in containers:
            try:
                # İsim çıkarma
                name_tag = c.find("span", {"aria-hidden": "true"})
                name = name_tag.get_text(strip=True) if name_tag else "Bilinmiyor"
                if name == "LinkedIn Member":
                    continue
                    
                # Link çıkarma
                link_tag = c.find("a", class_="app-aware-link")
                link = link_tag["href"] if link_tag else ""
                if link and "?" in link:
                    link = link.split("?")[0]
                    
                # Title ve Location (subtitle_div)
                subtitle_divs = c.find_all("div", class_="linked-area")
                # İkinci veya bir sonraki div'ler genelde açıklama
                summary = ""
                for div in subtitle_divs:
                    summary += " " + div.get_text(" ", strip=True)
                
                # Daha güvenilir "entity-result__primary-subtitle" ve "entity-result__secondary-subtitle" vs. 
                title_tag = c.find("div", class_="entity-result__primary-subtitle")
                location_tag = c.find("div", class_="entity-result__secondary-subtitle")
                
                title = title_tag.get_text(strip=True) if title_tag else ""
                location = location_tag.get_text(strip=True) if location_tag else ""
                
                all_results.append({
                    "Isim": name,
                    "Profil URL": link,
                    "Unvan": title,
                    "Konum": location,
                    "Ham Ozet": summary.strip()
                })
            except Exception as e:
                pass
                
        # Sonraki sayfaya geçiş
        next_button = soup.find("button", {"aria-label": "Next"})
        if not next_button or "disabled" in next_button.attrs.get("class", []):
            print("   - Sonraki sayfa düğmesi bulunamadı veya pasif.")
            break
            
        try:
            # Selenium ile Next buttona tıkla
            next_btn_xpath = "//button[@aria-label='Next']"
            btn = driver.find_element(By.XPATH, next_btn_xpath)
            driver.execute_script("arguments[0].click();", btn)
            time.sleep(5)
        except:
            print("   - Sayfa geçişinde hata oluştu.")
            break

    driver.quit()
    
    # Tüm sonuçları kaydet
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=4)
        
    print(f"\n[+] İşlem tamam. {len(all_results)} kişi bulundu.")
    print(f"[*] Sonuçlar şuraya kaydedildi: {OUTPUT_JSON}")

if __name__ == "__main__":
    main()
