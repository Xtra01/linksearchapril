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
import ctypes

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
env_path = os.path.join(BASE_DIR, '.env')
load_dotenv(dotenv_path=env_path)

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASS = os.getenv("LINKEDIN_PASSWORD")

PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
OUTPUT_JSON = os.path.join(BASE_DIR, "almanya_mezun_filtresi", "linkedin_tam_liste.json")
OUTPUT_MD = os.path.join(BASE_DIR, "almanya_mezun_filtresi", "almanya_bolgesi_tam_liste.md")

def show_message_box(text, title):
    print(f"UYARI: {text}")
    ctypes.windll.user32.MessageBoxW(0, text, title, 0x40 | 0x0)

def main():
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
    
    driver.get("https://www.linkedin.com/login")
    time.sleep(3)
    driver.maximize_window()
    
    if "login" in driver.current_url or "checkpoint" in driver.current_url:
        print("At login page. Attempting to log in...")
        try:
            email_field = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "username")))
            email_field.send_keys(LINKEDIN_EMAIL)
            pass_field = driver.find_element(By.ID, "password")
            pass_field.send_keys(LINKEDIN_PASS)
            driver.find_element(By.XPATH, "//button[@type='submit']").click()
            time.sleep(5)
        except Exception as e:
            pass
            
    time.sleep(3)
    
    # If still stuck at checkpoint/captcha, prompt user!
    if "login" in driver.current_url or "checkpoint" in driver.current_url:
        show_message_box(
            "Ekrandaki LinkedIn Chrome penceresinde güvenlik kontrolü (CAPTCHA) veya 2FA uyarısı mevcut.\n\n"
            "Lütfen bulmacayı çözün veya girişi tamamlayın. Anasayfaya başarıyla yönlendirildiğinizde bu mesaja 'Tamam' deyin.", 
            "Antigravity Otonom Robot - YARDIM GEREKLİ"
        )
    
    # After user clicks OK, verify again
    if "login" in driver.current_url or "checkpoint" in driver.current_url:
        print("Login completely failed. User didn't pass captcha.")
        driver.quit()
        return

    print("Proceeding to extraction...")
    
    all_results = []
    
    for page in range(1, 20):
        search_url = f'https://www.linkedin.com/search/results/people/?keywords=%22Ko%C3%A7%20University%22%20AND%20%28%22Frankfurt%22%20OR%20%22Heidelberg%22%20OR%20%22Mannheim%22%20OR%20%22Darmstadt%22%29&page={page}'
        driver.get(search_url)
        time.sleep(6)
        
        last_height = driver.execute_script("return document.body.scrollHeight")
        for i in range(1, 4):
            driver.execute_script(f"window.scrollTo(0, {i * int(last_height/3)});")
            time.sleep(1.5)
            
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        no_results = soup.find("h2", string=lambda text: text and "No results" in text)
        if no_results:
            break
            
        containers = soup.find_all("li", class_=lambda c: c and ("reusable-search__result-container" in c or "entity-result__item" in c or "search-result__occluded-item" in c))
        
        if not containers:
            # If 0 results, it's either end of pagination or layout change. We stop.
            break
            
        found_on_page = 0
        for c in containers:
            try:
                name_tag = c.find("span", {"aria-hidden": "true"})
                if not name_tag:
                    name_tag = c.select_one('.entity-result__title-text span[aria-hidden="true"], .name')
                
                name = name_tag.get_text(strip=True) if name_tag else "Bilinmiyor"
                if "LinkedIn Member" in name or name == "Bilinmiyor":
                    continue
                    
                link_tag = c.find("a", class_="app-aware-link")
                link = link_tag["href"] if link_tag else ""
                if link and "?" in link:
                    link = link.split("?")[0]
                    
                title_tag = c.find("div", class_="entity-result__primary-subtitle")
                location_tag = c.find("div", class_="entity-result__secondary-subtitle")
                
                title = title_tag.get_text(strip=True) if title_tag else ""
                location = location_tag.get_text(strip=True) if location_tag else ""
                
                if link and not any(r['Profil URL'] == link for r in all_results):
                    all_results.append({
                        "Isim": name,
                        "Profil URL": link,
                        "Unvan": title,
                        "Konum": location
                    })
                    found_on_page += 1
            except Exception as e:
                pass
                
        if found_on_page == 0:
            break

    driver.quit()
    
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=4)
        
    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write("# Tam ve Eksiksiz Almanya Bölgesi Mezun Filtresi (Native LinkedIn)\n\n")
        f.write(f"Toplam **{len(all_results)}** kişi tespit edildi.\n\n")
        for idx, p in enumerate(all_results, 1):
            f.write(f"### {idx}. {p['Isim']}\n")
            f.write(f"- **URL:** {p['Profil URL']}\n")
            f.write(f"- **Unvan:** {p['Unvan']}\n")
            f.write(f"- **Konum:** {p['Konum']}\n\n")
            
    # Show success to user
    show_message_box(f"Operasyon Tamamlandı! Toplam {len(all_results)} kişi tespit edildi ve '{OUTPUT_MD}' adresine çıkartıldı.", "Antigravity Otonom Robot - GÖREV TAMAMLANDI")

if __name__ == "__main__":
    main()
