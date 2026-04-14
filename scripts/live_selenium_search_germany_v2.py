import os
import json
import urllib.parse
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time

# --- KONFİGÜRASYON ---
BASE_DIR = r"e:\Programming\linkedin_checker_april"
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "detected_people_final.json")

def setup_browser():
    options = webdriver.ChromeOptions()
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument(f"user-data-dir={PROFILE_DIR}")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

from selenium.webdriver.common.by import By # Ensure By is imported
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def main():
    driver = setup_browser()
    
    # "Koç University" + 4 lokasyon araması (İnsan Taklidiyle Arama)
    keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
    query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
    
    print(f"Analiz başlatıldı. Lütfen açılan tarayıcıda LinkedIn sayfasına erişin.")
    driver.get(query_url)
    
    # KULLANICIYA 20 SANİYE SÜRE TANI (Sayfanın yüklenmesi için)
    print("Sayfanın tam yüklenmesi için 20 saniye bekleniyor...")
    time.sleep(20)
    
    all_people = []
    
    try:
        # Sayfadaki kişi kartlarını topla
        # Reusable class names can change, so we'll look for profile URL links
        # Profile links usually contain "/in/" and are within the search container
        
        # WAITING for items to appear
        wait = WebDriverWait(driver, 30)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".reusable-search__result-container, .entity-result")))

        containers = driver.find_elements(By.CSS_SELECTOR, ".reusable-search__result-container")
        
        if not containers:
            # Sınıf ismi değişmiş olabilir, alternatif yöntem:
            containers = driver.find_elements(By.XPATH, "//li[descendant::a[contains(@href, '/in/')]]")

        print(f"Tespit edilen kart sayısı: {len(containers)}")

        for res in containers:
            try:
                # İsim Genellikle <span> içinde 'aria-hidden="true"' olarak tutulur
                # Daha güvenilir bir yöntem:
                name_elem = res.find_element(By.CSS_SELECTOR, "span[aria-hidden='true']")
                name = name_elem.text.strip()
                
                # Unvan ve Konum
                headline = "N/A"
                location = "N/A"
                
                try:
                    headline = res.find_element(By.CSS_SELECTOR, ".entity-result__primary-subtitle").text.strip()
                except: pass
                
                try:
                    location = res.find_element(By.CSS_SELECTOR, ".entity-result__secondary-subtitle").text.strip()
                except: pass
                
                profile_url = "N/A"
                try:
                    profile_url = res.find_element(By.CSS_SELECTOR, "a.app-aware-link").get_attribute("href").split("?")[0]
                except: pass

                if name and not any(p["Name"] == name for p in all_people):
                    all_people.append({
                        "Name": name,
                        "Headline": headline,
                        "Location": location,
                        "URL": profile_url
                    })
            except Exception as inner_e:
                print(f"Satır işleme hatası: {inner_e}")
                continue

    except Exception as e:
        print(f"Hata: {e}")

    print(f"\nSonuç: {len(all_people)} kişi listelendi.")
    for i, p in enumerate(all_people, 1):
        print(f"{i}. {p['Name']} | {p['Headline']} | {p['Location']}")

    # Sonuçları Kaydet
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_people, f, ensure_ascii=False, indent=4)
        
    # driver.quit()

if __name__ == "__main__":
    from selenium.webdriver.common.by import By # Ensure By is imported
    main()
