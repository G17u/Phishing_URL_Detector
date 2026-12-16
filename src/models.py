from abc import ABC, abstractmethod
from pathlib import Path
import joblib
import torch
import torch.nn as nn

from src.exceptions import *
from src.pytorch_model_builder.MLP_builder import DynamicMLP


class Model(ABC):
    def __init__(self, model, metadata: dict):
        self._model = model
        self.metadata = metadata

    @property
    def feature_names(self) -> list[str]:
        return self.metadata["feature_names"]

    @property
    def threshold(self) -> float:
        return self.metadata["threshold"]


    # X is a numpy array, with features already correctly ordered
    @abstractmethod
    def predict_proba(self, X):
        ...

    @classmethod
    @abstractmethod
    def load(cls, version_dir: Path, metadata: dict) -> "Model":
        ...


class SklearnModel(Model):

    @classmethod
    def load(cls, model_dir: Path, metadata: dict) -> "SklearnModel":
        model = joblib.load(model_dir/metadata["model_file"])
        return cls(model, metadata)
        
    
    def predict_proba(self, X):
        return self._model.predict_proba(X)[0, 1]


class PytorchModel(Model):

    @classmethod
    def build_mlp(cls, model_dir: Path, metadata: dict):
        try:
            model = DynamicMLP(metadata["architecture"])
        except Exception:
            raise Exception(f"Error in DynamicMLP class")
        
        model.load_state_dict(torch.load(model_dir/metadata["model_file"], weights_only=True))

        return cls(model, metadata)


    @classmethod
    def load(cls, model_dir: Path, metadata: dict) -> "PytorchModel":

        if metadata["architecture"]["type"] == "mlp":
            return cls.build_mlp(model_dir, metadata)
        else:
            raise JsonFilesErrorException(f"Architecture type stored in metadata is wrong (or not implemented yet)")


    def predict_proba(self, X):

        mean = torch.tensor(self.metadata["scaler"]["mean"], dtype=torch.float32)
        std = torch.tensor(self.metadata["scaler"]["std"], dtype=torch.float32)

        features_pytorch = torch.tensor(X, dtype=torch.float32)
        features_pytorch = (features_pytorch - mean) / std
        
        self._model.eval()

        with torch.no_grad():
            return self._model(features_pytorch).item()

