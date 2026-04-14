import os
import time
import random
import json
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# --- ORTAM DEĞİŞKENLERİ ---
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path=env_path)

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASS = os.getenv("LINKEDIN_PASSWORD")

# --- KLASÖR YOLLARI ---
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
INPUT_FILE = os.path.join(BASE_DIR, "data", "girdi_linkler", "hedefler.txt")
OUTPUT_FILE = os.path.join(BASE_DIR, "data", "ciktilar", "Garantili_Profiller.xlsx")
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
ERROR_LOG_PATH = os.path.join(BASE_DIR, "logs", "hata_logu.html")
STATS_FILE = os.path.join(BASE_DIR, "logs", "tracking_stats.json")

# --- TRACKING / DASHBOARD FONKSIYONLARI ---
def load_stats():
    os.makedirs(os.path.dirname(STATS_FILE), exist_ok=True)
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                pass
    return {"history": []}

def save_stat(url, status):
    stats = load_stats()
    stats["history"].append({
        "time": datetime.now().isoformat(),
        "url": url,
        "status": status
    })
    with open(STATS_FILE, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=4)

def print_dashboard(run_duration_secs):
    stats = load_stats()
    now = datetime.now()
    
    daily_count = 0
    monthly_count = 0
    hourly_count = 0
    
    for record in stats["history"]:
        dt = datetime.fromisoformat(record["time"])
        if dt.year == now.year and dt.month == now.month:
            monthly_count += 1
            if dt.day == now.day:
                daily_count += 1
                if dt.hour == now.hour:
                    hourly_count += 1
                    
    SAFE_DAILY_LIMIT = 80
    remaining = max(0, SAFE_DAILY_LIMIT - daily_count)
    mins, secs = divmod(int(run_duration_secs), 60)
    
    print("\n" + "="*60)
    print(" 📊 ANTIGRAVITY OTONOM GÖREV KONTROL PANELİ (DASHBOARD)")
    print("="*60)
    print(f" ⏱️ Son Görev Çalışma Süresi : {mins} Dakika {secs} Saniye")
    print(f" ⏳ Bu Saat İçindeki Çekim   : {hourly_count} profil")
    print(f" 📅 Bugün Yapılan Çekim     : {daily_count} profil")
    print(f" 🗓️ Bu Ay Yapılan Çekim     : {monthly_count} profil")
    print("-" * 60)
    print(f" 🛡️ GÜVENLİK BAREMİ (Kalan Güvenli Kota) : {remaining} / {SAFE_DAILY_LIMIT}")
    if remaining == 0:
        print(" ⛔ KRİTİK: LinkedIn Günlük Sınırı Doldu! Lütfen Durun.")
    elif remaining < 15:
        print(" ⚠️ DİKKAT: Şüpheli listesi radarına yaklaşıyorsunuz. Yavaşlayın.")
    else:
        print(" ✅ DURUM: Yasal sınırlar ve izinsiz limitler dahilindesiniz.")
    print("="*60 + "\n")

# --- KAZIMA FONKSIYONLARI ---
def random_sleep(min_s=3, max_s=6):
    time.sleep(random.uniform(min_s, max_s))

def extract_section(soup, section_id, keywords):
    sec = soup.find(id=section_id)
    if sec:
        card = sec.find_parent('section')
        if card:
            return " | ".join([text for text in card.stripped_strings if "Show all" not in text and "skills" not in text.lower()])
    
    for h2 in soup.find_all(['h2', 'span']):
        text = h2.get_text(strip=True).lower()
        if any(k in text for k in keywords):
            card = h2.find_parent('section')
            if card:
                return " | ".join([t for t in card.stripped_strings if "Show" not in t])
    return ""

