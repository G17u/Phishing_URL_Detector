from abc import ABC, abstractmethod
from pathlib import Path
import joblib
import torch
import torch.nn as nn

from src.exceptions import *


# class to construct correct Pytorch model
class DynamicMLP(nn.Module):

    def __init__(self, architecture):
        super().__init__()

        layers = architecture["layers"]
        activation_name = architecture["activation_function"]

        ACTIVATIONS = {
            "relu": nn.ReLU,
            "leaky_relu": nn.LeakyReLU,
            "tanh": nn.Tanh,
            "gelu": nn.GELU,
            "elu": nn.ELU,
            "selu": nn.SELU
        }

        if activation_name not in ACTIVATIONS:
            raise InvalidActivationFunctionException(f"Activation function not supported: {activation_name}")

        activation = ACTIVATIONS[activation_name]

        modules = []

        for i in range(len(layers) - 1):

            modules.append(
                nn.Linear(layers[i], layers[i + 1])
            )

            # Hidden layers
            if i < len(layers) - 2:
                modules.append(activation())

            # Output layer
            else:
                modules.append(nn.Sigmoid())

        self.model = nn.Sequential(*modules)

    def forward(self, x):
        return self.model(x)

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
        return self._model.predict_proba(X)[:, 1]


class PytorchModel(Model):

    @classmethod
    def build_mlp(cls, model_dir: Path, metadata: dict):
        model = DynamicMLP(metadata["architecture"])

        checkpoint = torch.load(model_dir/metadata["model_file"])
        model.load_state_dict(checkpoint["model"])

        return cls(model, metadata)


    @classmethod
    def load(cls, model_dir: Path, metadata: dict) -> "PytorchModel":

        if metadata["architecture"]["type"] == "mlp":
            return cls.build_mlp(model_dir, metadata)


    def predict_proba(self, X):

        mean = self.metadata["scaler"]["mean"]
        std = self.metadata["scaler"]["std"]

        features_pytorch = torch.tensor(X, dtype=torch.float32)
        features_pytorch = (features_pytorch - mean) / std
        
        self._model.eval()

        with torch.no_grad():
            return self._model(features_pytorch).item()

