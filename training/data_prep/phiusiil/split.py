import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from config import DATA_DIR
from src.features import parse_url

SEED = 42

data = pd.read_csv(DATA_DIR/"phiusiil/features.csv")
data["host"] = [parse_url(u)[1] for u in data["URL"]]

gss = GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED)
trainval_idx, test_idx = next(gss.split(data, groups=data["host"]))


trainval = data.iloc[trainval_idx]
gss2 = GroupShuffleSplit(n_splits=1, test_size=0.15 / 0.85, random_state=SEED)
train_rel, val_rel = next(gss2.split(trainval, groups=trainval["host"]))


train_idx = trainval_idx[train_rel]
val_idx = trainval_idx[val_rel]


data["split"] = "train"
data.loc[val_idx, "split"] = "val"
data.loc[test_idx, "split"] = "test"


print(data["split"].value_counts(normalize=True))
print(data.groupby("split")["IsPhishing"].mean())


#check intersection between groups
hosts = {s: set(g["host"]) for s, g in data.groupby("split")}
print(len(hosts["train"] & hosts["val"]),
      len(hosts["train"] & hosts["test"]),
      len(hosts["val"] & hosts["test"]))

data.to_csv(DATA_DIR/"phiusiil/features_split.csv", index=False)