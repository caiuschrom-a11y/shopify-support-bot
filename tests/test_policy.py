"""Policy tests."""

from __future__ import annotations

import tempfile
from pathlib import Path

from src.policy import StorePolicy, load, policy_block


def test_load_minimal():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False, encoding="utf-8") as f:
        f.write("store_name: Test Store\nreturn_window_days: 30\n")
        p = Path(f.name)
    pol = load(p)
    assert pol.store_name == "Test Store"
    assert pol.return_window_days == 30


def test_policy_block_includes_faq():
    pol = StorePolicy(
        store_name="X",
        faq=[{"q": "Shipping?", "a": "3-5 days."}],
    )
    out = policy_block(pol)
    assert "Shipping?" in out
    assert "3-5 days." in out


def test_policy_block_handles_no_faq():
    pol = StorePolicy(store_name="X")
    out = policy_block(pol)
    assert "no FAQ entries" in out
