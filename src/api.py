from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Phishing URL Detector")


class UrlRequest(BaseModel):
    url: str = Field(min_length=1)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(request: UrlRequest):
    return {"url": request.url, "random_forest": 0.5, "mlp": 0.5}