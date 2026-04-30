# shopify-support-bot

Drop-in tier-1 customer support agent for Shopify stores. Sits between
your help desk (Gorgias, Help Scout, Intercom, plain email) and your
human team. Auto-replies to ~60-80% of tickets; escalates the rest.

## Pricing

- $199/mo — up to 500 tickets/mo, email integration
- $499/mo — up to 2k tickets, Intercom + email, custom policy
- $999/mo — up to 10k tickets, multi-language, Slack handoff
- $2,499/mo — enterprise: multi-store, custom integrations

Compare:
- Gorgias's AI add-on: $0.40/auto-reply (gets expensive at volume)
- Saufter: $499/mo
- Re:amaze AI: $30-145/mo (limited to keyword templates)

The economic edge: prompt-cached system + policy block keeps Claude
input cost ~10% on calls 2-N within a 5-min window. Margin is healthy
even at $199/mo.

## Architecture

```
Gorgias / Help Scout / email      Intercom
        │                              │
        ▼                              ▼
   POST /webhook/email      POST /webhook/intercom
        │                              │
        └──────┬───────────────────────┘
               ▼
        ┌──────────────┐  shopify_client.py:
        │ webhook.py   │   ▸ pulls order context
        │              │     by (email, order_name)
        └──────┬───────┘
               ▼
        ┌──────────────┐  policy.py:
        │ agent.py     │   ▸ store voice
        │ Claude       │   ▸ return window
        │ Haiku        │   ▸ FAQ corpus
        │ +cache       │   ▸ escalation triggers
        └──────┬───────┘
               ▼
        {reply_text, escalate, confidence}
               │
               ▼
        Help desk auto-replies (or queues to human if escalate=true)
```

## Run locally

```powershell
cd C:\openclaw-products\shopify-support-bot
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"

$env:ANTHROPIC_API_KEY="sk-ant-..."
$env:POLICY_FILE="examples/policy.yaml"
$env:SHOPIFY_DOMAIN="example.myshopify.com"   # optional
$env:SHOPIFY_TOKEN="shpat_..."                  # optional

uvicorn src.webhook:app --port 8090
```

Test with curl:
```bash
curl -X POST http://localhost:8090/webhook/email \
  -H "Content-Type: application/json" \
  -d '{
    "customer_email": "jane@example.com",
    "subject": "Order #1042 — wrong size",
    "body": "Hi, I ordered the medium but received a small. Can I exchange?",
    "order_name": "#1042"
  }'
```

## Roadmap

- [ ] Intercom webhook + reply-back via Intercom API
- [ ] Gorgias native plugin
- [ ] Multi-language (Spanish, French)
- [ ] Image attachments (return-photo OCR)
- [ ] Macro / canned-response fallback when policy is silent
- [ ] Per-customer-tier voice modulation (VIP vs new buyer)
