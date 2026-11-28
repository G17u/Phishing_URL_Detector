import src.features
import pandas as pd
import numpy as np


df = pd.read_csv("data/Phishing_URL_Dataset.csv")


preds = df["URL"].apply(src.features._number_of_subdomains)
print((df["NoOfSubDomain"] == preds).mean())
