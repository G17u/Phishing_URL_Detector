# Phishing URL Detector

Estimates whether a URL is phishing from **the URL string alone**: no page download, no external lookups.
Two model families (a Random Forest and a PyTorch neural network) are trained on 16 hand-crafted features, served through a FastAPI service that discovers models from the file system, and explored with a small desktop GUI.

The most interesting result of the project is not the score but what the score hides: the dataset is biased, so the near-perfect metrics **do not measure real-world performance**.

## Highlights

- **Dataset analysis:** identified sampling bias and shortcut learning in a popular Kaggle phishing dataset, and quantified it (see below).
- **Leak-free pipeline:** train/validation/test split by domain; features that need the HTML page or dataset-wide statistics are excluded.
- **Models are folders, not code:** a trained model is a directory with its weights, `metadata.json` and `metrics.json`. Drop a new one into `models/` and the API serves it, with no code changes.
- **REST API (FastAPI):** versioned models, side-by-side comparison, lazy loading with an LRU cache, errors mapped to HTTP status codes.
- **Desktop GUI (PySide6):** prediction and model comparison, talking to the API only.

## The dataset is biased

Almost all legitimate URLs in the dataset are bare homepages, unlike real traffic.

| Mean value | Legitimate | Phishing |
|---|---|---|
| Uses https | 100% | 49% |
| URL length (characters) | 15.2 | 36.7 |
| Digits per URL | 0.05 | 4.2 |
| `=`, `?`, `&`, `@` | never | present |

- No legitimate URL has a path or a query string, and all of them use https.
- Only about 2.2% of phishing URLs look the same way (https, nothing after the host).
- So the rule "no https, or anything after the host, means phishing" would reach about 99% accuracy with no learning (estimated from these figures, not measured).
- The models can learn this shortcut: a legitimate link such as `http://example.com` or `https://example.com/offer?utm_source=mail` is likely to be misclassified.

The takeaway: a very high score on a test split is not enough, the data behind it has to be representative.

## Models and results

Data: Kaggle CSV with 235,795 URLs (PhiUSIIL), 57% legitimate and 43% phishing. 14 URLs rejected by input validation (too long or with invalid characters, all phishing) leave 235,781, split by domain into train (165,451), validation (35,363) and test (34,967).

Test set: 34,967 URLs (20,233 legitimate, 14,734 phishing), decision threshold 0.5.

| Model | Precision | Recall | PR-AUC | False positives | Missed phishing |
|---|---|---|---|---|---|
| Random Forest | 99.70% | 98.95% | 0.9976 | 44 | 154 |
| PyTorch MLP (16-32-16-8-1, Leaky ReLU) | 99.82% | 98.94% | 0.9974 | 26 | 156 |

The two models are practically equivalent. Given the bias above, the numbers say more about the dataset than about the models.

**Features** (`src/features.py`): length (`url_len`, `domain_len`, `tld_len`, `num_of_labels`), scheme and host (`is_https`, `is_domain_ip`), composition (`num_letters`, `letter_ratio`, `num_digits`, `digit_ratio`, `special_char_ratio`, `char_continuation_rate`), symbols (`num_equals`, `num_qmarks`, `num_ampersand`, `num_at`).

## Architecture

The project has two halves that only meet through the feature functions and the model folder format:

- **Serving** (`api/`, `src/`, `gui/`): uses ready-made models to answer requests.
- **Training** (`training/`): creates new models and saves them.

```
config.py                  all paths, in one place
api/api.py                 FastAPI endpoints
gui/                       desktop interface (talks to the API over HTTP only)
src/                       serving code
  features.py                feature functions + registry {name: function}
  model_scanner.py           lists models/versions by reading the JSON files
  model_loader.py            loads a model (+ LRU cache)
  models.py                  one wrapper class per framework, same interface
  predictor.py               URL -> features -> probability -> class
training/                  data preparation and one training script per model type
data/<dataset>/            raw and processed data (not in Git)
models/<name>/<vN>/        trained models (not in Git)
```

