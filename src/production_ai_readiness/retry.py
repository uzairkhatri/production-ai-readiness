"""Offline fault injection for an ambiguous payment acknowledgement."""
from dataclasses import asdict, dataclass
import json
from typing import Callable

Charge = Callable[[str, int], str]
Handler = Callable[[Charge, str, int], str]


@dataclass(frozen=True)
class Result:
    attempts: int
    charges: int
    total_cents: int
    receipt_confirmed: bool
    events: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return (self.attempts == 2 and self.charges == 1
                and self.total_cents == 10000 and self.receipt_confirmed)


def check_retry(handler: Handler) -> Result:
    """Run a synchronous handler against an isolated in-memory payment provider."""
    ledger: dict[str, tuple[int, str]] = {}
    events = []
    attempts = 0

    def charge(key: str, cents: int) -> str:
        nonlocal attempts
        attempts += 1
        if not isinstance(key, str) or not key.strip() or type(cents) is not int or cents <= 0:
            raise ValueError("Expected a nonempty key and a positive integer cent amount")
        if key in ledger:
            amount, receipt = ledger[key]
            if amount != cents:
                raise ValueError("A key cannot be reused for a different amount")
            events.append("Replayed the original receipt")
            return receipt
        receipt = f"receipt-{len(ledger) + 1}"
        ledger[key] = cents, receipt
        events.append(f"Recorded charge of {cents} cents")
        if attempts == 1:
            events.append("Lost acknowledgement after commit")
            raise TimeoutError("Provider committed the payment before the timeout")
        return receipt

    try:
        response = handler(charge, "order-42", 10000)
    except TimeoutError:
        events.append("Handler returned an unresolved timeout")
        response = None
    confirmed = bool(ledger) and response == next(iter(ledger.values()))[1]
    return Result(attempts, len(ledger), sum(item[0] for item in ledger.values()),
                  confirmed, tuple(events))


def stable_key(charge: Charge, order: str, cents: int) -> str:
    try:
        return charge(order, cents)
    except TimeoutError:
        return charge(order, cents)


def fresh_key(charge: Charge, order: str, cents: int) -> str:
    try:
        return charge(order, cents)
    except TimeoutError:
        return charge(order + "-retry", cents)


def simulate(mode: str, output_format: str) -> int:
    handlers = {"unsafe": fresh_key, "safe": stable_key}
    names = list(handlers) if mode == "compare" else [mode]
    results = {name: check_retry(handlers[name]) for name in names}
    if output_format == "json":
        print(json.dumps({name: dict(asdict(r), passed=r.passed)
                          for name, r in results.items()}, indent=2))
    else:
        for name, r in results.items():
            print(f"{name} | {r.attempts} attempts | {r.charges} charges | "
                  f"${r.total_cents / 100:.2f} | {'PASS' if r.passed else 'FAIL'}")
            for event in r.events:
                print(f"  {event}")
    if mode == "compare":
        return int(results["unsafe"].charges != 2 or not results["safe"].passed)
    return int(not results[mode].passed)
