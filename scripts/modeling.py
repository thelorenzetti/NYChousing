import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from itertools import pairwise
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score
from lightgbm import LGBMClassifier
from matplotlib.patches import Patch


def precision_at_k(labels,score,k=500):
    df = pd.DataFrame({'labels': labels, 'score': score})
    sorted_df = df.sort_values(by='score',ascending=False)
    sorted_df_k = sorted_df[:k]
    precision = ((sorted_df_k == 1).sum().sum())/k
    
    return precision*100

def build_features(train, test):
    X_train = train.loc[:, ~train.columns.isin(['bbl', 'label'])]
    X_test = test.loc[:,~test.columns.isin(['bbl','label'])]

    Y_train = train['label']
    Y_test = test['label']
    return X_train,X_test,Y_train,Y_test

# Notes:
# Logistic regression improved PR-AUC from 0.50 to 0.68 over the past-violations baseline. 
# Most of the gain comes from ranking buildings without recent Class C history."
# Logisitic Regression Model
def logistic_regression(train,test):
    # drop bbl and labels from train and testing sets
    X_train,X_test,Y_train,Y_test = build_features(train,test)

    # prepare train and test sets and turn categorical data into int
    X_train = pd.get_dummies(X_train,columns=['boroid'],dtype=int)
    X_test = pd.get_dummies(X_test,columns=['boroid'],dtype=int)

    # reorder columns to match up
    X_test = X_test[X_train.columns]

    # fill missing rows with the median
    train_medians = X_train.median()
    X_train = X_train.fillna(train_medians)
    X_test = X_test.fillna(train_medians)

    # apply np.log1p to count columns to normalize the distribution of values
    count_col = ['c_past_6m','c_past_12m','c_past_36m','b_counts_12m', 'past_viol','complaints_12m', 'complaints_prev_12m', 'heat_complaints_12m']
    for col in count_col:
        X_train[col] = np.log1p(X_train[col])
        X_test[col] = np.log1p(X_test[col])

    # clip complaints_change
    X_train['complaints_change'] = X_train['complaints_change'].clip(-50,50)
    X_test['complaints_change'] = X_test['complaints_change'].clip(-50,50)
    # scaling
    scaler = StandardScaler()

    # fit traininig data
    X_train_scaled = scaler.fit_transform(X_train)

    # transform
    X_test_scaled = scaler.transform(X_test)

    # build the model and train
    model = LogisticRegression(class_weight='balanced',max_iter=1000,)

    # fit the data
    model.fit(X_train_scaled,Y_train)

    # get the risk score by prediction
    risk_scores = model.predict_proba(X_test_scaled)[:,1]

    return risk_scores,Y_test,model

# LightGBM Model
def light_gbm_model(train,test):
    X_train,X_test,Y_train,Y_test = build_features(train,test)

    # convert boroid to int
    X_train['boroid'] = X_train['boroid'].astype(int)
    X_test['boroid'] = X_train['boroid'].astype(int)

    model = LGBMClassifier(class_weight='balanced',importance_type='gain')
    model.fit(X_train,Y_train)

    risk_scores = model.predict_proba(X_test)[:,1]

    return risk_scores, Y_test, model

# read in all the features files for every year
year_2025 = pd.read_parquet('../data/processed/2025.parquet')
year_2024 = pd.read_parquet("../data/processed/2024.parquet")
year_2023 = pd.read_parquet('../data/processed/2023.parquet')
year_2022 = pd.read_parquet('../data/processed/2022.parquet')
year_2021 = pd.read_parquet('../data/processed/2021.parquet')

# Table of years

tables = {2021: year_2021, 2022: year_2022, 2023: year_2023, 2024: year_2024, 2025:year_2025}
# create a table of results
rows = []

gbm_model_2024 = None
# Loop over pairs
for train_year, test_year in pairwise([2021,2022,2023,2024,2025]):
    train, test = tables[train_year], tables[test_year]
    
    # run models (fun yayay)
    risk_scores_gbm, Y_test_gbm, model_gbm = light_gbm_model(train,test)
    risk_scores_log, Y_test_log, model_log = logistic_regression(train,test)
    baseline_score = test['c_past_12m']
    baseline_labels = test['label']

    if test_year == 2024:
        gbm_model_2024 = model_gbm

    for name,labels,scores in [('Baseline',baseline_labels,baseline_score), ("Logisitc Regression",Y_test_log,risk_scores_log),
                               ("LightGBM",Y_test_gbm,risk_scores_gbm)]:
        rows.append({
            'test_year':test_year,
            'model':name,
            'P@500': precision_at_k(labels,scores,k=500),
            'P@5000': precision_at_k(labels,scores,k=5000),
            'P@20000': precision_at_k(labels,scores,k=20000),
            'PR_AUC': average_precision_score(labels,scores)*100
        })


results_df = pd.DataFrame(rows)
results_df.to_csv("../results/model_comparison_table.csv")

# create the chart for PR-AUC comparison
prAUC_table = results_df.pivot(index='test_year', columns='model', values='PR_AUC')
def pr_auc_chart(prAUC_table):

    prAUC_table.plot(marker='o',figsize=(7, 4.5))

    ax = prAUC_table.plot(marker='o', figsize=(7, 4.5))
    ax.set_title("LightGBM ranks risk best in every test year")
    ax.set_xlabel("Test year")
    ax.set_ylabel("PR-AUC (%)")
    ax.set_xticks(prAUC_table.index)
    ax.set_ylim(0, 100)
    ax.legend(title="Model")
    ax.grid(axis='y', alpha=0.3)

    plt.savefig("../figures/pr_auc_by_year.png", dpi=150, bbox_inches="tight")
    plt.show()


# make the 2024 chart for lightGBM
def gbm_model_2024_chart():
    model_series = pd.Series(gbm_model_2024.feature_importances_, index=gbm_model_2024.feature_name_)
    model_series = model_series.sort_values().tail(10)

    group_colors = {"Complaints": "#d95f02", "Violation history": "#7570b3", "Building": "#1b9e77"}

    def feature_group(name):
        if "complaint" in name:
            return "Complaints"
        if name.startswith("c_past") or name in ("b_counts_12m", "past_viol"):
            return "Violation history"
        return "Building"

    colors = [group_colors[feature_group(f)] for f in model_series.index]

    ms = model_series.plot(kind='barh', color=colors, figsize=(7, 4.5))
    ms.set_title("Recent complaints are the strongest predictor of Class C violations")
    ms.set_xlabel("Importance (gain)")
    ms.set_ylabel("")
    ms.grid(axis='x', alpha=0.3)
    ms.legend(handles=[Patch(color=c, label=g) for g, c in group_colors.items()], loc="lower right")

    plt.savefig("../figures/feature_importance_gain.png", dpi=150, bbox_inches="tight")
    plt.show()


pr_auc_chart(prAUC_table)
gbm_model_2024_chart()