Dependencies go one way: `gui → api → src → config` and `training → src → config`. `src` never imports from `api` or `training`, so serving and training cannot break each other. Training reuses `src/features.py`, which guarantees features are computed identically at training time and at prediction time.

### A model is a folder

```
models/pytorch_test/v1/
├── URLPhishingDetector.pth    weights
├── metadata.json              what the model is and how to use it
└── metrics.json               how good it is (confusion matrix, precision, recall, PR-AUC, test set)
```

```json
{
  "name": "pytorch_test", "version": 1, "framework": "pytorch",
  "dataset": "phiusiil", "threshold": 0.5,
  "feature_names": ["url_len", "is_https", "is_domain_ip", "..."],
  "scaler": {"mean": ["..."], "std": ["..."]},
  "architecture": {"type": "mlp", "layers": [16, 32, 16, 8, 1], "activation_function": "leaky_relu"}
}
```

The code is generic and everything that distinguishes a model lives in its files:

- **Feature registry:** `metadata.json` lists feature *names*; the predictor looks each one up and computes it, so different models can use different features.
- **Loader per framework:** returns a wrapper exposing `predict_proba(X)`. Scaling and framework-specific details stay inside the wrapper, so the predictor does not know whether it is calling PyTorch or scikit-learn.
- **Discovery + cache:** the API scans `models/`; models are loaded on first use and the 4 most recently used are kept in memory.
- **Versions are never overwritten:** retraining creates `v2`, `v3`, ...

New version, new model or new dataset means new files, not new logic. A new algorithm needs one loader class; a new feature needs one function and one registry line.

## API

| Endpoint | Description |
|---|---|
| `GET /health` | liveness check |
| `GET /models` | names of the available models |
| `GET /models/{name}/versions` | versions of a model |
| `GET /models/{name}/versions/{version}` | metadata and metrics of a version |
| `POST /compare` | metadata and metrics for a list of `[name, version]` pairs |
| `POST /predict` | classify a URL with a chosen model and version |

Everything except `/predict` reads only the JSON files, never the weights.

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"url": "http://secure-login.example.com/verify?id=1", "model_name": "pytorch_test", "model_version": "v1"}'
```
```json
{
  "url": "http://secure-login.example.com/verify?id=1",
  "requested_model": "pytorch_test",
  "requested_model_version": "v1",
  "answer": {"prediction": 1, "probability": 0.97, "is_phishing": true}
}
```
(the probability above is illustrative)

Errors map to status codes: `400` invalid or too-long URL, `404` unknown model or version, `500` unexpected error. Interactive docs are at `/docs`.

## GUI

A PySide6 desktop app with three pages: a home page, a **prediction** page (pick a model and version, see its dataset, architecture and metrics, then classify a URL) and a **comparison** page (add models one after another and read their statistics side by side). It only calls the API, and network calls run in background threads so the window never freezes.

The GUI was not the focus of this project, so it was written almost entirely by AI (Claude). My part was deciding how to structure it: the three pages, the rule that it talks to the API only, and what information to show.

## Usage

Python 3.12, CPU only. `data/` and `models/` are not in Git, so the dataset has to be added by hand. Always run from the project root, with `-m`.

```bash
pip install -r requirements.txt


# prepare data and train (expects the CSV in data/phiusiil/)
# WARNING: still needs to be implemented fully
python -m training.data_prep.phiusiil.features_creation
python -m training.data_prep.phiusiil.split
python -m training.pytorch_test.train

# serve and explore
uvicorn api.api:app --reload
python -m gui.main
```

## Limitations and next steps

- Retrain on data with realistic legitimate URLs (paths, query strings, http); until then the scores are experimental.
- Treat anomalous URLs (too long, strange characters) as "suspicious" instead of rejecting them: all 14 rejected URLs in the dataset were phishing.
- Probabilities are estimates, not guarantees.
- Model files are loaded with `joblib` / `torch.load`, which use pickle: only load files you trust (PyTorch weights are loaded with `weights_only=True`).
- Training is not yet modular: each model has its own script, and a generic training pipeline (shared evaluation and automatic saving of new versions into `models/`) is still to be written.