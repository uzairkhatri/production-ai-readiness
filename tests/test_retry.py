import json
import sys

import pytest

from production_ai_readiness.cli import main
from production_ai_readiness.retry import check_retry, fresh_key, stable_key


def test_first_call_commits_and_provider_state_is_isolated():
    unsafe = check_retry(fresh_key)
    assert (unsafe.attempts, unsafe.charges, unsafe.total_cents) == (2, 2, 20000)
    assert not unsafe.passed
    assert check_retry(stable_key).passed


def test_no_retry_and_wrong_receipt_fail():
    assert not check_retry(lambda charge, order, amount: charge(order, amount)).passed
    assert not check_retry(lambda *args: None).passed

    def wrong(*args):
        stable_key(*args)
        return "wrong"

    assert not check_retry(wrong).passed


def test_amount_change_rejected():
    def changed(charge, order, amount):
        try:
            charge(order, amount)
        except TimeoutError:
            return charge(order, amount + 1)

    with pytest.raises(ValueError, match="different amount"):
        check_retry(changed)


@pytest.mark.parametrize("mode,exit_code", [("compare", 0), ("unsafe", 1), ("safe", 0)])
def test_cli(mode, exit_code, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["cli", "simulate-payment", "--mode", mode, "--format", "json"])
    assert main() == exit_code
    report = json.loads(capsys.readouterr().out)
    assert set(report) == ({"unsafe", "safe"} if mode == "compare" else {mode})
    for name, result in report.items():
        assert result["passed"] == (name == "safe")
