from src.models import Model
from src.features import *
from src.exceptions import *

import numpy as np

FEATURE_FUNCTIONS = {
        "url_len": url_len,
        "is_https": is_https,
        "is_domain_ip": is_domain_ip,
        "domain_len": domain_len,
        "tld_len": tld_len,
        "char_continuation_rate": char_continuation_rate,
        "num_of_labels": num_of_labels,
        "num_letters": num_letters,
        "letter_ratio": letter_ratio,
        "num_digits": num_digits,
        "digit_ratio": digit_ratio,
        "num_equals": num_equals,
        "num_qmarks": num_qmarks,
        "num_ampersand": num_ampersand,
        "num_at": num_at,
        "special_char_ratio": special_char_ratio
}

def predict(url: str, model: Model) -> dict:

    # I could have exceptions here
    try: 
        o, host, new_url = prepare_url(url)
    except InvalidURLError:
        raise InvalidURLError(f"Invalid URL submitted")
    except URLTooLongError:
        raise URLTooLongError(f"URL too long: be carefull, it might be phishing")


    feature_list = []
    for feature in model.metadata["feature_names"]:
        func = FEATURE_FUNCTIONS[feature]
        res = func(o, host, new_url)
        feature_list.append(res)

    features_np = np.array(feature_list, dtype=np.float32).reshape(1, -1)
    
    probability = model.predict_proba(features_np)
    prediction = int(probability >= model.metadata["threshold"])
    
    return {
        "prediction": prediction,
        "probability": probability,
        "is_phishing": prediction == 1
    }