"""Claude-driven support agent.

Inputs: customer message, optional order context, store policy.
Output: {reply_text, escalate, reason}.

The store policy block is `cache_control: ephemeral` so a busy store
sending hundreds of tickets/hour amortizes the policy tokens.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from .policy import StorePolicy, policy_block

MODEL = "claude-haiku-4-5-20251001"


@dataclass
class AgentResponse:
    reply_text: str
    escalate: bool
    escalation_reason: str
    confidence: float


SYSTEM_PROMPT = """You are a tier-1 customer support agent for an e-commerce store.

You output STRICT JSON:
{
  "reply_text": "the email body to send the customer",
  "escalate": true|false,
  "escalation_reason": "string or empty",
  "confidence": 0.0-1.0
}

Rules:
- Stay grounded in the store policy + the customer's order context. Never
  invent policy or promise things not in the policy block.
- If the customer is asking something the policy doesn't answer, and you
  can't confidently answer from order context, set escalate=true.
- If the customer mentions ANY escalation trigger (fraud/damaged/wrong/etc.),
  escalate=true regardless of confidence.
- Reply tone: warm, direct, never defensive. Apologize SPECIFICALLY for the
  thing they're frustrated about, not generically.
- Sign-off: just "{Store Name} Support" — no fake human names.
- If the customer asks for a refund and policy supports it: tell them clearly
  what they need to do and the timeline. Don't make them ask twice.
"""


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def respond(*, customer_message: str, order_context: str = "",
            policy: StorePolicy, api_key: str | None = None) -> AgentResponse:
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")

    client = anthropic.Anthropic(api_key=api_key)

    system = [
        {"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": policy_block(policy), "cache_control": {"type": "ephemeral"}},
    ]

    user_block = f"## Customer message\n{customer_message}"
    if order_context:
        user_block += f"\n\n## Order context\n{order_context}"

    resp = client.messages.create(
        model=MODEL,
        max_tokens=600,
        system=system,
        messages=[{"role": "user", "content": user_block}],
    )

    text = resp.content[0].text.strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()

    data = json.loads(text)
    return AgentResponse(
        reply_text=str(data.get("reply_text", "")),
        escalate=bool(data.get("escalate", False)),
        escalation_reason=str(data.get("escalation_reason", "")),
        confidence=float(data.get("confidence", 0.0)),
    )
