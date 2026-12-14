import pandas as pd
from config import DATA_DIR
from src.features import parse_url

data = pd.read_csv(DATA_DIR/"phiusiil/features.csv")

hosts = [parse_url(u)[1] for u in data["URL"]]

data["host"] = hosts

print(data["host"].nunique())

counts = data["host"].value_counts()
data["host_count"] = data["host"].map(counts)
newd = data[data["host_count"]>1]
newd["host_count"] = 1
print(newd["host_count"].sum())

classi_per_host = data.groupby("host")["IsPhishing"].nunique()
print(classi_per_host.sum())
