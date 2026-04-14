import os
import sys
import time
import random
import json
import threading
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

import customtkinter as ctk
from tkinter import messagebox

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# --- ORTAM DEĞİŞKENLERİ VE YOLLAR ---
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
env_path = os.path.join(BASE_DIR, '.env')
load_dotenv(dotenv_path=env_path)

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASS = os.getenv("LINKEDIN_PASSWORD")

OUTPUT_FILE = os.path.join(BASE_DIR, "data", "ciktilar", "Garantili_Profiller.xlsx")
PROFILE_DIR = os.path.join(BASE_DIR, "linkedin_chrome_profile")
ERROR_LOG_PATH = os.path.join(BASE_DIR, "logs", "hata_logu.html")
STATS_FILE = os.path.join(BASE_DIR, "logs", "tracking_stats.json")

# --- HELPER FONKSIYONLAR ---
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

# --- GUI UYGULAMASI ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AntigravityApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Antigravity YZ - LinkedIn Otonom Robotu")
        self.geometry("800x800")
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        
        # 1. Başlık
        self.title_label = ctk.CTkLabel(self, text="🚀 ANTIGRAVITY LINKEDIN SCRAPER", font=ctk.CTkFont(size=26, weight="bold"))
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        # 2. Şablon Bilgilendirmesi
        info_text = (
            "📌 GİRİŞ ŞABLONU:\n"
            "• Her satıra YALNIZCA bir adet profil linki yazın/yapıştırın.\n"
            "• Örnek Format: https://www.linkedin.com/in/profil-ismi-12345/\n"
            "• Çıktılar otomatik olarak data/ciktilar/Garantili_Profiller.xlsx adresine kaydedilir."
        )
        self.info_label = ctk.CTkLabel(self, text=info_text, justify="left", font=ctk.CTkFont(size=14))
        self.info_label.grid(row=1, column=0, padx=20, pady=(0, 10), sticky="w")
        
        # 3. Metin Kutusu
        self.textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(size=14))
        self.textbox.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        
        # Varsayılan metni txt'den çekmeye çalış
        hedef_file = os.path.join(BASE_DIR, "data", "girdi_linkler", "hedefler.txt")
        if os.path.exists(hedef_file):
            with open(hedef_file, "r", encoding="utf-8") as f:
                self.textbox.insert("0.0", f.read())
        else:
            self.textbox.insert("0.0", "HEDEF LİNKLERİ BURAYA YAPIŞTIRIN...\n\nhttps://www.linkedin.com/in/ozlem-erkus-76b8974/")
        
        # 4. Durum Paneli
        self.status_frame = ctk.CTkFrame(self, fg_color="#2b2b2b", corner_radius=10)
        self.status_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        
        self.status_label = ctk.CTkLabel(self.status_frame, text="Sistem Hazır. Görev Bekleniyor.", font=ctk.CTkFont(size=16, weight="bold"), text_color="#1f6feb")
        self.status_label.pack(pady=(15,5))
        
        self.progress_bar = ctk.CTkProgressBar(self.status_frame, width=600, height=15)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=10)
        
        self.percentage_label = ctk.CTkLabel(self.status_frame, text="0%", font=ctk.CTkFont(size=14))
        self.percentage_label.pack(pady=5)
        
        self.stats_label = ctk.CTkLabel(self.status_frame, text="Yükleniyor...", font=ctk.CTkFont(size=14), justify="left")
        self.stats_label.pack(pady=10)
        self.refresh_stats()
        
        # 5. Başlat Butonu
        self.start_button = ctk.CTkButton(self, text="OPERASYONU BAŞLAT", font=ctk.CTkFont(size=18, weight="bold"), height=50, command=self.start_scraping)
        self.start_button.grid(row=4, column=0, padx=20, pady=20, sticky="ew")

    def update_gui(self, status_text=None, progress_val=None, percentage_text=None, text_color="#ffffff"):
        if status_text:
            self.status_label.configure(text=status_text, text_color=text_color)
        if progress_val is not None:
            self.progress_bar.set(progress_val)
        if percentage_text:
            self.percentage_label.configure(text=percentage_text)
            
    def call_update(self, *args, **kwargs):
        self.after(0, lambda: self.update_gui(*args, **kwargs))

    def refresh_stats(self):
        stats = load_stats()
        now = datetime.now()
        
        daily_count = 0
        monthly_count = 0
        
        for record in stats["history"]:
            dt = datetime.fromisoformat(record["time"])
            if dt.year == now.year and dt.month == now.month:
                monthly_count += 1
                if dt.day == now.day:
                    daily_count += 1
                        
        SAFE_DAILY_LIMIT = 80
        remaining = max(0, SAFE_DAILY_LIMIT - daily_count)
        
        stat_text = (
            f"📅 Bugün Yapılan Çekim: {daily_count}  |  🗓️ Bu Ay Yapılan Çekim: {monthly_count}\n"
            f"🛡️ Güvenlik Baremi (Kalan LinkedIn Kotası): {remaining} / {SAFE_DAILY_LIMIT}"
        )
        self.stats_label.configure(text=stat_text)
        if remaining < 10:
            self.stats_label.configure(text_color="red")
        else:
            self.stats_label.configure(text_color="green")

    def start_scraping(self):
        urls_raw = self.textbox.get("0.0", "end")
        self.target_urls = [u.strip() for u in urls_raw.split('\n') if "linkedin.com/in/" in u]
        
        if not self.target_urls:
            messagebox.showerror("Hata", "Lütfen en az bir geçerli Profil Linki girin!")
            return
            
        self.start_button.configure(state="disabled")
        self.call_update(status_text="Durum: Chrome Motoru Başlatılıyor...", progress_val=0, percentage_text="0%", text_color="#1f6feb")
        
        # Arka planda Selenium u çalıştırıyoruz ki arayüz (GUI) donmasın
        threading.Thread(target=self.run_bot, args=(self.target_urls,), daemon=True).start()

    def run_bot(self, urls):
        try:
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
            
            self.call_update(status_text="Durum: LinkedIn'e Bağlanılıyor...")
            driver.get("https://www.linkedin.com/login")
            random_sleep(2,4)
            
            # Login kontrolü
            if "login" in driver.current_url or "checkpoint" in driver.current_url:
                if LINKEDIN_EMAIL and LINKEDIN_PASS and LINKEDIN_EMAIL.strip() != "" and LINKEDIN_EMAIL != "eposta_adresini_yaz":
                    self.call_update(status_text="Durum: .env üzerinden otomatik giriş yapılıyor...", text_color="#f0c674")
                    try:
                        email_field = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "username")))
                        email_field.send_keys(LINKEDIN_EMAIL)
                        
                        pass_field = driver.find_element(By.ID, "password")
                        pass_field.send_keys(LINKEDIN_PASS)
                        
                        driver.find_element(By.XPATH, "//button[@type='submit']").click()
                        time.sleep(5)
                    except Exception as e:
                        self.call_update(status_text="Durum: Form bulunamadı. Lütfen ekrandan manuel girin.", text_color="#f0c674")
                else:
                    self.call_update(status_text="Durum: .env şifresi eksik! Lütfen ekrandan manuel giriş yapın.", text_color="#d73a49")
                    
            while "login" in driver.current_url or "checkpoint" in driver.current_url:
                self.call_update(status_text="Durum: Lütfen LinkedIn ekranında güvenlik doğrulamasını tamamlayın...", text_color="#d73a49")
                time.sleep(4)
                
            self.call_update(status_text="Durum: Oturum Başarılı! Çekim silsilesi başlıyor...", text_color="#2ea043")
            time.sleep(2)
            
            results = []
            total_urls = len(urls)
            
            for idx, url in enumerate(urls, 1):
                self.call_update(
                    status_text=f"Şu An İşlenen ({idx}/{total_urls}): {url.split('/in/')[-1][:20]}...",
                    progress_val=(idx-1)/total_urls,
                    percentage_text=f"%{int(((idx-1)/total_urls)*100)}"
                )
                
                driver.get(url)
                random_sleep(3, 5)
                
                try:
                    WebDriverWait(driver, 15).until(
                        lambda d: d.title and "LinkedIn" in d.title and len(d.title) > 12
                    )
                    self.call_update(status_text=f"Sayfa yüklendi, derin kaydırma yapılıyor: {url.split('/in/')[-1][:20]}")
                except:
                    with open(ERROR_LOG_PATH, "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                    results.append({"URL": url, "Durum": "Başarısız (Title Dönmedi / Sayfa Tam Yüklenemedi)"})
                    save_stat(url, "Engele Takıldı")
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
                    results.append({"URL": url, "Durum": "Engelleme/Boş Profil"})
                    save_stat(url, "Boş/Engelleme")
                    continue
                    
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
                save_stat(url, "Başarılı")
                
                self.call_update(
                    progress_val=idx/total_urls,
                    percentage_text=f"%{int((idx/total_urls)*100)}",
                    status_text=f"Başarılı İndirildi: {name} - Nefes alınıyor..."
                )
                
                if idx < len(urls):
                    time.sleep(random.randint(5, 10))

            driver.quit()
            
            # Excel'e İhraç
            os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
            df = pd.DataFrame(results)
            df.to_excel(OUTPUT_FILE, index=False)
            
            self.call_update(status_text="ZAFER! Tüm profiller veri tabanına işlendi.", text_color="#39d353")
            self.after(0, lambda: messagebox.showinfo("Operasyon Tamamlandı", f"{len(results)} profil başarıyla klasöre çıkarıldı:\n{OUTPUT_FILE}"))
            
        except Exception as e:
            self.call_update(status_text=f"HATA OLUŞTU: Kapatıldı", text_color="red")
            print("Traceback Hatası:", e)
        finally:
            self.after(0, lambda: self.start_button.configure(state="normal"))
            self.after(0, self.refresh_stats)

if __name__ == "__main__":
    app = AntigravityApp()
    app.mainloop()
