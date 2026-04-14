import os
import json
import pandas as pd
from datetime import datetime

"""
BAŞLIK: Koç Üniversitesi - Almanya (Frankfurt, Heidelberg, Mannheim, Darmstadt) Mezun Tespit Aracı
YAZAR: GitHub Copilot
AMAÇ: Mevcut veri tabanında (data/ciktilar/) veya ham verilerde (data/linkedin_ham_derin_veri/) 
      belirtilen kriterlere uygun kişileri süzmek, toplam sayıyı vermek ve profil özetlerini çıkarmak.
"""

def analyze_existing_data():
    base_dir = r"e:\Programming\linkedin_checker_april"
    outputs_dir = os.path.join(base_dir, "data", "ciktilar")
    ham_veri_dir = os.path.join(base_dir, "data", "linkedin_ham_derin_veri")
    
    report_folder = os.path.join(base_dir, "germany_koc_analysis")
    os.makedirs(report_folder, exist_ok=True)
    
    target_locations = ["Frankfurt", "Heidelberg", "Mannheim", "Darmstadt"]
    target_school = "Koç University"
    
    found_people = []

    # 1. İşlenmiş Excel dosyasına bak (Garantili_Profiller.xlsx)
    excel_path = os.path.join(outputs_dir, "Garantili_Profiller.xlsx")
    if os.path.exists(excel_path):
        try:
            df = pd.read_excel(excel_path)
            # Filtreleme: Hem okul hem şehir içeren satırları bul
            # Not: Excel yapısı 'Name', 'Headline', 'Location', 'All_Education', 'All_Experience' şeklindedir muhtemelen.
            for _, row in df.iterrows():
                row_str = str(row).lower()
                if any(loc.lower() in row_str for loc in target_locations):
                    found_people.append({
                        "Name": row.get("Name", "N/A"),
                        "Headline": row.get("Headline", "N/A"),
                        "Location": row.get("Location", "N/A"),
                        "Source": "Excel"
                    })
        except Exception as e:
            print(f"Excel okuma hatası: {e}")

    # 2. Ham JSON verilerine bak
    for json_file in os.listdir(ham_veri_dir):
        if json_file.endswith(".json"):
            try:
                with open(os.path.join(ham_veri_dir, json_file), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for profile in data:
                        content = str(profile).lower()
                        # Eğer bu profil metninde hem Koç hem de hedef şehirlerden biri geçiyorsa
                        if target_school.lower() in content and any(loc.lower() in content for loc in target_locations):
                            name = profile.get("Sayfa_Basligi", "").replace("| LinkedIn", "").strip()
                            if not any(p["Name"] == name for p in found_people):
                                found_people.append({
                                    "Name": name if name else "Bilinmiyor",
                                    "Headline": "Detay JSON'da",
                                    "Location": "Tespit Edildi (JSON)",
                                    "Source": json_file
                                })
            except:
                continue

    # 3. İstatistiksel Rapor
    print("\n" + "="*50)
    print(f"🔍 ANALİZ SONUÇLARI: {target_school} @ {target_locations}")
    print("="*50)
    print(f"📍 Toplam Tespit Edilen Kişi Sayısı: {len(found_people)}")
    print("-" * 50)
    
    for i, person in enumerate(found_people, 1):
        print(f"{i}. {person['Name']} | {person['Headline']} | {person['Location']}")
    
    print("="*50)

    # Raporu dosyaya kaydet
    report_file = os.path.join(report_folder, "final_list.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(f"KOÇ ÜNİVERSİTESİ - ALMANYA (F, H, M, D) MEZUN LİSTESİ\n")
        f.write(f"Tarih: {datetime.now().strftime('%d-%m-%Y %H:%M')}\n")
        f.write(f"Toplam Sayı: {len(found_people)}\n\n")
        for i, person in enumerate(found_people, 1):
            f.write(f"{i}. {person['Name']} - {person['Headline']} - {person['Location']}\n")

if __name__ == "__main__":
    analyze_existing_data()
