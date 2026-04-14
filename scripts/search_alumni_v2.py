import os
import time
import json
import urllib.parse
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
OUTPUT_JSON = os.path.join(BASE_DIR, "almanya_mezun_filtresi", "linkedin_arama_sonuclari_all.json")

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
    
    driver.get("https://www.linkedin.com/login")
    time.sleep(3)
    
    search_url = 'https://www.linkedin.com/search/results/people/?keywords="Koç%20University"%20AND%20("Frankfurt"%20OR%20"Heidelberg"%20OR%20"Mannheim"%20OR%20"Darmstadt")'
    print(f"Going to: {search_url}")
    driver.get(search_url)
    time.sleep(5)
    
    # Debug screenshot to see what's loaded
    driver.save_screenshot(os.path.join(BASE_DIR, "logs", "debug.png"))
    
    all_results = []
    
    for page in range(1, 16):  # E.g. up to 15 pages
        print(f"Scanning Page {page}...")
        
        last_height = driver.execute_script("return document.body.scrollHeight")
        for i in range(1, 7):
            driver.execute_script(f"window.scrollTo(0, {i * int(last_height/6)});")
            time.sleep(1.5)
            
        time.sleep(3)
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        containers = soup.find_all("li", class_="reusable-search__result-container")
        if not containers:
            # Fallback for different class names
            containers = soup.select("li.search-result__occluded-item, li.search-result")
            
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
                
                # Check if this precise person is already in the list
                if not any(r['Profil URL'] == link for r in all_results):
                    all_results.append({
                        "Isim": name,
                        "Profil URL": link,
                        "Unvan": title,
                        "Konum": location
                    })
            except Exception as e:
                pass
                
        print(f"Total found so far: {len(all_results)}")
        
        # Next Button
        next_button = soup.find("button", {"aria-label": "Next"})
        if not next_button:
            next_button = soup.select_one("button.artdeco-pagination__button--next")
            
        if not next_button or "disabled" in next_button.attrs.get("class", []):
            break
            
        try:
            btn = driver.find_element(By.XPATH, "//button[contains(@class, 'artdeco-pagination__button--next')]")
            driver.execute_script("arguments[0].scrollIntoView();", btn)
            time.sleep(1)
            driver.execute_script("arguments[0].click();", btn)
            time.sleep(5)
        except Exception as e:
            print("Pagination failed.")
            break

    driver.quit()
    
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    main()
