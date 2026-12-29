# Production AI Readiness

Scan a Python AI project for implementation signals across eight areas. The scanner parses source without running it. A high score cannot establish that controls work.

[Ten open-source audits](benchmarks/README.md) show where the scanner confused API lookups with retrieval and how those matches changed.

## Quick start

From a checkout with Python 3.10+ in a virtual environment, run

```bash
python -m pip install -e .
production-ai-readiness audit examples/sample-ai-app
production-ai-readiness audit examples/production-ready
python examples/production-ready/app.py
```

Enter `no` to withhold the answer. The second example is a small, incomplete exercise despite its directory name. [Walk through the checks](docs/demo.md).

Scan your application directory to keep unrelated demos out of the score. Replace the path below with your own.

```bash
production-ai-readiness audit ./my-app --format json --output readiness.json
production-ai-readiness audit ./my-app --baseline readiness.json --diff-output changes.json --fail-below 60 --fail-on-high
```

The second command exits 1 if either condition fails. The numeric threshold alone allows HIGH findings. Reports also support `terminal`, `markdown` and `sarif`. Missing controls are repository-wide findings without invented line numbers.

## Replay three failures in your browser

After installation run `production-ai-readiness replay`, then open `reliability.html`. Use **Next event** to step through a trace or **Replay** to watch the sequence. Choose a fresh path with `--output` to keep earlier reports.

![Offline comparison of payment retries, provider failure and token limits](docs/assets/failures.gif)

| Scenario | Without a safeguard | With a safeguard |
| --- | --- | --- |
| Lost payment acknowledgement | Two $100 charges | One $100 charge |
| Two primary timeouts | Request fails | Fallback returns a response |
| Six repeated 500-token calls | 3,000 tokens | Third call blocked before exceeding 1,200 |

The dashboard replays Python-generated traces offline. The provider example assumes an available fallback. The token example reserves the full call allowance before each step. Neither verifies a live deployment.

For your own synchronous tests, import `run_request` or `TokenBudget` from `production_ai_readiness.scenarios`. Set timeouts inside your provider callbacks. Only connection errors and timeouts trigger another attempt. Use a budget per sequential run and reserve a conservative input plus output limit. The helper does not enforce provider output lengths, count actual tokens or synchronize concurrent workers.

## Reproduce a duplicate payment locally

After installation, run `production-ai-readiness simulate-payment`. An in-memory provider records a $100 payment, then loses the acknowledgement. Retrying with a new key records $200 in total. Reusing the original key returns the first receipt and keeps the total at $100. No network, API key or money is involved.

The comparison exits 0 when both expected outcomes occur. Use `--mode unsafe` to see a failing exit code, or `--mode safe --format json` to inspect the passing trace.

To exercise your own synchronous retry code in a test, pass a handler that uses **only** the injected charge function. The handler receives the function, order ID and amount in cents, and returns the provider receipt.

```python
from production_ai_readiness.retry import check_retry, stable_key

result = check_retry(stable_key)  # Replace stable_key with your test adapter.
assert result.passed, result.events
```

The check expects two attempts, a single $100 charge and confirmation of the first receipt. The fake provider assumes atomic idempotency and simulates one lost response. It does not model concurrency, key expiration or real provider behavior. The static audit score stays separate.

## What counts

The [detectors](src/production_ai_readiness/signals.py) recognize selected Python calls, decorators, model declarations and evaluation assertions. A positive top-level JSON number named `token_budget`, `cost_limit`, `rate_limit` or `quota` also counts as a configuration signal. Documentation and filenames alone earn no credit.

Review every match. A call may be unreachable or a stub, and a configured limit may never be enforced. Aliases, custom implementations, unparseable files and other languages can be missed. Nested `examples`, `samples`, `docs`, `tutorials` and `.github` directories are skipped. Scan a demo directory directly to include it.

## Scoring

Every check is deterministic and explainable. A failed check means **repository evidence was not detected**; it does not claim the runtime system is unsafe.

- **HIGH STATIC COVERAGE** — score >= 85 and no HIGH findings
- **NEEDS WORK** — other scores >= 60
- **NOT READY** — score < 60

## From findings to a release decision

An audit score is only the beginning of a review. Use the findings to decide which evidence is missing, not to infer that the application is safe.

| Finding | Evidence to request before release |
| --- | --- |
| No evaluation signal | A representative labelled dataset, baseline results, regression criteria and named owners |
| No human oversight | A list of actions requiring approval, escalation paths and tests that bypass attempts are rejected |
| No reliability evidence | Timeout and retry limits, fallback behavior, failure-injection results and rollback instructions |
| No cost controls | Per-request and aggregate budgets, usage telemetry and behavior when limits are reached |

For the wider decision process, see the [AI prototype production-readiness guide](https://uzairkhatri.com/library/evaluating-ai-prototype-production-readiness/) and [AI agent guardrails guide](https://uzairkhatri.com/insights/ai-agent-guardrails/). These complement the static checks; they are not additional tool features or guarantees.

## Design principles

1. Evidence over guesses.
2. Deterministic by default — no LLM call required.
3. No false certification.
4. Human-readable findings.
5. CI-friendly JSON output and exit thresholds.

## Limitations

Static repository evidence cannot prove runtime behavior, model quality, security posture, compliance, or operational readiness. Dynamic evaluation, red teaming, load testing, privacy review, infrastructure inspection and human architecture review remain necessary for high-risk systems.

## Author

Built by **[Uzair Khatri](https://uzairkhatri.com)** — Production AI Systems Architect.

[Website](https://uzairkhatri.com) · [AI Architecture Audit](https://uzairkhatri.com/services/ai-audit/) · [Free Readiness Diagnostic](https://uzairkhatri.com/audit/) · [Production AI Playbook](https://uzairkhatri.com/ai-playbook/) · [LinkedIn](https://www.linkedin.com/in/uzair-khatri/)

## License

MIT
