# Phishing URL Detector

Estimates whether a URL is phishing using **only the URL string**: no page download, no external lookups.
A Random Forest and a PyTorch neural network are trained on 16 hand-crafted features and compared.

## Results

Test set: 34,967 URLs (20,233 legitimate, 14,734 phishing), decision threshold 0.5.

| Model | Precision | Recall | PR-AUC | False positives | Missed phishing |
|---|---|---|---|---|---|
| Random Forest | 99.70% | 98.95% | 0.9976 | 44 | 154 |
| PyTorch MLP | 99.82% | 98.94% | 0.9974 | 26 | 156 |

The two models are practically equivalent: the MLP raises fewer false alarms at threshold 0.5, while the PR-AUC gap is negligible.

**These numbers do not measure real-world performance.** See below.

## Main finding: the dataset is biased

Almost all legitimate URLs in the dataset are bare homepages, unlike real traffic.

| Mean value | Legitimate | Phishing |
|---|---|---|
| Uses https | 100% | 49% |
| URL length (characters) | 15.2 | 36.7 |
| Digits per URL | 0.05 | 4.2 |
| `=`, `?`, `&`, `@` | never | present |

- No legitimate URL has a path or query string, and all of them use https.
- Only about 2.2% of phishing URLs look the same way (https, nothing after the host).
- So the rule "no https, or anything after the host, means phishing" would reach about 99% accuracy with no learning (estimated from these figures, not measured).
- The models can learn this shortcut. A legitimate link such as `http://example.com` or `https://example.com/offer?utm_source=mail` is likely to be misclassified.

The takeaway of this project is that a very high score on a test split is not enough: the data it comes from has to be representative.

## How it works

**Data.** Kaggle CSV with 235,795 URLs (probably PhiUSIIL), 57% legitimate and 43% phishing.
14 URLs rejected by input validation (too long or with invalid characters, all phishing) leave 235,781, split into train (165,451), validation (35,363) and test (34,967). The split is by domain, so URLs of the same domain never end up in different sets.

**No leakage.** Columns that require the HTML page, statistics computed on the dataset itself and the file name are excluded.

**Features** (`src/features.py`):

- length: `url_len`, `domain_len`, `tld_len`, `num_of_labels`
- scheme and host: `is_https`, `is_domain_ip`
- composition: `num_letters`, `letter_ratio`, `num_digits`, `digit_ratio`, `special_char_ratio`, `char_continuation_rate`
- symbols: `num_equals`, `num_qmarks`, `num_ampersand`, `num_at`

**Neural network** (`src/DL_Model.py`): layers 16 → 32 → 16 → 8 → 1, Leaky ReLU, sigmoid output.
Binary cross-entropy, Adam, learning rate reduced on plateau, early stopping on validation loss.
Features are standardised with the mean and standard deviation of the training set.

## Usage

Python 3.12, CPU only. `data/` and `models/` are not in Git, so the dataset must be added by hand.

```bash
py -3.12 -m venv .venv
source .venv/Scripts/activate      # Git Bash on Windows
pip install -r requirements.txt

python -m src.DL_Model             # train the neural network
python src/model_comparison.py         # compare the two saved models
```

Both commands expect `data/features_split.csv`; the comparison also needs the saved Random Forest in `models/`.