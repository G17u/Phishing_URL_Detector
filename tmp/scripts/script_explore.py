import pandas as pd
import numpy as np
from config import DATA_DIR

df = pd.read_csv(DATA_DIR/"phiusiil/Phishing_URL_Dataset.csv")


# Analyzing the dataset
print(df.shape)
print(df.info())
print(df["label"].value_counts())
print(df["label"].value_counts(normalize=True))
print(df.duplicated().sum())
# print(df.sample(20, random_state=17))

# Adding IsPhishing column to dataset: 0 if legit URL, 1 if Phishing URL

df["IsPhishing"] = 1 - df["label"]

# print(df.sample(20, random_state=17))



from_url = df["URL"].str.lower().str.contains("bank").astype(int)
print(df["Bank"].mean())
print((from_url == df["Bank"]).mean())
print(from_url.mean())

new_df = df[df["URL"].str.lower().str.contains("bank")]
print(new_df["Bank"].mean())
print(df["CharContinuationRate"][:20])

for i in range(0, 30):
    print(df["URL"][i])
    print(df["NoOfLettersInURL"][i])