def main():
    print("==========================================================")
    print(" ANTIGRAVITY BOT BAŞLATILIYOR (DASHBOARD AKTİF)")
    print("==========================================================")
    
    start_time = time.time()
    
    if not os.path.exists(INPUT_FILE):
        print(f"[X] Hedef listesi bulunamadı! Lütfen linklerinizi şuraya alt alta yapıştırın:\n{INPUT_FILE}")
        return
        
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if "linkedin.com/in/" in line]
        
    if not urls:
        print("[X] Hedef dosyasında geçerli LinkedIn profili yok!")
        return
        
    print(f"[*] Verilen liste uzunluğu: {len(urls)} profil.")
    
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
    random_sleep(2,4)
    
    if "login" in driver.current_url or "checkpoint" in driver.current_url:
        if LINKEDIN_EMAIL and LINKEDIN_PASS and LINKEDIN_EMAIL != "eposta_adresini_yaz":
            print("   - .env üzerinden oturum bilgisi bulundu! Giriş yapılıyor...")
            try:
                email_field = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "username")))
                email_field.send_keys(LINKEDIN_EMAIL)
                
                pass_field = driver.find_element(By.ID, "password")
                pass_field.send_keys(LINKEDIN_PASS)
                
                driver.find_element(By.XPATH, "//button[@type='submit']").click()
                time.sleep(5)
            except Exception as e:
                print("   [!] Captcha/Login formu engeli algılandı.")
        else:
            print("   [!] .env dosyasındaki bilgiler eksik. Chrome ekranındaki girişi manuel yapın.")
            
    while "login" in driver.current_url or "checkpoint" in driver.current_url:
        print("   [>>] Lütfen Chrome penceresindeki güvenlik veya giriş adımını tamamlayın...")
        time.sleep(4)
        
    print("\n[+] Giriş Başarılı! Çekim işlemi başlıyor...\n")
    
    results = []
    
    for idx, url in enumerate(urls, 1):
        print(f"[{idx}/{len(urls)}] Gidiliyor: {url}")
        driver.get(url)
        random_sleep(3, 5)
        
        try:
            WebDriverWait(driver, 15).until(
                lambda d: d.title and "LinkedIn" in d.title and len(d.title) > 12
            )
            print("   - Sayfa yüklendi, derin kaydırma ile Lazy-Load çalıştırılıyor...")
        except:
            print("   [X] Limit aşıldı! Sayfa tam dönmedi.")
            with open(ERROR_LOG_PATH, "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            results.append({"URL": url, "Durum": "Başarısız (Title dönmedi)"})
            save_stat(url, "Engele Takildi/Basarisiz")
            continue
        
        last_height = driver.execute_script("return document.body.scrollHeight")
        for i in range(1, int(last_height / 350) + 3):
            driver.execute_script(f"window.scrollTo(0, {i * 350});")
            time.sleep(1.2)
            
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        random_sleep(2, 3)
        
        soup = BeautifulSoup(driver.page_source, "html.parser")
        page_title = soup.title.string if soup.title else ""
        name = page_title.split('|')[0].strip() if '|' in page_title else page_title
        
        if not name or "LinkedIn" == name:
            results.append({"URL": url, "Durum": "Sayfa Yüklenmedi"})
            save_stat(url, "Bos Title/Limit")
            continue
            
        print(f"   [+] Verisi Çıkarılan: {name}")
        
        top_text = ""
        for tag in soup.find_all(['h1', 'h2', 'span']):
            if name.lower() in tag.get_text(strip=True).lower() and len(tag.get_text(strip=True)) <= len(name) + 5:
                top_card = tag.find_parent('section')
                if top_card:
                    top_text = " | ".join([t for t in top_card.stripped_strings if "Show" not in t and "Connect" not in t and "Message" not in t])
                break
        
        exp = extract_section(soup, 'experience', ['experience', 'deneyim'])
        edu = extract_section(soup, 'education', ['education', 'eğitim'])
        skills = extract_section(soup, 'skills', ['skills', 'yetenekler'])
        licenses = extract_section(soup, 'licenses_and_certifications', ['licenses', 'sertifikalar'])
        
        durum = "KUSURSUZ Çekim" if (exp or edu or skills) else "Yarı-Kusursuz (Kısmi Eksik)"
        
        results.append({
            "Profil URL": url,
            "Isim": name,
            "Konum/Unvan": top_text,
            "Tum Deneyimler": exp,
            "Egitim Hayati": edu,
            "Yetenekler": skills,
            "Sertifikalar": licenses,
            "Durum": durum
        })
        
        save_stat(url, "Basarili")
        
        if idx < len(urls):
            bekleme = random.randint(5, 10)
            print(f"   - Ban Radarı Koruması: {bekleme} sn soğuma süresi...")
            time.sleep(bekleme)

    driver.quit()
    
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    df = pd.DataFrame(results)
    df.to_excel(OUTPUT_FILE, index=False)
    
    total_time = time.time() - start_time
    print_dashboard(total_time)
    print(f" Excel Raporunuz Güncellendi: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
