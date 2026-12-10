# Before the Heat Goes Out: Predicting Hazardous Housing Violations in NYC

CS 439 Introduction to Data Science, Fall 2026 · Pedro Lorenzetti (phl29)

This project predicts which privately owned NYC residential buildings will receive a Class C
(immediately hazardous) housing code violation in the next 12 months, using public NYC Open Data.
It compares a past-violations baseline, logistic regression and LightGBM with rolling validation.
The full write-up is in `housing_project_report.pdf`.

## Folder structure

<!--Pedro Lorenzetti-->

```
housing_project/
├── README.md
├── requirements.txt
├── housing_project_report.pdf
├── scripts/
│   ├── <downloads.py>        # 1. download raw data from the NYC Open Data API
│   ├── <02_clean.py>         # 2. clean and join the four datasets
│   ├── <features file>       # 3. build one feature table per cutoff year (2021-2025)
│   └── <modeling.py>         # 4. baseline, logistic regression, LightGBM, results and charts
├── notebooks/
│   ├── <01_explore.ipynb>    # data exploration used to make cleaning decisions
│   └── <02_charts.ipynb>        # EDA charts used in the report
|   └── <03_features.ipynb>   # feature exploration
|   └── <04_modeling.ipynb>   # used for modeling tweaks/exploration
├── data/
│   ├── raw/                  # created by step 1 (not included, see "Data")
│   └── processed/            # created by steps 2 and 3
├── figures/                  # charts used in the report
└── results/                  # model comparison table (CSV)
```

## Setup

Requires Python 3.11.

```bash
conda create -n housing_project python=3.11
conda activate housing_project
pip install -r requirements.txt
```

### NYC Open Data app token (API key)

The download script works without a token, but large downloads are throttled heavily without one.

1. Create a free account at https://data.cityofnewyork.us
2. Go to your profile, then **Developer Settings**, and create an **App Token**
3. Set it in the terminal before running the download script:

```bash
export NYC_APP_TOKEN=your_token_here      # Mac/Linux
set NYC_APP_TOKEN=your_token_here         # Windows Command Prompt
```

## Data

All data is public NYC Open Data:

| Dataset | ID | Link |
| --- | --- | --- |
| HPD Housing Maintenance Code Violations | wvxf-dwi5 | https://data.cityofnewyork.us/d/wvxf-dwi5 |
| HPD Complaints and Problems | ygpa-z7cr | https://data.cityofnewyork.us/d/ygpa-z7cr |
| Buildings Subject to HPD Jurisdiction | kj4p-ruqc | https://data.cityofnewyork.us/d/kj4p-ruqc |
| PLUTO | 64uk-42ks | https://data.cityofnewyork.us/d/64uk-42ks |

The data is too large for Codebench (violations and complaints are several million rows each).
There are two ways to get it:

- **Option A, download the processed files (fastest):** download the `processed` folder from
  <https://drive.google.com/drive/folders/1CKqAYaXhZujY5d9acVwalqWe31324WRS?usp=sharing> and place it at `data/processed/`. Then skip to step 3 below.
- **Option B, rebuild from scratch:** run all steps below. Note that the dataset is updated daily,
  so rebuilding later may give slightly different row counts than the report.

## How to run

Run every script from inside the `scripts/` folder, because file paths are relative to it
(for example `../data/raw/`).

```bash
cd scripts
```

| Step | Command | What it does | Time |
| --- | --- | --- | --- |
| 1 | `python <downloads.py>` | Downloads the four datasets (2018 onward) to `data/raw/` | <about 1-2 hours> |
| 2 | `python <clean.py>` | Cleans and joins them, saves to `data/processed/` | <minutes> |
| 3 | `python <dataset_building.py>` | Builds feature tables for cutoffs 2021-2025 | <minutes> |
| 4 | `python <modeling.py>` | Trains and evaluates all models, saves results and charts | <minutes> |

**Memory:** the violations and complaints tables have about 6-7 million rows each. At least
<8> GB of RAM is recommended. The cleaning script processes one large table at a time to stay
within memory.

The EDA charts can be reproduced by running the notebooks in `notebooks/` after step 2.

## Expected output

- `results/<model_comparison.csv>`: precision at 500, 5,000 and 20,000 and PR-AUC for each
  model and test year (Table 2 in the report)
- `figures/`: the charts in the report

For the 2024 test year, LightGBM should reach a PR-AUC of about 71.7%, compared with about 50.5%
for the baseline.

## Use of AI

All the code was written by me. Claude assisted in brainstorming, explaining concepts and code review when I encountered errors.
