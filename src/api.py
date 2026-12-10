"""FastAPI application for the LLM inference service."""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import model
from .config import MAX_INPUT_LENGTH, MODEL_NAME
from .metrics import get_metrics, record_latency, record_request
from .service import generate_response

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the model once when the server starts, not on every request."""
    model.load_model()
    yield


app = FastAPI(title="LLMOps Assignment 3", lifespan=lifespan)


class PredictionRequest(BaseModel):
    """Request body for model inference."""

    text: str = Field(min_length=1, max_length=MAX_INPUT_LENGTH)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "model_loaded": model.is_loaded(),
    }


@app.post("/predict")
def predict(request: PredictionRequest):
    start = time.perf_counter()
    try:
        return generate_response(request.text)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        # Log the details for operators; return a generic message to clients.
        logger.exception("Inference failed")
        raise HTTPException(status_code=500, detail="inference failed") from error
    finally:
        record_request()
        record_latency(time.perf_counter() - start)


@app.get("/metrics")
def metrics():
    return get_metrics()
