"""Tiny storefront UI that proxies to the orders service."""
import os

import httpx
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse

from app.metrics import instrument

SERVICE = "frontend"
VERSION = os.getenv("APP_VERSION", "dev")
ORDERS_URL = os.getenv("ORDERS_URL", "http://orders.orders.svc.cluster.local")

app = FastAPI(title="frontend", version=VERSION)
instrument(app, SERVICE)

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>EKS GitOps Shop</title>
<style>body{{font-family:system-ui;max-width:640px;margin:40px auto;padding:0 16px}}
input,button{{padding:8px;margin:4px 0}}code{{background:#eee;padding:2px 4px}}</style></head>
<body><h1>EKS GitOps Shop</h1><p>Version <code>{version}</code></p>
<form method="post" action="/buy"><input name="item" placeholder="Item" required>
<input name="amount" type="number" step="0.01" min="1" placeholder="Amount (INR)" required>
<button type="submit">Place order</button></form>{result}</body></html>"""


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": SERVICE, "version": VERSION}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return PAGE.format(version=VERSION, result="")


@app.post("/buy", response_class=HTMLResponse)
def buy(item: str = Form(...), amount: float = Form(...)) -> str:
    try:
        r = httpx.post(f"{ORDERS_URL}/orders", json={"item": item, "amount": amount}, timeout=5.0)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="order service error") from exc
    o = r.json()
    return PAGE.format(version=VERSION, result=f"<p>Order <code>{o['order_id']}</code>: {o['status']}</p>")
