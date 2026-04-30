"""FastAPI webhook receiver.

Routes:
  POST /webhook/email  — your help-desk forwards customer emails here
  POST /webhook/intercom  — Intercom message-created webhook (Intercom App)
  GET  /healthz
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from . import agent, shopify_client
from .policy import load as load_policy

app = FastAPI(title="shopify-support-bot")


class IncomingEmail(BaseModel):
    customer_email: str
    customer_name: str | None = None
    subject: str
    body: str
    order_name: str | None = None        # e.g. "#1042"


def _policy_path() -> Path:
    p = os.environ.get("POLICY_FILE", "policy.yaml")
    if not Path(p).exists():
        raise HTTPException(500, f"policy file missing: {p}")
    return Path(p)


def _shopify_creds() -> shopify_client.StoreCreds | None:
    domain = os.environ.get("SHOPIFY_DOMAIN")
    token = os.environ.get("SHOPIFY_TOKEN")
    if not domain or not token:
        return None
    return shopify_client.StoreCreds(shop_domain=domain, access_token=token)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/webhook/email")
def email_webhook(payload: IncomingEmail) -> dict:
    policy = load_policy(_policy_path())

    order_context = ""
    creds = _shopify_creds()
    if creds and payload.order_name:
        order = shopify_client.find_order_by_email_and_name(creds, payload.customer_email, payload.order_name)
        if order:
            order_context = shopify_client.order_summary(order)

    full_message = f"Subject: {payload.subject}\n\n{payload.body}"
    response = agent.respond(customer_message=full_message, order_context=order_context, policy=policy)

    return {
        "reply_text": response.reply_text,
        "escalate": response.escalate,
        "escalation_reason": response.escalation_reason,
        "confidence": response.confidence,
        "order_context": order_context or None,
    }
