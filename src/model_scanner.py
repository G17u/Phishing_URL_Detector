from pathlib import Path
import json

from src.exceptions import ModelNotFoundException

NECESSARY_FILES = ["metadata.json", "metrics.json"]


def _is_valid_version(version_dir: Path) -> bool:
    return version_dir.is_dir() and all((version_dir / name).is_file() for name in NECESSARY_FILES)


# sorts versions correctly, v1 before v10, non standard names at the end
def _version_key(version_dir: Path):
    num = version_dir.name.removeprefix("v")
    return (0, int(num), "") if num.isdigit() else (1, 0, version_dir.name)


def _valid_versions(model_dir: Path) -> list[Path]:
    return sorted((v for v in model_dir.iterdir() if _is_valid_version(v)), key=_version_key)


def list_models(models_dir: Path) -> list[str]:
    model_names = []

    # check all models present in model directory
    for model in sorted(models_dir.iterdir()):

        # a model is listed only if it has at least one valid version
        if model.is_dir() and _valid_versions(model):
            model_names.append(model.name)

    return model_names


def list_versions(models_dir: Path, model_name: str) -> list[dict]:
    directory = models_dir / model_name
    if not directory.is_dir():
        raise ModelNotFoundException(f"Model '{model_name}' not found")

    model_data = []

    for version in _valid_versions(directory):

        
        with (version / "metadata.json").open("r", encoding="utf-8") as f:
            metadata = json.load(f)
        with (version / "metrics.json").open("r", encoding="utf-8") as f:
            metrics = json.load(f)


        model_data.append({
            "version": version.name,
            "path": version,
            "metadata": metadata,
            "metrics": metrics,
        })

    return model_data

def find_version_data(models_dir: Path, model_name: str, model_version: str):
    versions = list_versions(models_dir, model_name)

    for v in versions:
        if v["version"] == model_version:
            return v

    raise ModelNotFoundException(f"Version '{model_version}' of '{model_name} not found'")