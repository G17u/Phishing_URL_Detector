from src.features import extract_features
import numpy as np
import torch

from src.exceptions import *


def predict(url: str, model_type: str, model, mean=None, std=None):

    try:
        features_raw = extract_features(url=url)
    except InvalidURLError:
        raise InvalidURLError(f"Invalid URL submitted")
    except URLTooLongError:
        raise URLTooLongError(f"URL too long: be carefull, it might be phishing")


    features_np = np.array(
        list(features_raw.values()), 
        dtype=np.float32
        ).reshape(1, -1)

    ans = {
        "prediction": 0,
        "probability": 0,
        "is_phishing": False
    }

    if(model_type == "pytorch"):

        if mean is None or std is None:
            raise InvalidParametersException(f"Mean and std are mandatory with model_type='pytorch'")
        
        features_pytorch = torch.tensor(features_np, dtype=torch.float32)
        features_pytorch = (features_pytorch - mean) / std
        
        model.eval()

        with torch.no_grad():
            py_prob = model(features_pytorch).item()

        probability = py_prob
        prediction = int(probability >= 0.5)   


    elif(model_type == "random_forest"):

        rf_pred = model.predict(features_np)
        rf_prob = model.predict_proba(features_np)[:, 1]

        probability = float(rf_prob[0])
        prediction = int(rf_pred[0])


    else:
        raise UnkownModelException(f"Unknown model type: {model_type}")

    return {
        "prediction": prediction,
        "probability": probability,
        "is_phishing": (prediction == 1)
    }