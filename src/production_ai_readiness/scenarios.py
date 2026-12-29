"""Deterministic failure traces. All time, spend and provider activity are simulated."""
from dataclasses import asdict, dataclass
from typing import Callable

from .retry import check_retry, fresh_key, stable_key


@dataclass(frozen=True)
class Trace:
    metric: str
    outcome: str
    events: tuple[str, ...]
    passed: bool


def payment(protected: bool) -> Trace:
    result = check_retry(stable_key if protected else fresh_key)
    return Trace(f"${result.total_cents / 100:.2f}", "Total charged", result.events, result.passed)


def run_request(primary: Callable[[], str], fallback: Callable[[], str] | None,
                attempts: int = 2) -> tuple[str | None, list[str]]:
    """Bound synchronous attempts. Only retry timeouts and connection failures."""
    if type(attempts) is not int or attempts < 1:
        raise ValueError("attempts must be a positive integer")
    events = []
    for i in range(attempts):
        try:
            reply = primary()
        except (TimeoutError, ConnectionError) as error:
            events.append(f"Primary {i + 1} · {type(error).__name__}")
        else:
            events.append(f"Primary {i + 1} · response received")
            return reply, events
    if fallback is not None:
        try:
            reply = fallback()
        except (TimeoutError, ConnectionError) as error:
            events.append(f"Fallback · {type(error).__name__}")
        else:
            events.append("Fallback · response received")
            return reply, events
    events.append("Request failed")
    return None, events


def outage(protected: bool) -> Trace:
    def offline():
        raise TimeoutError()

    reply, events = run_request(offline, (lambda: "ok") if protected else None)
    return Trace("Recovered" if reply else "Failed", "Request status", tuple(events), reply == "ok")


@dataclass
class TokenBudget:
    limit: int
    used: int = 0

    def __post_init__(self):
        if (type(self.limit) is not int or type(self.used) is not int
                or not 0 <= self.used <= self.limit):
            raise ValueError("Expected a nonnegative integer budget and valid initial usage")

    def reserve(self, tokens: int) -> bool:
        """Reserve a call's worst-case input plus output before invoking it."""
        if type(tokens) is not int or tokens <= 0:
            raise ValueError("Expected a positive token count")
        if self.used + tokens > self.limit:
            return False
        self.used += tokens
        return True


def loop(protected: bool) -> Trace:
    budget = TokenBudget(1200)
    events = []
    total = 0
    for step in range(1, 7):  # A hard ceiling keeps even the unsafe example finite.
        if protected and not budget.reserve(500):
            events.append(f"Call {step} blocked · {budget.limit - budget.used} tokens left")
            break
        total += 500
        events.append(f"Call {step} · {total:,} tokens used")
    return Trace(f"{total:,}", "Tokens used", tuple(events), total <= budget.limit)


def scenarios():
    for title, description, run in [
        ("Payment retry", "A $100 charge succeeds but the acknowledgement is lost. "
         "Compare a fresh retry key with the original key.", payment),
        ("Provider outage", "Both primary attempts time out. Compare a single provider "
         "with a fallback that responds.", outage),
        ("Agent loop", "Each call uses 500 tokens. Compare six repeated calls with a "
         "1,200-token budget checked before each call.", loop),
    ]:
        yield dict(title=title, description=description, unsafe=asdict(run(False)),
                   safe=asdict(run(True)))
