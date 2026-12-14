import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, confusion_matrix, roc_auc_score)

from sklearn.tree import DecisionTreeClassifier, export_text

import joblib

from config import DATA_DIR, MODELS_DIR

FEATURE_NAMES = [
        "url_len",
        "is_https",
        "is_domain_ip",
        "domain_len",
        "tld_len",
        "char_continuation_rate",
        "num_of_labels",
        "num_letters",
        "letter_ratio",
        "num_digits",
        "digit_ratio",
        "num_equals",
        "num_qmarks",
        "num_ampersand",
        "num_at",
        "special_char_ratio"
]
TARGET = "IsPhishing"

data = pd.read_csv(DATA_DIR/"phiusiil/features_split.csv")

train = data[data["split"] == "train"]
val = data[data["split"] == "val"]

X_train, y_train = train[FEATURE_NAMES], train[TARGET]
X_val, y_val = val[FEATURE_NAMES], val[TARGET]

rf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
rf.fit(X_train, y_train)

# Saving Model

joblib.dump(rf, MODELS_DIR/"random_forest_test/v1/RandomForestDetector.joblib")

# to load use loaded_rf = joblib.load("models/RandomForestDetector.joblib")

pred = rf.predict(X_val)
proba = rf.predict_proba(X_val)[:, 1]

conf_matrix = confusion_matrix(y_val, pred)

print(f"Confusion matrix: ")
print(conf_matrix)

print()

print(f"Precision: ", conf_matrix[1][1] / (conf_matrix[1][1] + conf_matrix[0][1]))
print(f"Recall: ", conf_matrix[1][1] / (conf_matrix[1][1] + conf_matrix[1][0]))



#testing how a single tree would choose the questions
print()
print(f"Testing how a single tree would choose the questions: max_depth = 3")
tree = DecisionTreeClassifier(max_depth=3, random_state=42).fit(X_train, y_train)
print(export_text(tree, feature_names=FEATURE_NAMES))