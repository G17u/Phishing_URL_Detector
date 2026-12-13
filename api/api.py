from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal

from contextlib import asynccontextmanager

from src.model_loader import load_model
from src.predictor import predict as run_prediction
from src.exceptions import *


@asynccontextmanager
async def lifespan(app: FastAPI):

    # STARTUP
    print("Loading models...")

    app.state.pytorch_model, app.state.pytorch_mean, app.state.pytorch_std = load_model("pytorch")
    app.state.random_forest_model = load_model("random_forest")

    print("Models loaded!")

    yield

    # SHUTDOWN
    print("Closing application...")

app = FastAPI(title="Phishing URL Detector",
              lifespan=lifespan)


class UrlRequest(BaseModel):
    url: str = Field(min_length=1)
    model_type: Literal["pytorch", "random_forest"]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(request: UrlRequest):

    try:
        if request.model_type == "pytorch":
            ans = run_prediction(url=request.url, model_type=request.model_type, model=app.state.pytorch_model, mean=app.state.pytorch_mean, std=app.state.pytorch_std)
        
        elif request.model_type == "random_forest":
            ans = run_prediction(url=request.url, model_type=request.model_type, model=app.state.random_forest_model)
        
        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported model type"
            )


        return {"url": request.url, 
                "requested_model": request.model_type, 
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
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Error in elaborating prediction"
        )