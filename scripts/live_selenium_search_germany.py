import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import urllib.parse

# --- KONFİGÜRASYON ---
BASE_DIR = r"e:\Programming\linkedin_checker_april"
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
REPORT_FOLDER = os.path.join(BASE_DIR, "germany_koc_analysis")
os.makedirs(REPORT_FOLDER, exist_ok=True)
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "detected_people.json")

def setup_browser():
    options = webdriver.ChromeOptions()
    options.add_argument(f"user-data-dir={PROFILE_DIR}")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    # Gerekirse --headless modunu buradan ekleyebilirsin ama ilk test için görsel iyi olur.
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def main():
    driver = setup_browser()
    all_people = []
    
    # "Koç University" + 4 lokasyon araması (İnsan Taklidiyle Arama)
    keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
    query_url = f"https://www.linkedin.com/search/results/people/?keywords={urllib.parse.quote(keywords)}&origin=GLOBAL_SEARCH_HEADER"
    
    print(f"Arama sayfası açılıyor: {query_url}")
    driver.get(query_url)
    
    # Login kontrolü (Gerekirse bekleme)
    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, "reusable-search__result-container")))
    except:
        print("Sonuç yüklenemedi veya giriş isteniyor. Lütfen tarayıcıyı kontrol edin.")
        # driver.quit()
        # return

    # Sayfadaki kişileri topla
    # Not: LinkedIn arama kartlarını 'reusable-search__result-container' class'ı ile tutar.
    for page in range(1, 3): # İlk 2 sayfa yeterli olur (hızlı analiz için)
        print(f"Sayfa {page} taranıyor...")
        time.sleep(3)
        
        # Sayfayı yavaşça aşağı kaydır (elementlerin yüklenmesi için)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        
        results = driver.find_elements(By.CLASS_NAME, "reusable-search__result-container")
        
        for res in results:
            try:
                name_elem = res.find_element(By.CSS_SELECTOR, ".entity-result__title-text a span[aria-hidden='true']")
                name = name_elem.text.strip()
                
                headline_elem = res.find_element(By.CSS_SELECTOR, ".entity-result__primary-subtitle")
                headline = headline_elem.text.strip()
                
                location_elem = res.find_element(By.CSS_SELECTOR, ".entity-result__secondary-subtitle")
                location = location_elem.text.strip()
                
                link_elem = res.find_element(By.CSS_SELECTOR, ".entity-result__title-text a")
                profile_url = link_elem.get_attribute("href").split("?")[0]
                
                if name and not any(p["Name"] == name for p in all_people):
                    all_people.append({
                        "Name": name,
                        "Headline": headline,
                        "Location": location,
                        "URL": profile_url
                    })
            except:
                continue
        
        # "Sonraki" butonu varsa tıkla (Eğer daha fazla sayfa taranacaksa)
        try:
            next_btn = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Next')]")
            if next_btn.is_enabled():
                next_btn.click()
            else:
                break
        except:
            break

    print(f"\nAnaliz Tamamlandı! Toplam {len(all_people)} kişi listelendi.")
    for i, p in enumerate(all_people, 1):
        print(f"{i}. {p['Name']} | {p['Headline']} | {p['Location']}")

    # Sonuçları Kaydet
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_people, f, ensure_ascii=False, indent=4)
    
    # driver.quit()

if __name__ == "__main__":
    main()
