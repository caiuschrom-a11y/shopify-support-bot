"""Lightweight Shopify Admin API client for the read-only fields we need.

Only orders, products, and customers — everything else stays out of
scope. Auth: OAuth or private-app token, set in env per-store.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass
class StoreCreds:
    shop_domain: str          # e.g. "example.myshopify.com"
    access_token: str         # Admin API token


def _client(creds: StoreCreds) -> httpx.Client:
    return httpx.Client(
        base_url=f"https://{creds.shop_domain}/admin/api/2024-10",
        headers={"X-Shopify-Access-Token": creds.access_token, "Content-Type": "application/json"},
        timeout=30.0,
    )


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def get_order(creds: StoreCreds, order_id: str) -> dict[str, Any]:
    with _client(creds) as c:
        r = c.get(f"/orders/{order_id}.json")
        r.raise_for_status()
        return r.json()["order"]


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def find_order_by_email_and_name(creds: StoreCreds, email: str, order_name: str) -> dict[str, Any] | None:
    with _client(creds) as c:
        r = c.get("/orders.json", params={"email": email, "name": order_name, "status": "any", "limit": 1})
        r.raise_for_status()
        orders = r.json().get("orders", [])
        return orders[0] if orders else None


def order_summary(order: dict[str, Any]) -> str:
    """One-paragraph summary suitable for context to Claude."""
    name = order.get("name", "?")
    fulfillment_status = order.get("fulfillment_status") or "unfulfilled"
    financial = order.get("financial_status") or "?"
    items = ", ".join(li.get("title", "?") for li in order.get("line_items", [])[:5])
    tracking = []
    for f in order.get("fulfillments", []) or []:
        for tn in f.get("tracking_numbers", []) or []:
            tracking.append(tn)
    track_str = "; ".join(tracking) or "(no tracking yet)"
    return (
        f"Order {name}: financial={financial}, fulfillment={fulfillment_status}. "
        f"Items: {items}. Tracking: {track_str}."
    )
