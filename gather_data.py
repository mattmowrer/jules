import requests
import json
import pandas as pd
import time
import re
from bs4 import BeautifulSoup
from ddgs import DDGS
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_ga_districts():
    print("Fetching Georgia districts...")
    # State FIPS for Georgia is 13
    url = "https://educationdata.urban.org/api/v1/school-districts/ccd/directory/2021/?fips=13"
    districts = []

    while url:
        try:
            response = requests.get(url, timeout=15)
            data = response.json()
            districts.extend(data.get('results', []))
            url = data.get('next')
        except Exception as e:
            print(f"Error fetching districts: {e}")
            break

    print(f"Total districts found: {len(districts)}")

    # Filter out districts with None enrollment, or 0 enrollment
    valid_districts = [d for d in districts if d.get('enrollment') is not None and d.get('enrollment') > 0]

    # Sort by enrollment descending
    valid_districts.sort(key=lambda x: x['enrollment'], reverse=True)

    # Top 60% of districts
    top_60_percent_count = int(len(valid_districts) * 0.6)
    top_districts = valid_districts[:top_60_percent_count]

    print(f"Top 60% count: {len(top_districts)} districts")
    return top_districts


def get_middle_schools(districts):
    schools = []
    print("Fetching middle schools for top districts...")

    # We will use ThreadPoolExecutor to speed this up
    def fetch_schools_for_district(district):
        leaid = district['leaid']
        lea_name = district['lea_name']
        url = f"https://educationdata.urban.org/api/v1/schools/ccd/directory/2021/?leaid={leaid}"
        district_schools = []
        while url:
            try:
                res = requests.get(url, timeout=15).json()
                results = res.get('results', [])
                for s in results:
                    # school_level 2 corresponds to Middle School in CCD data
                    if s.get('school_level') == 2:
                        district_schools.append({
                            'district_name': lea_name,
                            'school_name': s['school_name'],
                            'school_id': s['school_id'],
                            'phone': s.get('phone', '')
                        })
                url = res.get('next')
            except Exception as e:
                print(f"Error fetching schools for {lea_name}: {e}")
                break
        return district_schools

    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_district = {executor.submit(fetch_schools_for_district, d): d for d in districts}
        for future in as_completed(future_to_district):
            try:
                district_schools = future.result()
                schools.extend(district_schools)
            except Exception as e:
                print(f"District fetch generated an exception: {e}")

    print(f"Total middle schools found: {len(schools)}")
    return schools


if __name__ == "__main__":
    top_districts = get_ga_districts()
    middle_schools = get_middle_schools(top_districts)
    with open("middle_schools.json", "w") as f:
        json.dump(middle_schools, f)
    print(f"Saved {len(middle_schools)} middle schools to JSON.")
