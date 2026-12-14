from collections import Counter
import pandas as pd

from config import DATA_DIR
from src.features import extract_features
from src.exceptions import InvalidURLError

df = pd.read_csv(DATA_DIR/"phiusiil/Phishing_URL_Dataset.csv")
df["IsPhishing"] = 1 - df["label"]

rows = []          # i dizionari di feature degli URL accettati
kept_idx = []      # a quale riga del df corrispondono
rejected = []      # (indice, motivo) degli URL scartati
bugs = []          # errori inattesi: servono per il debug

for idx, url in df["URL"].items():
    try:
        rows.append(extract_features(url))
        kept_idx.append(idx)
    except InvalidURLError as e:
        rejected.append((idx, str(e)))
    except Exception as e:
        bugs.append((idx, url, repr(e)))

print("accettati:", len(rows))
print("scartati: ", len(rejected))
print("bug:      ", len(bugs))
print(Counter(reason for _, reason in rejected))

rej = pd.DataFrame(rejected, columns=["idx", "reason"]).set_index("idx")
rej = rej.join(df["IsPhishing"])
print(rej.groupby(["reason", "IsPhishing"]).size())

feats = pd.DataFrame(rows, index=kept_idx)
data = feats.join(df["IsPhishing"])
data = data.join(df["URL"])
print(data.shape, data.isna().sum().sum())

data.to_csv(DATA_DIR/"phiusiil/features.csv", index=False)