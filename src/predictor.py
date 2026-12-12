from src.features import extract_features
import numpy as np
import torch


def predict(url: str, model_type: str, model, mean: int, std: int):

    features_raw = extract_features(url=url)
    features_np = np.array(list(features_raw.values()))

    ans = {
        "prediction": 0,
        "probability": 0,
        "is_phishing": False
    }

    if(model_type == "pytorch"):
        features_pytorch = torch.tensor(features_np, dtype=torch.float32)
        model.eval()

        with torch.no_grad():
            py_prob = model(features_pytorch).squeeze(1)

        ans["probability"] = py_prob
        ans["is_phishing"] = (py_prob >= 0.5)
        ans["prediction"] = (py_prob >= 0.5).int()

        return ans        


    elif(model_type == "random_forest"):

        rf_pred = model.predict(features_np)
        rf_prob = model.predict_proba(features_np)[:, 1]

        ans["probability"] = rf_prob
        ans["is_phishing"] = (rf_pred == 1)
        ans["prediction"] = rf_pred

        return ans 
