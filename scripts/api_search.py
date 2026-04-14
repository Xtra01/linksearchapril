import browser_cookie3
import requests
import json
import urllib.parse
from bs4 import BeautifulSoup
import os

OUTPUT_JSON = r"e:\Programming\linkedin_checker_april\almanya_mezun_filtresi\linkedin_arama_sonuclari_all.json"

def main():
    print("Extracting Chrome cookies...")
    try:
        cj = browser_cookie3.chrome()
    except Exception as e:
        print("Could not extract cookies:", e)
        return

    # Extract CSRF token
    csrf_token = ""
    for cookie in cj:
        if cookie.name == "JSESSIONID" and cookie.domain == ".linkedin.com":
            csrf_token = cookie.value.strip('"')
            break

    if not csrf_token:
        print("No LinkedIn JSESSIONID token found. Are you logged into LinkedIn on Chrome?")
        return

    print("CSRF Token found:", csrf_token)
    
    headers = {
        "accept": "application/vnd.linkedin.normalized+json+2.1",
        "accept-language": "en-US,en;q=0.9",
        "csrf-token": csrf_token,
        "sec-ch-ua": '"Google Chrome";v="113", "Chromium";v="113", "Not-A.Brand";v="24"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36",
        "x-li-lang": "en_US",
        "x-li-page-instance": "urn:li:page:d_flagship3_search_srp_all;dummy",
        "x-li-track": '{"clientVersion":"1.12.8732","mpVersion":"1.12.8732","osName":"web","timezoneOffset":3,"timezone":"Europe/Istanbul","deviceFormFactor":"DESKTOP","mpName":"voyager-web","displayDensity":1,"displayWidth":1920,"displayHeight":1080}'
    }

    # "Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")
    keywords = '"Koç University" AND ("Frankfurt" OR "Heidelberg" OR "Mannheim" OR "Darmstadt")'
    query = urllib.parse.quote(keywords)
    
    all_people = []
    
    for start in range(0, 1000, 10):
        url = f"https://www.linkedin.com/voyager/api/graphql?variables=(start:{start},origin:GLOBAL_SEARCH_HEADER,query:(keywords:{query},flagshipSearchIntent:SEARCH_SRP,queryParameters:List((key:resultType,value:List(PEOPLE))),includeFiltersInResponse:false))&queryId=voyagerSearchDashClusters.b0928897b71bd00a5a7291755dcd64f0"
        
        try:
            resp = requests.get(url, headers=headers, cookies=cj, timeout=10)
            if resp.status_code != 200:
                print(f"API Error {resp.status_code}: {resp.text[:200]}")
                break
                
            data = resp.json()
            
            # Very primitive parsing for GraphQL search clusters
            elements = data.get("included", [])
            found_in_page = 0
            for item in elements:
                if item.get("$type") == "com.linkedin.voyager.dash.search.EntityResultViewModel":
                    title = item.get("title", {}).get("text", "")
                    subtitle = item.get("primarySubtitle", {}).get("text", "")
                    location = item.get("secondarySubtitle", {}).get("text", "")
                    urn = item.get("entityUrn", "")
                    
                    if title and not any(p["Isim"] == title for p in all_people):
                        all_people.append({
                            "Isim": title,
                            "Unvan": subtitle,
                            "Konum": location,
                            "URL": "https://www.linkedin.com/in/" + urn.split(":")[-1] if ":" in urn else ""
                        })
                        found_in_page += 1
            
            print(f"Page start {start}: found {found_in_page} people.")
            if found_in_page == 0:
                print("No more people found. Stopping pagination.")
                break
                
            time.sleep(2)
        except Exception as e:
            print("Request failed:", e)
            break
            
    print(f"Total extracted: {len(all_people)}")
    
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_people, f, ensure_ascii=False, indent=4)
        
if __name__ == "__main__":
    main()
