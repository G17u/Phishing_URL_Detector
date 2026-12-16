from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal

from contextlib import asynccontextmanager

from src.model_loader import get_model
from src.predictor import predict as run_prediction
from src.exceptions import *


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


@app.get("/health")
def health():
    return {"status": "ok"}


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
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )