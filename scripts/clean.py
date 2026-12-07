import pandas as pd
import numpy as np
import gc

# Number of total rows before (cleaned_pluto): 858312
# Total Number Rows (cleaned_pluto) after cleaning: 858312
# Total Rows (before hpd filter) cleaned_hpd: 362102
# Total Rows (after hpd filter) cleaned_hpd: 332830
# Total Rows before clean (cleaned_complaints): 6428562
# Total Rows after clean (cleaned_complaints): 6305156
# Total Rows before (cleaned_violations): 7001366
# Total Rows after (cleaned_violations): 6916507

# needs update
# PLUTO kept 100%
# HPD kept 97.2%
# Complaints kept 98.1%
# Violations kept 98.8%

# clean the hpd dataframe
def clean_hpd(hpd,cleaned_pluto):

    cleaned_hpd =  hpd[(hpd['lifecycle'] == 'Building') & (hpd['managementprogram'] == 'PVT')].copy()
    print(f"Total Rows (before hpd filter) cleaned_hpd: {cleaned_hpd.shape[0]}")
    # convert boro, block and lot to strings
    cleaned_hpd = cleaned_hpd.astype({"boroid":str, "block":str, "lot":str})

    # build the bbl
    cleaned_hpd['block'] = cleaned_hpd['block'].str.zfill(5)
    cleaned_hpd['lot'] = cleaned_hpd['lot'].str.zfill(4)

    cleaned_hpd['bbl'] = cleaned_hpd['boroid'] + cleaned_hpd['block'] + cleaned_hpd['lot']
    assert(cleaned_hpd['bbl'].str.len() == 10).all() # make sure bbl matches 10 char or throw an error

    # Convert legalclassa, legalclassb and legalstories to numeric
    cleaned_hpd['legalclassa'] = pd.to_numeric(cleaned_hpd['legalclassa'], errors='coerce')
    cleaned_hpd['legalclassb'] = pd.to_numeric(cleaned_hpd['legalclassb'], errors='coerce')
    cleaned_hpd['legalstories'] = pd.to_numeric(cleaned_hpd['legalstories'], errors='coerce')

    mask = cleaned_hpd['bbl'].isin(cleaned_pluto['bbl'])
    cleaned_hpd = cleaned_hpd[mask]

    # Collapse to one row per BBL (tax lot)
    cleaned_hpd = cleaned_hpd.groupby('bbl').agg(
        boroid=('boroid', 'first'),
        legalclassa=('legalclassa', 'sum'),
        legalclassb=('legalclassb', 'sum'),
        legalstories=('legalstories', 'max'),
        n_buildings=('buildingid', 'size'),
    ).reset_index()

    print(f"Total Rows (after hpd filter) cleaned_hpd: {cleaned_hpd.shape[0]}")

    return cleaned_hpd

# Clean the complaints dataframe
def clean_complaints(complaints,cleaned_hpd):
    print(f"Total Rows before clean (cleaned_complaints): {complaints.shape[0]}")
    mask = complaints['bbl'].isin(cleaned_hpd['bbl'])
    cleaned_complaints = complaints[mask].copy()

    # convert received date to be actual datetime
    cleaned_complaints['received_date'] = pd.to_datetime(cleaned_complaints['received_date'], errors="coerce")
    #complaints['received_date'].dt.year.value_counts().sort_index()
    print(f"Total Rows after clean (cleaned_complaints): {cleaned_complaints.shape[0]}")
    return cleaned_complaints

# clean the violations dataframe
def clean_violations(violations, cleaned_hpd):
    cleaned_violations = violations.copy()
    print(f"Total Rows before (cleaned_violations): {cleaned_violations.shape[0]}")

    cleaned_violations['inspectiondate'] = pd.to_datetime(cleaned_violations['inspectiondate'], errors='coerce')
    cleaned_violations['novissueddate'] = pd.to_datetime(cleaned_violations['novissueddate'], errors='coerce')

    mask = cleaned_violations['bbl'].isin(cleaned_hpd['bbl'])
    cleaned_violations = cleaned_violations[mask]

    print(f"Total Rows after (cleaned_violations): {cleaned_violations.shape[0]}")
    return cleaned_violations

# clean the pluto dataframe
def clean_pluto(pluto):
    cleaned_pluto = pluto.copy()
    print(f"Number of total rows before (cleaned_pluto): {cleaned_pluto.shape[0]}")

    # Strip BBL to 10 characters
    cleaned_pluto['bbl'] = cleaned_pluto['bbl'].str.split('.').str[0]

    num_cols = ["yearbuilt", "yearalter1", "yearalter2", "numfloors",
                "unitsres", "unitstotal", "bldgarea", "resarea",
                "latitude", "longitude"]

    # Loop through all the cols and convert to numeric
    for cols in num_cols:
        cleaned_pluto[cols] = pd.to_numeric(cleaned_pluto[cols], errors='coerce')

    # make all the yearbuilt == 0 to np.na
    cleaned_pluto['yearbuilt'] = cleaned_pluto['yearbuilt'].replace(0, np.nan)
    cleaned_pluto.loc[cleaned_pluto['yearbuilt'] < 1800, 'yearbuilt'] = np.nan

    assert(cleaned_pluto['bbl'].str.len() == 10).all()
    print(f"Total Number Rows (cleaned_pluto) after cleaning: {cleaned_pluto.shape[0]}")

    return cleaned_pluto

# Read in all files that need cleaning


# Call the cleaning functions
# call garbage collector because storing all the datasets in memory crashed my laptop

# pluto = pd.read_parquet("../data/raw/pluto.parquet")
# cleaned_pluto = clean_pluto(pluto)
# del pluto
# gc.collect()

# hpd = pd.read_parquet("../data/raw/hpd.parquet")
# cleaned_hpd = clean_hpd(hpd,cleaned_pluto)
# cleaned_hpd.to_parquet("../data/processed/hpd.parquet", index=False)
# del hpd
# gc.collect()

# cleaned_pluto = cleaned_pluto[cleaned_pluto['bbl'].isin(cleaned_hpd['bbl'])]
# cleaned_pluto.to_parquet("../data/processed/pluto.parquet", index=False)
# del cleaned_pluto
# gc.collect()

# complaints = pd.read_parquet("../data/raw/complaints.parquet")
# cleaned_complaints = clean_complaints(complaints,cleaned_hpd)
# cleaned_complaints.to_parquet("../data/processed/complaints.parquet", index=False)
# del complaints, cleaned_complaints
# gc.collect()

# violations = pd.read_parquet("../data/raw/violations.parquet")
# cleaned_violations = clean_violations(violations,cleaned_hpd)
# cleaned_violations.to_parquet("../data/processed/violations.parquet", index=False)
# del violations, cleaned_violations
# gc.collect()