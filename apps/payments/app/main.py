"""Payments service.

FAILURE_RATE (0.0-1.0) lets you ship a deliberately "bad" release and watch
Argo Rollouts' canary analysis detect the 5xx spike and roll it back.
"""
import os
import random
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.metrics import instrument

SERVICE = "payments"
VERSION = os.getenv("APP_VERSION", "dev")
FAILURE_RATE = float(os.getenv("FAILURE_RATE", "0"))

app = FastAPI(title="payments", version=VERSION)
instrument(app, SERVICE)


class PaymentRequest(BaseModel):
    order_id: str
    amount: float = Field(gt=0)
    currency: str = "INR"


class PaymentResponse(BaseModel):
    payment_id: str
    order_id: str
    status: str


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": SERVICE, "version": VERSION}


@app.get("/readyz")
def readyz() -> dict:
    return {"status": "ready"}


@app.post("/payments", response_model=PaymentResponse, status_code=201)
def create_payment(req: PaymentRequest) -> PaymentResponse:
    if random.random() < FAILURE_RATE:
        raise HTTPException(status_code=503, detail="payment gateway unavailable")
    return PaymentResponse(payment_id=str(uuid.uuid4()), order_id=req.order_id, status="CAPTURED")
