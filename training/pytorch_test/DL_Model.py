import torch
from torch import nn
import torch.nn.functional as F

import numpy as np
import pandas as pd

from sklearn.metrics import precision_score, recall_score

from config import DATA_DIR, MODELS_DIR

from src.pytorch_model_builder.MLP_builder import DynamicMLP

# device used is always cpu since training isn't intensive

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

class IsPhishingModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.layer1 = nn.Linear(in_features=16, out_features=32)
        self.layer2 = nn.Linear(in_features=32, out_features=16)
        self.layer3 = nn.Linear(in_features=16, out_features=8)
        self.output = nn.Linear(in_features=8, out_features=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        
        # I am starting with a leaky relu as activation function with negative slope of 0.2, but not sure if they are good options
        
        x = self.layer1(x)
        x = F.leaky_relu(x, negative_slope=0.2)

        x = self.layer2(x)
        x = F.leaky_relu(x, negative_slope=0.2)

        x = self.layer3(x)
        x = F.leaky_relu(x, negative_slope=0.2)

        x = self.output(x)
        return F.sigmoid(x)


if __name__ == "__main__":
    data = pd.read_csv(DATA_DIR/"phiusiil/features_split.csv")

    #selecting my data splits

    train_data = data[data["split"] == "train"].select_dtypes(include=['number'])
    test_data = data[data["split"] == "test"].select_dtypes(include=['number'])
    validation_data = data[data["split"] == "val"].select_dtypes(include=['number'])

    # Now data has to be transformed into tensors

    # TRAIN
    features_train_np = train_data[FEATURE_NAMES].to_numpy(dtype="float32")
    labels_train_np = train_data[TARGET].to_numpy(dtype="float32")

    features_train = torch.tensor(features_train_np, dtype=torch.float32)
    label_train = torch.tensor(labels_train_np, dtype=torch.float32).unsqueeze(1)

    # TEST
    # this data will be used only at the end, after training the whole model
    features_test_np = test_data[FEATURE_NAMES].to_numpy(dtype="float32")
    labels_test_np = test_data[TARGET].to_numpy(dtype="float32")

    features_test = torch.tensor(features_test_np, dtype=torch.float32)
    label_test = torch.tensor(labels_test_np, dtype=torch.float32).unsqueeze(1)

    # VALIDATION
    features_val_np = validation_data[FEATURE_NAMES].to_numpy(dtype="float32")
    labels_val_np = validation_data[TARGET].to_numpy(dtype="float32")

    features_val = torch.tensor(features_val_np, dtype=torch.float32)
    label_val = torch.tensor(labels_val_np, dtype=torch.float32).unsqueeze(1)

    # DATA NORMALIZATION
    # tried without normalization, but features varie a lot between each other (es. url_lenght and other ratios)

    mean = features_train.mean(dim=0)
    std = features_train.std(dim=0).clamp_min(1e-8)

    features_train = (features_train - mean) / std
    features_test = (features_test - mean) / std
    features_val = (features_val - mean) / std



    # Only for debugging
    """
    print(f"Training features and labels:")
    print(features_train.shape)
    print(features_train[:10])

    print(label_train.shape)
    print(label_train[:10])

    print()
    print(f"Testing features and labels:")
    print(features_test.shape)
    print(features_test[:10])

    print(label_test.shape)
    print(label_test[:10])

    print()
    print(f"Validation features and labels:")
    print(features_val.shape)
    print(features_val[:10])

    print(label_val.shape)
    print(label_val[:10])
    """

    # 16 in_features, 2 out_features (either phishing or not phishing)




    torch.manual_seed(17)

    # URL_Phishing_Model = IsPhishingModel()

    URL_Phishing_Model = DynamicMLP(architecture)

    loss_fn = nn.BCELoss()

    # starting with 0.01 learning rate
    learning_rate = 0.01
    optimizer = torch.optim.Adam(params=URL_Phishing_Model.parameters(), lr=learning_rate)

    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
    optimizer, 
    mode='min', 
    factor=0.5, 
    patience=30
    )

    #epochs = 100000
    epoch = 0

    last_loss = 1
    learning_threshold = 0

    while learning_threshold < 20:

        URL_Phishing_Model.train()
        label_train_pred = URL_Phishing_Model(features_train)

        loss = loss_fn(label_train_pred, label_train)

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        URL_Phishing_Model.eval()
        with torch.inference_mode():
            
            label_val_pred = URL_Phishing_Model(features_val)
            val_loss = loss_fn(label_val_pred, label_val)

        scheduler.step(val_loss)

        if epoch % 10 == 0:
            current_lr = optimizer.param_groups[0]['lr']
            print(f"Epoch {epoch} | train: {loss.item():.4f} | val: {val_loss:.4f} | lr: {current_lr:.2e}")

            if val_loss > last_loss:
                learning_threshold += 1
            else:
                learning_threshold = 0

        if val_loss < 0.001:
            break

        last_loss = min(val_loss, last_loss)
        epoch += 1

    print(f"Training finished!!")
    print(f"Final values --> train_loss: {loss.item():.4f} | val_loss: {val_loss:.4f}")

    print()
    print()

    print(f"Model info on validation set:")

    URL_Phishing_Model.eval()
    with torch.no_grad():
        probs = URL_Phishing_Model(features_val).squeeze(1)

    preds = (probs >= 0.5).int()

    print(f"Precision: ", precision_score(label_val, preds))
    print(f"Recall: ", recall_score(label_val, preds))

    print()

    print("SAVING MODEL")

    torch.save(URL_Phishing_Model.state_dict(), MODELS_DIR/'pytorch_test/v1/URLPhishingDetector.pth')

    print("MODEL SAVE COMPLETED!!")

