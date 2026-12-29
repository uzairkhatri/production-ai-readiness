# Production AI Readiness

> **Audit an AI/LLM application before it reaches production.**

Production AI Readiness is an open-source Python CLI that performs a deterministic, evidence-based audit of an AI application's repository across **evaluation, observability, guardrails, RAG quality, security & PII, reliability, cost controls, and human oversight**.

It is a **readiness signal, not a certification**: the tool reports what it can prove from repository evidence and labels what still requires human verification.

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

## Quick start

```bash
python -m pip install -e .
production-ai-readiness audit .
```

Reports:

```bash
production-ai-readiness audit . --format json --output readiness.json
production-ai-readiness audit . --format markdown --output readiness.md
production-ai-readiness audit . --format sarif --output readiness.sarif
production-ai-readiness audit . --fail-below 60
```

## See the signal change

The repository ships two small examples so you can see the audit behavior instead of taking the README's word for it.

```bash
# deliberately incomplete AI app
production-ai-readiness audit examples/sample-ai-app

# example with explicit production-readiness evidence
production-ai-readiness audit examples/production-ready
```

The second example includes evaluation, guardrails, retrieval, logging, PII handling, reliability controls, budgets/rate limits and human review. These are **static evidence demonstrations, not a production-safety certification**.

[Read the demo walkthrough →](docs/demo.md)

## What it checks

| Dimension | Repository evidence |
|---|---|
| **Evaluation** | eval/test directories, evaluation configuration, quality assertions |
| **Observability** | tracing, metrics, logging configuration and instrumentation |
| **Guardrails** | validation, policy/guardrail modules, structured input/output controls |
| **RAG Quality** | retrieval/reranking code plus retrieval evaluation evidence |
| **Security & PII** | secret hygiene, security/auth modules, PII/privacy handling |
| **Reliability** | retry, timeout, fallback and circuit-breaker evidence |
| **Cost Controls** | token/budget/rate-limit/caching controls |
| **Human Oversight** | approval, escalation and human-in-the-loop mechanisms |

## Scoring

Every check is deterministic and explainable. A failed check means **repository evidence was not detected**; it does not claim the runtime system is unsafe.

- **READY** — score >= 85 and no HIGH findings
- **NEEDS WORK** — score >= 60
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

## Roadmap

- richer framework-specific detectors
- packaged demo / release artifacts
- configurable rule weights
- SARIF output
- baseline/diff mode for pull requests
- optional runtime evidence adapters
- plugin API for organization-specific rules

## Author

Built by **[Uzair Khatri](https://uzairkhatri.com)** — Production AI Systems Architect.

[Website](https://uzairkhatri.com) · [AI Architecture Audit](https://uzairkhatri.com/services/ai-audit/) · [Free Readiness Diagnostic](https://uzairkhatri.com/audit/) · [Production AI Playbook](https://uzairkhatri.com/ai-playbook/) · [LinkedIn](https://www.linkedin.com/in/uzair-khatri/)

## License

MIT
