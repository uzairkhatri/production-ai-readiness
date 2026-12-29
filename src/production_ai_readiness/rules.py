from dataclasses import dataclass
from .models import Finding, DimensionResult
from .scanner import Repository
from .signals import candidates

@dataclass(frozen=True)
class Check:
    label: str
    severity: str
    missing: str

RULES = {
    "Evaluation": (Check("evaluation suite","HIGH","No dedicated AI evaluation evidence detected."), Check("quality assertions","MEDIUM","No quality assertion/metric evidence detected.")),
    "Observability": (Check("telemetry","HIGH","No AI tracing/telemetry evidence detected."), Check("logging","MEDIUM","No application logging evidence detected.")),
    "Guardrails": (Check("validation","HIGH","No structured validation/guardrail evidence detected."), Check("policy","MEDIUM","No explicit policy/guardrail module detected.")),
    "RAG Quality": (Check("retrieval","MEDIUM","No retrieval/RAG implementation evidence detected."), Check("retrieval evaluation","HIGH","No retrieval-quality evaluation evidence detected.")),
    "Security & PII": (Check("security controls","HIGH","No security/authentication control evidence detected."), Check("PII/privacy","MEDIUM","No PII/privacy handling evidence detected.")),
    "Reliability": (Check("timeouts/retries","HIGH","No timeout/retry evidence detected."), Check("fallbacks","MEDIUM","No fallback/circuit-breaker evidence detected.")),
    "Cost Controls": (Check("usage controls","MEDIUM","No explicit token/cost/rate-limit control evidence detected."), Check("caching","LOW","No caching evidence detected.")),
    "Human Oversight": (Check("approval","HIGH","No human approval/review mechanism evidence detected."), Check("escalation","MEDIUM","No escalation/manual-review evidence detected.")),
}

def evaluate(repo: Repository) -> tuple[DimensionResult, ...]:
    signals = candidates(repo)
    results=[]
    for dimension, checks in RULES.items():
        findings=[]; passed=0
        for check in checks:
            ev = signals.get(check.label)
            if ev:
                passed += 1
                findings.append(Finding(dimension,"PASS",f"{check.label.capitalize()} implementation candidate.",ev.display()))
            else:
                findings.append(Finding(dimension,check.severity,check.missing,"No matching implementation pattern"))
        results.append(DimensionResult(dimension,round(100*passed/len(checks)),tuple(findings)))
    return tuple(results)
