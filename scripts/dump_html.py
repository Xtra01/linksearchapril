import os
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
OUTPUT_HTML = os.path.join(BASE_DIR, "logs", "search_page.html")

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

search_url = 'https://www.linkedin.com/search/results/people/?keywords="Koç%20University"%20AND%20("Frankfurt"%20OR%20"Heidelberg"%20OR%20"Mannheim"%20OR%20"Darmstadt")'
driver.get(search_url)
time.sleep(10)

with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
    f.write(driver.page_source)

driver.quit()
