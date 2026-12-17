import pandas as pd
from src.pytorch_model_builder.MLP_builder import DynamicMLP

from sklearn.metrics import (accuracy_score, precision_score, recall_score, confusion_matrix)
from sklearn.metrics import average_precision_score

import joblib

import torch
from torch import nn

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

architecture = {
    "type": "mlp",
    "layers": [16, 32, 16, 8, 1],
    "activation_function": "leaky_relu"
}

"""

-----------------------------------------------------

OLD WAY OF LOADING MODELS
IT DOESN'T WORK ANYMORE WITH CURRENT PROJECT FOLDERS

-----------------------------------------------------

"""

data = pd.read_csv("data/features_split.csv")

random_forest_model = joblib.load("models/RandomForestDetector.joblib")

deep_learning_model = DynamicMLP(architecture)
checkpoint = torch.load('models/URLPhishingDetector.pth')
deep_learning_model.load_state_dict(checkpoint["model"])
mean, std = checkpoint["mean"], checkpoint["std"]

print(f"Finished upload of models!!")
print()


# TEST
# this data will be used only at the end, after training the whole model
test_data_for_pytorch = data[data["split"] == "test"].select_dtypes(include=['number'])

features_test_np = test_data_for_pytorch[FEATURE_NAMES].to_numpy(dtype="float32")
labels_test_np = test_data_for_pytorch[TARGET].to_numpy(dtype="float32")

# tensors for pytorch model
features_test_pytorch = torch.tensor(features_test_np, dtype=torch.float32)
features_test_pytorch = (features_test_pytorch - mean) / std

label_test_pytorch = torch.tensor(labels_test_np, dtype=torch.float32).unsqueeze(1)

# data for random forest model
test_data_rf = data[data["split"] == "test"]
features_test_rf, label_test_rf = test_data_rf[FEATURE_NAMES], test_data_rf[TARGET]



# Random forest testing
print()
print("--------------------------------")
print()
print("Random Forest testing and results: ")

rf_pred = random_forest_model.predict(features_test_rf)
rf_probs = random_forest_model.predict_proba(features_test_rf)[:, 1]
conf_matrix = confusion_matrix(label_test_rf, rf_pred)

print(f"Confusion matrix (threshold = 0.5): ")
print(conf_matrix)

print()

print(f"Precision: ", conf_matrix[1][1] / (conf_matrix[1][1] + conf_matrix[0][1]))
print(f"Recall: ", conf_matrix[1][1] / (conf_matrix[1][1] + conf_matrix[1][0]))

print("PR-AUC RF: ", average_precision_score(label_test_rf, rf_probs))

# Deep learning model testing
print()
print("--------------------------------")
print()
print("Pytorch deep learing model testing and results: ")

deep_learning_model.eval()

with torch.no_grad():
    py_probs = deep_learning_model(features_test_pytorch).squeeze(1)

py_pred = (py_probs >= 0.5).int()

conf_matrix = confusion_matrix(label_test_pytorch, py_pred)

print(f"Confusion matrix (threshold = 0.5): ")
print(conf_matrix)

print()

print(f"Precision: ", conf_matrix[1][1] / (conf_matrix[1][1] + conf_matrix[0][1]))
print(f"Recall: ", conf_matrix[1][1] / (conf_matrix[1][1] + conf_matrix[1][0]))

print("PR-AUC PyTorch:", average_precision_score(label_test_pytorch, py_probs.numpy()))