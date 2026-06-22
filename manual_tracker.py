import json
import pandas as pd
import os

def append_to_excel(data):
    filename = "Georgia_Middle_School_Staff_Manual.xlsx"
    cols = [
        'District', 'School', 'School Phone',
        'Principal Name', 'Principal Email', 'Principal Phone',
        'Vice Principal Name', 'Vice Principal Email', 'Vice Principal Phone',
        'Athletic Director Name', 'Athletic Director Email', 'Athletic Director Phone',
        'Head Football Coach Name', 'Head Football Coach Email', 'Head Football Coach Phone',
        'Head Basketball Coach Name', 'Head Basketball Coach Email', 'Head Basketball Coach Phone',
        'Head Baseball Coach Name', 'Head Baseball Coach Email', 'Head Baseball Coach Phone',
        'Head Volleyball Coach Name', 'Head Volleyball Coach Email', 'Head Volleyball Coach Phone'
    ]

    if os.path.exists(filename):
        df = pd.read_excel(filename)
    else:
        df = pd.DataFrame(columns=cols)

    # Create a DataFrame for the new row and concatenate
    new_df = pd.DataFrame([data])

    # Fill missing columns with N/A or empty strings
    for col in cols:
        if col not in new_df.columns:
            new_df[col] = "N/A" if "Email" in col else ""

    df = pd.concat([df, new_df], ignore_index=True)
    df.to_excel(filename, index=False)
    print(f"Appended {data['School']} to {filename}")

if __name__ == "__main__":
    with open('middle_schools.json', 'r') as f:
        schools = json.load(f)
        print(f"Loaded {len(schools)} schools.")
        print("First 3 schools to process:")
        for s in schools[:3]:
            print(f"- {s['school_name']} in {s['district_name']} (Phone: {s.get('phone')})")
