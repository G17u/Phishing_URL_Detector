from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from contextlib import asynccontextmanager

from src.model_loader import get_model
from src.predictor import predict as run_prediction
from src.exceptions import *
from src.model_scanner import list_models, list_versions, find_version_data
from config import *

@asynccontextmanager
async def lifespan(app: FastAPI):

    # STARTUP
    print("Starting application...")

    yield

    # SHUTDOWN
    print("Closing application...")

app = FastAPI(title="Phishing URL Detector",
              lifespan=lifespan)


class UrlRequest(BaseModel):
    url: str = Field(min_length=1)
    model_name: str
    model_version: str

class CompareRequest(BaseModel):
    model_list: list[list[str]]


@app.get("/health")
def health():
    return {"status": "ok"}

# returns the name of all models
@app.get("/models")
def models():
    try:
        return list_models(MODELS_DIR)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Server Error"
        )


# returns all available versiones (es. v1, v2, v3)
@app.get("/models/{model_name}/versions")
def versions(model_name: str):
    try:
        model_versions = list_versions(MODELS_DIR, model_name)
    except ModelNotFoundException as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Server Error"
        )
    
    version_list = []
    for d in model_versions:
        version_list.append(d["version"])
    return version_list

@app.get("/models/{model_name}/versions/{version}")
def version_data(model_name: str, version: str):
    
    try:
        data = find_version_data(MODELS_DIR, model_name, version)
    except ModelNotFoundException as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Server Error"
        )
    
    return {
        "path": data["path"],
        "metadata": data["metadata"],
        "metrics": data["metrics"]
    }


@app.post("/compare")
def compare(request: CompareRequest):

    res = []

    for model_and_version in request.model_list:
        
        if (model_and_version == None) or (len(model_and_version) != 2) or (model_and_version[0] == None) or (model_and_version[1] == None):
            raise HTTPException(
                status_code=400,
                detail="Model list incorrect"
            )
        
        try:
            data = find_version_data(MODELS_DIR, model_and_version[0], model_and_version[1])
        except ModelNotFoundException as exc:
            raise HTTPException(
                status_code=404,
                detail=str(exc)
            )
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail="Server Error"
            )
        
        res.append(data)
    
    return res



@app.post("/predict")
def predict(request: UrlRequest):

    try:

        model = get_model(request.model_name, request.model_version)        
        ans = run_prediction(request.url, model)

        return {"url": request.url, 
                "requested_model": request.model_name, 
                "requested_model_version": request.model_version,
                "answer": ans
                }
    except InvalidURLError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )
    except URLTooLongError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )
    except ModelNotFoundException as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Server Error"
        )