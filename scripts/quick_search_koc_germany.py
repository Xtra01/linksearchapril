import browser_cookie3
import requests
import json
import urllib.parse
import time
import os

# --- KONFİGÜRASYON ---
SEARCH_FOLDER = r"e:\Programming\linkedin_checker_april\germany_happen_search"
os.makedirs(SEARCH_FOLDER, exist_ok=True)
OUTPUT_JSON = os.path.join(SEARCH_FOLDER, "koc_germany_search_results.json")

def get_linkedin_cookies():
    print("Chrome çerezleri çekiliyor...")
    try:
        cj = browser_cookie3.chrome(domain_name='.linkedin.com')
        return cj
    except Exception as e:
        print(f"Çerez çekme hatası: {e}")
        return None

def main():
    cj = get_linkedin_cookies()
    if not cj:
        return

    csrf_token = ""
    for cookie in cj:
        if cookie.name == "JSESSIONID":
            csrf_token = cookie.value.strip('"')
            break

    if not csrf_token:
        print("LinkedIn JSESSIONID bulunamadı. Lütfen Chrome'da LinkedIn'e giriş yapın.")
        return

    print(f"CSRF Token bulundu: {csrf_token}")

    headers = {
        "accept": "application/vnd.linkedin.normalized+json+2.1",
        "accept-language": "en-US,en;q=0.9",
        "csrf-token": csrf_token,
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "x-li-lang": "en_US",
        "x-li-track": '{"clientVersion":"1.12.8732","osName":"web","timezoneOffset":3,"mpName":"voyager-web"}'
    }

    # Kullanıcı Filtreleri: Koç University mezunları + Belirli Lokasyonlar
    # Query: "Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")
    keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
    query_encoded = urllib.parse.quote(keywords)
    
    all_results = []
    max_pages = 5 # İlk bakışta kaç kişi var tespiti için 50 kişi yeterli (her sayfa 10 kişi)
    
    print(f"Arama başlatılıyor: {keywords}")

    for start in range(0, max_pages * 10, 10):
        # Voyager Search API URL (People Search)
        url = f"https://www.linkedin.com/voyager/api/graphql?variables=(start:{start},origin:GLOBAL_SEARCH_HEADER,query:(keywords:{query_encoded},flagshipSearchIntent:SEARCH_SRP,queryParameters:List((key:resultType,value:List(PEOPLE))),includeFiltersInResponse:false))&queryId=voyagerSearchDashClusters.b0928897b71bd00a5a7291755dcd64f0"
        
        try:
            resp = requests.get(url, headers=headers, cookies=cj, timeout=15)
            if resp.status_code != 200:
                print(f"Hata {resp.status_code}: {resp.text[:200]}")
                break
                
            data = resp.json()
            included = data.get("included", [])
            found_this_page = 0
            
            for item in included:
                if item.get("$type") == "com.linkedin.voyager.dash.search.EntityResultViewModel":
                    name = item.get("title", {}).get("text", "")
                    headline = item.get("primarySubtitle", {}).get("text", "")
                    location = item.get("secondarySubtitle", {}).get("text", "")
                    profile_urn = item.get("entityUrn", "")
                    
                    if name and not any(p["Name"] == name for p in all_results):
                        profile_id = profile_urn.split(":")[-1] if ":" in profile_urn else ""
                        all_results.append({
                            "Name": name,
                            "Headline": headline,
                            "Location": location,
                            "URL": f"https://www.linkedin.com/in/{profile_id}" if profile_id else "N/A"
                        })
                        found_this_page += 1
            
            print(f"Sayfa {start//10 + 1}: {found_this_page} yeni kişi bulundu.")
            if found_this_page == 0:
                break
                
            time.sleep(2) # Ban koruması için bekleme
            
        except Exception as e:
            print(f"Sorgu hatası: {e}")
            break

    print(f"\nToplam Bulunan Kişi Sayısı: {len(all_results)}")
    
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=4)
    
    print(f"Sonuçlar kaydedildi: {OUTPUT_JSON}")

if __name__ == "__main__":
    main()
