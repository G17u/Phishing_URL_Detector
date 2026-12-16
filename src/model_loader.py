from functools import lru_cache
from pathlib import Path

from config import MODELS_DIR
from src.models import Model, PytorchModel, SklearnModel
from src.model_scanner import find_version_data

from src.exceptions import *

MAX_CACHED_MODELS = 4

@lru_cache(maxsize=MAX_CACHED_MODELS)
def get_model(name: str, version: str) -> Model:
    return load_model(MODELS_DIR, name, version)


def load_model(models_dir: Path, model_name: str, model_version: str) -> Model:

    # this could give an exception if the model is not found
    # the api will decide what to do in that case
    data = find_version_data(models_dir, model_name, model_version)
    full_path = data["path"]

    
    if data["metadata"]["framework"] == "sklearn":
        return SklearnModel.load(full_path, data["metadata"])
    elif data["metadata"]["framework"] == "pytorch":
        return PytorchModel.load(full_path, data["metadata"])
    else:
        raise JsonFilesErrorException(f"Metadata of model corrupted")