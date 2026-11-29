# Phishing URL Detector (PyTorch)

Given **only a URL string**, estimate the probability that it is a phishing URL.
Everything runs locally (Python 3.12, PyTorch on CPU, scikit-learn, pandas).

> **Status:** feature extraction done, dataset analysed, model training in progress.
> The most important section of this README is [Dataset limitations](#dataset-limitations),
> because it explains why a high accuracy on this dataset should not be trusted on its own.

## Approach

1. Compute 16 hand-crafted features from the URL string (`src/features.py`).
2. Train a Random Forest baseline, then an MLP in PyTorch that has to beat it.
3. Evaluate with precision, recall, confusion matrix and a chosen decision threshold.
4. Evaluate **also** on a small hand-made test set of realistic legitimate URLs (see below).

### Features

`url_len`, `is_https`, `is_domain_ip`, `domain_len`, `tld_len`, `char_continuation_rate`,
`num_of_labels`, `num_letters`, `letter_ratio`, `num_digits`, `digit_ratio`, `num_equals`,
`num_qmarks`, `num_ampersand`, `num_at`, `special_char_ratio`.

`url_len` and the character counts are computed on the URL **without scheme and without a leading `www.`**.

### Input validation

`extract_features` rejects malformed input with `InvalidURLError` (empty URL, control characters
also hidden behind `%` encoding, malformed URL, missing host, scheme other than http/https) and
with `URLTooLongError` above `MAX_LEN_URL = 3000` characters.
On the full dataset this discards 14 of 235,795 rows (0.006%), **all of them phishing**
(8 too long, 6 with invalid characters). The threshold was raised from 500 to 3000 based on
the data: 500 discarded about 120 URLs, 1000 discarded 19, 3000 discards 8.
In a deployed service, an anomalous URL should probably be reported as "suspicious" rather than "invalid",
since every rejected URL in the dataset was phishing.

## Data

Kaggle CSV with 235,795 rows and 56 columns (probably PhiUSIIL). 57% legitimate, 43% phishing.
The original label is inverted (`label = 1` means legitimate), so `IsPhishing = 1 - label` is used.
The trivial baseline (always predict "legitimate") scores 57%.

### Leakage control

The model only receives the URL string, so I excluded:

- columns that need the HTML page (e.g. `NoOfExternalRef`, `LineOfCode`, `Title`);
- three columns that are statistics computed on the dataset itself
  (`URLSimilarityIndex`, `TLDLegitimateProb`, `URLCharProb`);
- `FILENAME`.

Planned: split by **domain**, so that URLs of the same domain never end up in different sets.

## Dataset limitations

The feature table (235,781 rows) shows that **legitimate URLs in this dataset are almost all bare homepages**.

| Feature (mean) | Legitimate | Phishing |
|---|---|---|
| `is_https` | 1.000 | 0.487 |
| `url_len` | 15.2286 | 36.7 |
| `domain_len` | 15.2286 | 22.8 |
| `num_equals`, `num_qmarks`, `num_ampersand`, `num_at` | exactly 0 | 0.14 / 0.07 / 0.08 / 0.017 |
| `num_digits` | 0.05 | 4.2 |

What this means:

- **`url_len` and `domain_len` are identical for legitimate URLs** (same mean to the last digit):
  no legitimate URL has a path, a query string or a fragment.
- **Every legitimate URL uses https**, and none contains `=`, `?`, `&` or `@`.
- Their `url_len` has a standard deviation of only 4.8: they are short, clean domains,
  most likely taken from a ranking of popular sites.

None of this matches real traffic. `http://google.com` is legitimate but has `is_https = 0`.
A newsletter link such as `https://example.com/offer?utm_source=mail&utm_campaign=x` is legitimate
but has a path, `?`, `=` and `&`. Long URLs with many digits are normal on real sites.

### Consequences

- **Sampling bias:** the sample does not represent the URLs the model will see in use.
- **Shortcut learning:** the model can learn "anything after the host, or no https, means phishing".
  A hand-written rule based on exactly that would already classify almost all phishing correctly
  (only 2.23% of phishing URLs have https and no path/query) and never misclassify a legitimate URL,
  i.e. an accuracy around 99% with no learning at all (derived from the figures above, to be confirmed by running it).
- **Distribution shift:** an accuracy close to 99% on the test split would therefore say little about real-world performance.
- This is **not data leakage**: the model does not see forbidden information, the sample is simply unrepresentative.

### A subtler shortcut

On the hard subset (phishing URLs with https and no path, 2.23% of phishing, roughly 2,200 rows),
the host alone still separates the classes well:

| Feature (mean) | Hard phishing | Legitimate |
|---|---|---|
| `domain_len` | 29.3 | 15.2 |
| `num_digits` | 4.77 | 0.05 |
| `digit_ratio` | 0.120 | 0.004 |
| `char_continuation_rate` | 0.51 | 0.74 |
| `num_of_labels` | 3.11 | 2.16 |

But the legitimate domains are short, clean and have two labels, so the model may learn
"short clean domain = legitimate", which would fail on `mail.google.com` or `miaazienda-srl.it`.

## Mitigation: hand-made realistic test set

Since the training data cannot be fixed cheaply, I evaluate the models on an additional
test set built by hand (`data/realistic_test.csv`, not used for training):

- legitimate URLs with paths, query parameters, tracking parameters, fragments, `http://`,
  subdomains, long domains with hyphens and digits, non-English TLDs;
- phishing URLs of the "clean" kind (https, short, no path) so the shortcut does not help;
- how each URL was collected and labelled is documented in `data/README_realistic_test.md`.

Results (to be filled in):

| Model | Accuracy on dataset test split | Accuracy on realistic test set | Recall (phishing) | False positive rate (legitimate) |
|---|---|---|---|---|
| Hand-written rule | | | | |
| Random Forest | | | | |
| MLP | | | | |

I expect a large drop on the realistic set, especially in the false positive rate on legitimate URLs.
The size of that drop is the main result of this project, more than the accuracy on the original split.

## Ideas for improvement

- Remove features that encode the dataset artefact (`is_https`, `num_equals`, ...) and measure what is lost.
- Find an additional source of legitimate URLs with paths and queries (and document which new bias it introduces).
- URL entropy, bait words in the path, TLD encoding (not ordinal: one-hot, frequency or embedding).
- Character-level model (embedding + 1D CNN) compared with the MLP.
- Service with FastAPI or Gradio.

## Setup

```bash
py -3.12 -m venv .venv
pip install -r requirements.txt
```

`data/` and `models/` are not in Git: the Kaggle CSV must be copied by hand into `data/`.
