"""Orders service - persists orders and calls the payments service."""
import os
import uuid

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.metrics import instrument
from app.store import build_store

SERVICE = "orders"
VERSION = os.getenv("APP_VERSION", "dev")
PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://payments.payments.svc.cluster.local")

app = FastAPI(title="orders", version=VERSION)
instrument(app, SERVICE)
store = build_store()


class OrderRequest(BaseModel):
    item: str = Field(min_length=1)
    amount: float = Field(gt=0)


def charge(order_id: str, amount: float) -> dict:
    resp = httpx.post(f"{PAYMENTS_URL}/payments", json={"order_id": order_id, "amount": amount}, timeout=3.0)
    resp.raise_for_status()
    return resp.json()


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": SERVICE, "version": VERSION}


@app.get("/readyz")
def readyz() -> dict:
    if not store.ping():
        raise HTTPException(status_code=503, detail="database unreachable")
    return {"status": "ready"}


@app.post("/orders", status_code=201)
def create_order(req: OrderRequest) -> dict:
    order = {"order_id": str(uuid.uuid4()), "item": req.item, "amount": req.amount,
             "status": "PENDING", "payment_id": None}
    store.save(order)
    try:
        payment = charge(order["order_id"], req.amount)
    except httpx.HTTPError as exc:
        order["status"] = "PAYMENT_FAILED"
        store.save(order)
        raise HTTPException(status_code=502, detail=f"payment failed: {exc}") from exc
    order |= {"status": "CONFIRMED", "payment_id": payment["payment_id"]}
    store.save(order)
    return order


@app.get("/orders/{order_id}")
def get_order(order_id: str) -> dict:
    order = store.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="order not found")
    return order
