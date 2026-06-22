import json
import re
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import time
import os

with open('middle_schools.json', 'r') as f:
    schools = json.load(f)

# Load existing results to avoid reprocessing
if os.path.exists("Georgia_Middle_School_Staff_Partial.xlsx"):
    df_existing = pd.read_excel("Georgia_Middle_School_Staff_Partial.xlsx")
    existing_schools = set(df_existing['School'].tolist())
    results = df_existing.to_dict('records')
else:
    existing_schools = set()
    results = []

remaining_schools = [s for s in schools if s['school_name'] not in existing_schools]
print(f"Already processed {len(existing_schools)}. Remaining: {len(remaining_schools)}")

def extract_contacts_with_context(text):
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    bad_ends = ('.png', '.jpg', '.jpeg', '.gif', '.css', '.js', '.webp', '.pdf', 'example.com')
    emails = list(set([e for e in emails if not e.lower().endswith(bad_ends)]))

    roles = {
        'principal': '', 'vice_principal': '', 'athletic_director': '',
        'football': '', 'basketball': '', 'baseball': '', 'volleyball': ''
    }

    text_lower = text.lower()
    unassigned = []
    for email in emails:
        idx = text_lower.find(email.lower())
        if idx == -1:
            continue

        start = max(0, idx - 150)
        context = text_lower[start:idx]

        assigned = False
        if 'principal' in context and not 'vice' in context and not 'assistant' in context:
            if not roles['principal']: roles['principal'] = email; assigned = True
        elif 'vice principal' in context or 'assistant principal' in context:
            if not roles['vice_principal']: roles['vice_principal'] = email; assigned = True
        elif 'athletic director' in context or 'athletics' in context:
            if not roles['athletic_director']: roles['athletic_director'] = email; assigned = True
        elif 'football' in context and 'coach' in context:
            if not roles['football']: roles['football'] = email; assigned = True
        elif 'basketball' in context and 'coach' in context:
            if not roles['basketball']: roles['basketball'] = email; assigned = True
        elif 'baseball' in context and 'coach' in context:
            if not roles['baseball']: roles['baseball'] = email; assigned = True
        elif 'volleyball' in context and 'coach' in context:
            if not roles['volleyball']: roles['volleyball'] = email; assigned = True

        if not assigned:
            unassigned.append(email)

    return roles, unassigned

def process_school(school):
    school_name = school['school_name']
    district_name = school['district_name']
    base_info = {
        'District': district_name, 'School': school_name, 'School Phone': school.get('phone', ''),
        'Principal Name': '', 'Principal Email': '', 'Principal Phone': '',
        'Vice Principal Name': '', 'Vice Principal Email': '', 'Vice Principal Phone': '',
        'Athletic Director Name': '', 'Athletic Director Email': '', 'Athletic Director Phone': '',
        'Head Football Coach Name': '', 'Head Football Coach Email': '', 'Head Football Coach Phone': '',
        'Head Basketball Coach Name': '', 'Head Basketball Coach Email': '', 'Head Basketball Coach Phone': '',
        'Head Baseball Coach Name': '', 'Head Baseball Coach Email': '', 'Head Baseball Coach Phone': '',
        'Head Volleyball Coach Name': '', 'Head Volleyball Coach Email': '', 'Head Volleyball Coach Phone': '',
        'Contact Form Fallback': ''
    }

    query = f"{school_name} {district_name} Georgia staff directory principal athletic director coaches"

    try:
        # DDGS API sometimes fails or rate limits. We will add a small retry block.
        for _ in range(2):
            try:
                with DDGS() as ddgs:
                    search_res = list(ddgs.text(query, max_results=2))
                break
            except:
                time.sleep(2)
                search_res = []

        all_text = ""
        contact_url = ""
        for r in search_res:
            all_text += r.get('body', '') + " "
            if 'contact' in r.get('href', '').lower():
                contact_url = r.get('href')

            try:
                resp = requests.get(r['href'], timeout=4, headers={'User-Agent': 'Mozilla/5.0'})
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, 'html.parser')
                    all_text += soup.get_text(separator=' ') + " "
            except:
                pass

        roles, unassigned = extract_contacts_with_context(all_text)

        base_info['Principal Email'] = roles['principal']
        base_info['Vice Principal Email'] = roles['vice_principal']
        base_info['Athletic Director Email'] = roles['athletic_director']
        base_info['Head Football Coach Email'] = roles['football']
        base_info['Head Basketball Coach Email'] = roles['basketball']
        base_info['Head Baseball Coach Email'] = roles['baseball']
        base_info['Head Volleyball Coach Email'] = roles['volleyball']

        if unassigned:
            base_info['Contact Form Fallback'] = ", ".join(unassigned[:10])
        else:
            base_info['Contact Form Fallback'] = contact_url

    except Exception as e:
        pass

    return base_info

if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(process_school, s): s for s in remaining_schools}
        for i, future in enumerate(as_completed(futures)):
            try:
                res = future.result()
                results.append(res)
                if (i+1) % 20 == 0:
                    print(f"Processed {i+1}/{len(remaining_schools)}")
                    pd.DataFrame(results).to_excel("Georgia_Middle_School_Staff_Partial.xlsx", index=False)
            except Exception as e:
                pass

    df = pd.DataFrame(results)
    df.to_excel("Georgia_Middle_School_Staff.xlsx", index=False)
    print("Done generating Excel file for all schools.")
