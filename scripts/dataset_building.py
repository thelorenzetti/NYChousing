import numpy as np
import pandas as pd


# helper functions for window filtering and grouping
def count_in_window(df,date_col,start,end):
    in_window = df[(df[date_col] >= start) & (df[date_col] < end)]
    return in_window.groupby('bbl').size()

def build_dataset(cutoff,hpd,pluto,violations,complaints):
    # past start months
    past_start_6m = cutoff - pd.DateOffset(months=6)
    past_start_12m = cutoff - pd.DateOffset(months=12)
    past_start_36m = cutoff - pd.DateOffset(months=36)


    # build buildings dataset
    buildings = hpd.merge(pluto, on='bbl', how='left')

    # label buildings for dateset
    future_end = cutoff + pd.DateOffset(months=12)
    future_c = violations[(violations['class'] == "C") & (violations['inspectiondate'] >= cutoff) & (violations['inspectiondate'] < future_end)]
    buildings['label'] = buildings['bbl'].isin(future_c['bbl']).astype(int)

    # class_c dataset
    class_c = violations[violations['class'] == "C"]

    # features: c_past_6m
    c_counts_6m = count_in_window(class_c,'inspectiondate',past_start_6m,cutoff)
    buildings['c_past_6m'] = buildings['bbl'].map(c_counts_6m).fillna(0)

    # features: c_past_12m
    c_counts_12m = count_in_window(class_c, 'inspectiondate',past_start_12m,cutoff)
    buildings['c_past_12m'] = buildings['bbl'].map(c_counts_12m).fillna(0)

    #features: c_past_36m
    c_counts_36m = count_in_window(class_c, 'inspectiondate',past_start_36m,cutoff)
    buildings['c_past_36m'] = buildings['bbl'].map(c_counts_36m).fillna(0)

    # features: b_past_12m
    b_counts_12m = count_in_window(class_c, 'inspectiondate',past_start_12m,cutoff)
    buildings['b_counts_12m'] = buildings['bbl'].map(b_counts_12m).fillna(0)

    # features: all_viol_12m
    viol_counts_12m = count_in_window(violations, 'inspectiondate',past_start_12m,cutoff)
    buildings['past_viol'] = buildings['bbl'].map(viol_counts_12m).fillna(0)

    complaints_counts_12m = count_in_window(complaints,'received_date',past_start_12m,cutoff)
    buildings['complaints_12m'] = buildings['bbl'].map(complaints_counts_12m).fillna(0)

    #features: heat water complaints
    heat_complaints = complaints[complaints['major_category'] == 'HEAT/HOT WATER']
    heat_complaints_12m = count_in_window(heat_complaints,'received_date',past_start_12m,cutoff)
    buildings['heat_complaints_12m'] = buildings['bbl'].map(heat_complaints_12m).fillna(0)

    # features: complaints_prev_12m and complaints_change
    two_years_back = cutoff - pd.DateOffset(months=24)

    prev_counts = count_in_window(complaints, 'received_date', two_years_back, past_start_12m)
    buildings['complaints_prev_12m'] = buildings['bbl'].map(prev_counts).fillna(0)

    buildings['complaints_change'] = buildings['complaints_12m'] - buildings['complaints_prev_12m']

    # feature: age
    buildings['age'] = cutoff.year - buildings['yearbuilt']
    buildings = buildings[~(buildings['age'] < 0)]
    buildings = buildings.drop(columns=['yearbuilt'])
    
    return buildings

# import datesets
pluto = pd.read_parquet("../data/processed/pluto.parquet", columns=['bbl','yearbuilt','numfloors','bldgarea'])
hpd = pd.read_parquet("../data/processed/hpd.parquet", columns=['bbl','boroid','legalclassa','legalstories'])
violations = pd.read_parquet("../data/processed/violations.parquet", columns=["bbl",'class','inspectiondate'])
complaints = pd.read_parquet("../data/processed/complaints.parquet")

years = [2021,2022,2023,2024,2025]

for year in years:
    cutoff = pd.Timestamp(f"{year}-01-01")
    curr_buildings = build_dataset(cutoff=cutoff,hpd=hpd,pluto=pluto,violations=violations,complaints=complaints)
    
    print(cutoff, len(curr_buildings), round(curr_buildings['label'].mean() * 100, 1), "%")
    curr_buildings.to_parquet(f"../data/processed/{year}.parquet",index=False)