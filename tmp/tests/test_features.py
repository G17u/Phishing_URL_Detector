import pandas as pd

from config import DATA_DIR

data = pd.read_csv(DATA_DIR/"phiusiil/features.csv")

print(data.shape)

# high special_char_ratio probably is a good indicator of phishing url
# high char_continuation_rate probably is a good indicator of a real url
# high num_at probably indicates phishing url

#used these lines to analyze the dataset
'''
print(f"Mean: ")
print(data.groupby('IsPhishing').mean().T)
print(f"Median: ")
print(data.groupby('IsPhishing').median().T)
print(f"Standard deviation: ")
print(data.groupby('IsPhishing').std().T)
'''

# checking dataset bias
not_phishing = data[data["IsPhishing"] == 0]
phishing = data[data["IsPhishing"] == 1]
stessa_len_e_https = phishing[(phishing["url_len"] == phishing["domain_len"]) & (phishing["is_https"] == 1)]

print(len(stessa_len_e_https) / len(phishing))

print(stessa_len_e_https.mean())
print(not_phishing.mean())