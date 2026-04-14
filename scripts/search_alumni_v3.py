import os
import time
import json
import urllib.parse
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
env_path = os.path.join(BASE_DIR, '.env')
load_dotenv(dotenv_path=env_path)

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASS = os.getenv("LINKEDIN_PASSWORD")

PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
OUTPUT_JSON = os.path.join(BASE_DIR, "almanya_mezun_filtresi", "linkedin_arama_sonuclari_all_pages.json")
OUTPUT_MD = os.path.join(BASE_DIR, "almanya_mezun_filtresi", "almanya_bolgesi_tam_liste.md")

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
    driver.maximize_window()
    
    print("Navigating to LinkedIn Login...")
    driver.get("https://www.linkedin.com/login")
    time.sleep(4)
    
    # EXACT login logic from the original bot
    if "login" in driver.current_url or "checkpoint" in driver.current_url:
        print("At login page. Attempting to log in...")
        try:
            email_field = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "username")))
            email_field.send_keys(LINKEDIN_EMAIL)
            pass_field = driver.find_element(By.ID, "password")
            pass_field.send_keys(LINKEDIN_PASS)
            driver.find_element(By.XPATH, "//button[@type='submit']").click()
            time.sleep(5)
            print("Login submitted.")
        except Exception as e:
            print("Login form not found or already logged in.")
            
    time.sleep(5)
    
    # Check if we successfully logged in
    if "login" in driver.current_url or "checkpoint" in driver.current_url:
        print("Failed to bypass login. Captcha or 2FA required. Saving screenshot.")
        driver.save_screenshot(os.path.join(BASE_DIR, "logs", "login_failed.png"))
        driver.quit()
        return

    print("Login phase completed. Proceeding to search.")
    
    all_results = []
    
    for page in range(1, 20):
        # Using exact keywords and location filters via geoUrn for Germany regions if needed, but explicit keywords are robust.
        search_url = f'https://www.linkedin.com/search/results/people/?keywords=%22Ko%C3%A7%20University%22%20AND%20%28%22Frankfurt%22%20OR%20%22Heidelberg%22%20OR%20%22Mannheim%22%20OR%20%22Darmstadt%22%29&page={page}'
        print(f"Scanning Page {page}: {search_url}")
        
        driver.get(search_url)
        time.sleep(6) # Wait for elements to load
        
        # Scroll to load all 10 profiles lazy loaded images and data
        last_height = driver.execute_script("return document.body.scrollHeight")
        for i in range(1, 4):
            driver.execute_script(f"window.scrollTo(0, {i * int(last_height/3)});")
            time.sleep(1.5)
            
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Look for 'No results' indicator
        no_results = soup.find("h2", string=lambda text: text and "No results" in text)
        if no_results:
            print("Reached end of search results (No results).")
            break
            
        # LinkedIn dynamically changes classes. The main entity container usually contains 'entity-result__item' or starts with 'reusable-search'
        containers = soup.find_all("li", class_=lambda c: c and ("reusable-search__result-container" in c or "entity-result__item" in c or "search-result__occluded-item" in c))
        
        if not containers:
            print("No containers found. Either 0 results or DOM changed. Saving screenshot...")
            driver.save_screenshot(os.path.join(BASE_DIR, "logs", f"page_{page}_failed.png"))
            # We don't break immediately, just in case DOM is weird, but usually if 0 it's end.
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
                
        print(f"Extracted {found_on_page} people on page {page}.")
        if found_on_page == 0:
            print("No profiles parsed successfully on this page. Stopping.")
            break

    driver.quit()
    
    print(f"Total extracted overall: {len(all_results)}. Saving to files.")
    
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=4)
        
    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write("# Tam ve Eksiksiz Mezun Filtresi (Python Selenium Bot)\n\n")
        f.write(f"Toplam **{len(all_results)}** kişi tespit edildi.\n\n")
        for idx, p in enumerate(all_results, 1):
            f.write(f"### {idx}. {p['Isim']}\n")
            f.write(f"- **URL:** {p['Profil URL']}\n")
            f.write(f"- **Unvan:** {p['Unvan']}\n")
            f.write(f"- **Konum:** {p['Konum']}\n\n")

if __name__ == "__main__":
    main()
