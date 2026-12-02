import requests
import os
import pandas as pd
import io
import time

LIMIT = 200000
OFFSET = 0
MAX_TRIES = 5
# command for setting API key: export "NYC_APP_TOKEN"=7sqHvp70MPG37VowIgPc0j31J
# PLUTO DATASET URL
pluto_url_csv = 'https://data.cityofnewyork.us/resource/64uk-42ks.csv'
pluto_url_json = 'https://data.cityofnewyork.us/resource/64uk-42ks.json'

#VIOLATIONS DATASET URL
violations_url_csv = 'https://data.cityofnewyork.us/resource/wvxf-dwi5.csv'
violations_url_json = 'https://data.cityofnewyork.us/resource/wvxf-dwi5.json'

# COMPLAINTS DATASET URL
complaints_url_csv = 'https://data.cityofnewyork.us/resource/ygpa-z7cr.csv'
complaints_url_json = 'https://data.cityofnewyork.us/resource/ygpa-z7cr.json'

# HPD DATASETS URL
hpd_url_csv = 'https://data.cityofnewyork.us/resource/kj4p-ruqc.csv'
hpd_url_json = 'https://data.cityofnewyork.us/resource/kj4p-ruqc.json'

# Set the API token to retrieve info
token = os.environ.get("NYC_APP_TOKEN")
if token is None:
    raise ValueError("Input cannot be None")

# Data Coloumns
plutoCols = ["bbl","borocode","block","lot",
                    "yearbuilt","yearalter1","yearalter2","numfloors","unitsres","unitstotal","bldgarea","resarea",
                    "bldgclass","landuse","borough","zipcode","cd","latitude","longitude","ownertype","ownername"]

violationsCols = ["bbl","violationid","class","inspectiondate","novissueddate","currentstatus","novdescription"]

complaintsCols = ["complaint_id","problem_id","bbl", "building_id", "received_date", "major_category",
                  "minor_category", "type", "complaint_status", "problem_status", "latitude", "longitude",]

hpdCols = [] # I wanna use all 23 columns

def download_datasets(cols, limit, offset, order,url_csv,url_json, where=None ):
    params = {
    "$select":",".join(cols) if cols else None,
    "$limit": limit,
    "$offset": offset,
    "$order":order,
    "$where":where,
    }
    # Retrieve total number of rows from dataset
    response = requests.get(url_json, params={"$select":"count(*)","$where":where},timeout=300)
    data = response.json()
    total_rows = int(data[0]["count"])

    pgs = []
    print(f"Total Number of Rows: {total_rows}")
    for i in range(total_rows):
        # Get Response from NYC website and check if anything went wrong
        for tries in range(MAX_TRIES):
            try:
                response = requests.get(url_csv, params,headers={"X-App-Token":token},timeout=300)
                response.raise_for_status()
                break
            except requests.exceptions.RequestException as err:
                print(f"Unexpected error, attempt {tries}: {err}")
                time.sleep(10)
        else:
            print("Retries failed, quitting....")
            
        # read the CSV file
        page = pd.read_csv(io.StringIO(response.text), dtype=str)
        
        # check if DataFrame is empty
        if page.empty:
            break

        pgs.append(page)

        #update the offset
        params['$offset']  += len(page)
        print(f"Page: {len(pgs)} / OFFSET: {params['$offset']} /  Len Page: {len(page)}")

    df = pd.concat(pgs, ignore_index=True)
    print(len(df),df["buildingid"].duplicated().sum() == 0)

    return df


# RUN AND SAVE PLUTO DATASET
#plutoDF = download_datasets(cols=plutoCols,limit=LIMIT,offset=OFFSET,order=":id",url_csv=pluto_url_csv,url_json=pluto_url_json)
#plutoDF.to_parquet("../data/raw/pluto.parquet", index=False)

# RUN AND SAVE VIOLATIONS DATASET
# violationsDF = download_datasets(cols=violationsCols,limit=LIMIT,offset=OFFSET,order=":id",url_csv=violations_url_csv,url_json=violations_url_json,where="inspectiondate >= '2018-01-01'")
# violationsDF.to_parquet("../data/raw/violations.parquet", index=False)

# RUN AND SAVE COMPLAINTS DATASET
# complaintsDF = download_datasets(cols=complaintsCols,limit=LIMIT,offset=OFFSET,order=":id",url_csv=complaints_url_csv,url_json=complaints_url_json,where="received_date >= '2018-01-01'")
# complaintsDF.to_parquet("../data/raw/complaints.parquet", index=False)

# RUN AND SAVE HPD BUILDINGS DATASET
# hpdDF = download_datasets(cols=None,limit=LIMIT,offset=OFFSET,order=":id",url_csv=hpd_url_csv,url_json=hpd_url_json)
# hpdDF.to_parquet("../data/raw/hpd.parquet",index=False)