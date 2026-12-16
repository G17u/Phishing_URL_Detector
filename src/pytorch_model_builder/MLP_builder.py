import torch.nn as nn
from src.exceptions import *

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