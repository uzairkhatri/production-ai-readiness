import json
import sys

import pytest

from production_ai_readiness.cli import main
from production_ai_readiness.scenarios import TokenBudget, run_request, scenarios


def test_simulations():
    payment, outage, loop = scenarios()
    for row in (payment, outage, loop):
        assert row["safe"]["passed"] and not row["unsafe"]["passed"]
    assert payment["safe"]["metric"] == "$100.00"
    assert payment["unsafe"]["metric"] == "$200.00"
    assert outage["safe"]["metric"] == "Recovered"
    assert loop["safe"]["metric"] == "1,000"
    assert loop["unsafe"]["metric"] == "3,000"


def test_transient_recovery_skips_fallback():
    calls = []

    def primary():
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError()
        return "ok"

    reply, events = run_request(primary, lambda: pytest.fail("unexpected fallback"))
    assert reply == "ok" and len(events) == len(calls) == 2


def test_outage_is_bounded_and_other_errors_propagate():
    def down():
        raise TimeoutError()

    reply, events = run_request(down, down, 3)
    assert reply is None and len(events) == 5
    with pytest.raises(ValueError):
        run_request(down, down, 0)
    with pytest.raises(ValueError):
        run_request(lambda: int("invalid"), lambda: "unexpected")


@pytest.mark.parametrize("value", [-1, True, 1.2, "100"])
def test_invalid_limits_and_reservations(value):
    with pytest.raises(ValueError):
        TokenBudget(value)
    with pytest.raises(ValueError):
        TokenBudget(100).reserve(value)


def test_reservations():
    budget = TokenBudget(500)
    assert budget.reserve(300)
    assert not budget.reserve(201)
    assert budget.reserve(200)
    assert not budget.reserve(1)
    assert budget.used == 500
    with pytest.raises(ValueError):
        budget.reserve(0)


def test_replay_includes_runtime_results_and_protects_existing_output(tmp_path, monkeypatch):
    path = tmp_path / "demo.html"
    monkeypatch.setattr(sys, "argv", ["cli", "replay", "--output", str(path)])
    assert main() == 0
    rows = json.JSONDecoder().raw_decode(path.read_text().split("const data=", 1)[1])[0]
    assert rows == json.loads(json.dumps(list(scenarios())))
    path.write_text("keep")
    assert main() == 2 and path.read_text() == "keep"
