import json
import pandas as pd
import os

# İlgili JSON dosyasının bulunduğu tam yol
JSON_PATH = r"c:\Users\ekdegirmenci\OneDrive - Koc Universitesi\Coding\linkedin_checker_april\data\linkedin_ham_derin_veri\linkedin_ham_derin_veri.json"
OUTPUT_DIR = r"c:\Users\ekdegirmenci\OneDrive - Koc Universitesi\Coding\linkedin_checker_april\data"
OUTPUT_EXCEL = os.path.join(OUTPUT_DIR, "Temizlenmis_Derin_Profiller.xlsx")

def parse_top_card(text):
    if not text: return {"Name": "", "Headline": "", "Location": ""}
    # 'Logo' veya 'profile' barındıran LinkedIn sistem etiketlerini dışla
    lines = [L.strip() for L in text.split('\n') if L.strip() and "logo" not in L.lower() and "profile" not in L.lower() and "badge" not in L.lower() and "connections" not in L.lower()]
    
    name = lines[0] if len(lines) > 0 else ""
    headline = lines[1] if len(lines) > 1 else ""
    location = lines[2] if len(lines) > 2 else "" 
    return {"Name": name, "Headline": headline, "Location": location}

def clean_section(text, keyword):
    if not text: return ""
    lines = [L.strip() for L in text.split('\n') if L.strip() and L.strip() != keyword and L.strip() != "Show all"]
    
    # Çok tekrar eden gereksiz LinkedIn buton metinlerini ele
    lines = [L for L in lines if not any(x in L for x in ["Show all", "experiences", "certifications", "skills"])]
    return " | ".join(lines)

def process_data():
    if not os.path.exists(JSON_PATH):
        print(f"HATA: '{JSON_PATH}' Yolu bulunamadı!")
        return

    try:
        with open(JSON_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Hata: {e}")
        return

    processed = []
    for row in data:
        # İsim, şirket ve lokasyon kısımlarını böl
        topInfo = parse_top_card(row.get('Raw_TopCard', ''))
        
        # Deneyimleri tamamen ayıkla (Geçmiş şirket sorgulaması için)
        experiences = clean_section(row.get('Raw_Experience', ''), 'Experience')
        
        processed.append({
            "Profil URL": row.get('Profil_URL', ''),
            "İsim": topInfo['Name'],
            "Unvan / Başlık": topInfo['Headline'],
            "Şehir / Konum": topInfo['Location'],
            "Hakkında Özet": clean_section(row.get('Raw_About', ''), 'About'),
            "Tüm Deneyim (Şu an & Geçmiş)": experiences,
            "Eğitim Hayatı": clean_section(row.get('Raw_Education', ''), 'Education'),
            "Sertifikalar": clean_section(row.get('Raw_Licenses', ''), 'Licenses & certifications'),
            "Yetenekler": clean_section(row.get('Raw_Skills', ''), 'Skills'),
            "Tarayıcı Durumu": row.get('Durum', '')
        })

    # Veriyi Excel formatına çevirme
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df = pd.DataFrame(processed)
    
    try:
        df.to_excel(OUTPUT_EXCEL, index=False)
        print(f"BAŞARILI! TOPLAM {len(processed)} KİŞİ ANALİZ EDİLDİ.")
        print(f"Kusursuz Excel Tablonuz şuraya kaydedildi:\n{OUTPUT_EXCEL}")
    except Exception as e:
        print(f"Excel'e yazarken hata oluştu: {e}")

if __name__ == "__main__":
    process_data()
