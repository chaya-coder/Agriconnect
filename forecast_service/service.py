"""Local Chronos-Bolt Tiny forecast service (free, CPU, Apache-2.0). Run in the translation venv:
   .tools/translate/venv/Scripts/python -m uvicorn service:app --port 8002   (from forecast_service/)"""
import torch
from chronos import BaseChronosPipeline
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="AgriConnect Chronos service")
pipe = BaseChronosPipeline.from_pretrained("amazon/chronos-bolt-tiny", device_map="cpu", torch_dtype=torch.float32)


class Req(BaseModel):
    contexts: list[list[float]]
    horizon: int = 4


@app.get("/health")
def health():
    return {"ok": True, "model": "amazon/chronos-bolt-tiny"}


@app.post("/predict")
def predict(r: Req):
    ctx = [torch.tensor(c, dtype=torch.float32) for c in r.contexts]
    q, _ = pipe.predict_quantiles(inputs=ctx, prediction_length=min(r.horizon, 64), quantile_levels=[0.1, 0.5, 0.9])
    return {"p10": q[:, :, 0].tolist(), "p50": q[:, :, 1].tolist(), "p90": q[:, :, 2].tolist()}
