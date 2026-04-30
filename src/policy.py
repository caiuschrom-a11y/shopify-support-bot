"""Per-store policy + FAQ corpus.

Stored as YAML on disk. The agent grounds its replies in this — never
makes up policy.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class StorePolicy:
    store_name: str
    voice: str = "friendly, concise, helpful"
    return_window_days: int = 30
    return_address: str = ""
    return_policy_url: str | None = None
    shipping_cutoff_pst: str = "14:00"
    international_ships: bool = True
    out_of_stock_action: str = "offer waitlist signup"
    escalate_on: list[str] = field(default_factory=lambda: [
        "fraud", "chargeback", "missing item", "broken", "damaged",
        "wrong item", "lawsuit", "report", "BBB", "attorney general",
    ])
    faq: list[dict[str, str]] = field(default_factory=list)  # [{q, a}]


def load(path: Path) -> StorePolicy:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return StorePolicy(
        store_name=raw["store_name"],
        voice=raw.get("voice", "friendly, concise, helpful"),
        return_window_days=int(raw.get("return_window_days", 30)),
        return_address=raw.get("return_address", ""),
        return_policy_url=raw.get("return_policy_url"),
        shipping_cutoff_pst=raw.get("shipping_cutoff_pst", "14:00"),
        international_ships=bool(raw.get("international_ships", True)),
        out_of_stock_action=raw.get("out_of_stock_action", "offer waitlist signup"),
        escalate_on=raw.get("escalate_on", []) or [],
        faq=raw.get("faq", []),
    )


def policy_block(p: StorePolicy) -> str:
    faq_lines = []
    for entry in p.faq:
        faq_lines.append(f"### {entry.get('q', '').strip()}\n{entry.get('a', '').strip()}")
    faq = "\n\n".join(faq_lines) or "(no FAQ entries configured)"

    return f"""## Store: {p.store_name}
Voice: {p.voice}
Return window: {p.return_window_days} days
Return address: {p.return_address or '(set in policy)'}
Returns URL: {p.return_policy_url or '(none)'}
Shipping cutoff: {p.shipping_cutoff_pst} PST
International shipping: {p.international_ships}

## FAQ
{faq}

## Escalation triggers (must escalate to a human)
{', '.join(p.escalate_on) if p.escalate_on else 'None configured'}
"""
