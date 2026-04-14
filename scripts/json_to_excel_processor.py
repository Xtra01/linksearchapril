import json
import pandas as pd
import re
import os

"""
LinkedIn Ham Profil Çıktı İşleyicisi
Bu dosya tarayıcıdan (Console) indirdiğiniz 'linkedin_ham_derin_veri.json'
içindeki o karmaşık HTML metin yığınlarını alır, okitlenecek olan saf ve
pırıl pırıl bir veriye dönüştürür.
"""

def parse_top_card(text):
    """ Profilin en üst kısmından (Top Card) detay ayıklama. """
    if not text: return {"Name": "", "Headline": "", "Location": ""}
    # Gereksiz sistem satırlarını at
    lines = [L.strip() for L in text.split('\n') if L.strip() and "logo" not in L.lower() and "profile" not in L.lower() and "badge" not in L.lower()]
    
    return {
        "Name": lines[0] if len(lines) > 0 else "",
        "Headline": lines[1] if len(lines) > 1 else "",
        # Genellikle kişinin lokasyonu 3. veya 4. satırda yazar
        "Location": lines[2] if len(lines) > 2 else "" 
    }

def clean_section(text, keyword):
    """ 
    Bölümün altındaki ham yazıları yan yana ( | ) ayrılmış hale getirir. 
    Bu sayede Excel hücresi devasa şekilde şişmez ve 'CTRL+F' ile 
    'Geçmiş şirketlerde X şirketi var mı?' araması kolayca yapılabilir.
    """
    if not text: return ""
    lines = [L.strip() for L in text.split('\n') if L.strip() and L.strip() != keyword and L.strip() != "Show all"]
    return " | ".join(lines)

def process_file():
    target_json = 'linkedin_ham_derin_veri.json'
    
    if not os.path.exists(target_json):
        print(f"HATA: '{target_json}' çalışma dizininde (aynı klasörde) bulunamadı!")
        print("Lütfen Console scriptini çalıştırıp JSON dosyasını indirdiğinizden ve bu klasöre koyduğunuzdan emin olun.")
        return

    try:
        with open(target_json, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"JSON Okuma Hatası: {e}")
        return

    processed = []
    for row in data:
        # İsim, şirket ve lokasyon kısımlarını böl
        topInfo = parse_top_card(row.get('Raw_TopCard', ''))
        
        # Deneyimleri ayrı bir değişkene al (Geçmiş şirket sorgulaması için)
        experiences = clean_section(row.get('Raw_Experience', ''), 'Experience')
        
        # Filtreleme mantığı: Kullanıcı bu DataFrame üzerinde şu sorguyu yapabilir:
        # "Experience metninin içinde 'Microsoft' geçenleri getir" 
        # Böylece hem şu anki ('Current') hem de geçmiş ('Past') şirket analiz edilmiş olur.
        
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
            "Bot Durumu": row.get('Durum', '')
        })

    # Pandas ile Excel'e bas
    df = pd.DataFrame(processed)
    output_name = 'Temizlenmis_Derin_Profiller.xlsx'
    df.to_excel(output_name, index=False)
    
    print(f"BAŞARILI! Toplam {len(processed)} kişi temizlendi ve '{output_name}' dosyasına aktarıldı.")
    print("Mevcut veriler içinden 'Geçmiş şirketlerde X çalışanları' var mı diye Excel'de 'Tüm Deneyim' kolonunda aramalar yapabilirsiniz.")

if __name__ == "__main__":
    process_file()
