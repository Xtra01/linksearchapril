import os
import json
import pandas as pd
from datetime import datetime

"""
BAŞLIK: Koç Üniversitesi - Almanya (Frankfurt, Heidelberg, Mannheim, Darmstadt) Mezun Tespit Aracı
YAZAR: GitHub Copilot
"""

def analyze_all_data():
    base_dir = r"e:\Programming\linkedin_checker_april"
    outputs_dir = os.path.join(base_dir, "data", "ciktilar")
    ham_veri_dir = os.path.join(base_dir, "data", "linkedin_ham_derin_veri")
    
    report_folder = os.path.join(base_dir, "germany_koc_analysis")
    os.makedirs(report_folder, exist_ok=True)
    
    # Kriterleri esneterek arama yap (case-insensitive ve her bir şehir için ayrı kontrol)
    cities = ["frankfurt", "heidelberg", "mannheim", "darmstadt"]
    school = "koç" # Koç veya Koc

    found_people = []

    # 1. İşlenmiş Excel dosyasına bak (Garantili_Profiller.xlsx)
    excel_path = os.path.join(outputs_dir, "Garantili_Profiller.xlsx")
    if os.path.exists(excel_path):
        try:
            df = pd.read_excel(excel_path)
            for _, row in df.iterrows():
                row_text = " ".join([str(v) for v in row.values]).lower()
                # Eğer satırda hem "koç/koc" hem de hedef şehirlerden biri geçiyorsa
                if (school in row_text or "koc" in row_text) and any(city in row_text for city in cities):
                    name = row.get("Name", "Belirsiz")
                    if not any(p["Name"] == name for p in found_people):
                        found_people.append({
                            "Name": name,
                            "Headline": row.get("Headline", "N/A"),
                            "Location": row.get("Location", "N/A"),
                            "Source": "Excel (Garantili_Profiller.xlsx)"
                        })
        except Exception as e:
            print(f"Excel Hatası: {e}")

    # 2. Ham JSON verilerine bak (Derin Tarama Dosyaları)
    # Bu dosyalar profil detaylarını (deneyim/eğitim) HTML metni olarak tutar.
    for json_file in os.listdir(ham_veri_dir):
        if json_file.endswith(".json"):
            try:
                with open(os.path.join(ham_veri_dir, json_file), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for profile in data:
                        content_str = str(profile).lower()
                        # Eğer bu profil metninde hem "Koç" hem de şehirlerden biri geçiyorsa
                        if (school in content_str or "koc university" in content_str) and any(city in content_str for city in cities):
                            name_raw = profile.get("Sayfa_Basligi", "").replace("| LinkedIn", "").strip()
                            if not name_raw:
                                name_raw = profile.get("Profil_URL", "Bilinmeyen Profil")
                            
                            if not any(p["Name"] == name_raw for p in found_people):
                                found_people.append({
                                    "Name": name_raw,
                                    "Headline": "Detay JSON'da (Ham Veri)",
                                    "Location": "Almanya (Tespit Edildi)",
                                    "Source": f"Ham Veri ({json_file})"
                                })
            except:
                continue

    # 3. İstatistiksel Rapor ve Çıktı
    print("\n" + "="*70)
    print(f"🔍 KOÇ ÜNİVERSİTESİ - ALMANYA (F, H, M, D) MEZUN LİSTESİ")
    print("="*70)
    print(f"📍 Toplam Tespit Edilen Kişi Sayısı: {len(found_people)}")
    print("-" * 70)
    
    if not found_people:
        print("Mevcut veritabanında (Excel ve JSON) kriterlere uygun kişi bulunamadı.")
    else:
        for i, person in enumerate(found_people, 1):
            print(f"{i}. {person['Name']} | {person['Headline']} | {person['Location']} ({person['Source']})")
    
    print("="*70)

    # Raporu dosyaya kaydet
    report_file = os.path.join(report_folder, "final_list_all_data.txt")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(f"KOÇ ÜNİVERSİTESİ - ALMANYA (F, H, M, D) MEZUN LİSTESİ\n")
        f.write(f"Tarih: {datetime.now().strftime('%d-%m-%Y %H:%M')}\n")
        f.write(f"Toplam Sayı: {len(found_people)}\n\n")
        if found_people:
            for i, person in enumerate(found_people, 1):
                f.write(f"{i}. {person['Name']} - {person['Headline']} - {person['Location']} (Source: {person['Source']})\n")
        else:
            f.write("Kriterlere uygun kişi bulunamadı.\n")

    # JSON Olarak da Kaydet (Daha sonra kullanılmak üzere)
    with open(os.path.join(report_folder, "final_data.json"), "w", encoding="utf-8") as f:
        json.dump(found_people, f, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    analyze_all_data()
