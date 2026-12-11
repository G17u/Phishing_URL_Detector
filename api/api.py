from fastapi import FastAPI
from pydantic import BaseModel, Field

from contextlib import asynccontextmanager

from src.model_loader import load_model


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


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(request: UrlRequest):
    return {"url": request.url, "random_forest": 0.5, "mlp": 0.5}