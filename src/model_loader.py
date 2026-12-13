import joblib
from pathlib import Path

import torch
from torch import nn

import src_old.DL_Model as dl

ROOT_DIR = Path(__file__).resolve().parent.parent

PYTORCH_PATH = ROOT_DIR / "models" / "URLPhishingDetector.pth"
RF_PATH = ROOT_DIR / "models" / "RandomForestDetector.joblib"

def load_model(model_type: str):

    if(model_type == "pytorch"):

        model = dl.IsPhishingModel()
        checkpoint = torch.load(PYTORCH_PATH)
        model.load_state_dict(checkpoint["model"])
        mean, std = checkpoint["mean"], checkpoint["std"]
        model.eval()
        return model, mean, std

    elif(model_type == "random_forest"):

        model = joblib.load(RF_PATH)

        return model
    else:
        raise ValueError(f"Unkown model: {model_type}")

load_model("pytorch")