"""Conservative implementation candidates. Never execute the scanned project."""
import ast
import json
import math
from .scanner import Evidence

CALLS = {
    "telemetry": {"start_as_current_span", "start_span", "get_tracer", "trace", "observe"},
    "logging": {"getLogger", "get_logger", "basicConfig"},
    "validation": {"validate", "validate_input", "model_validate", "field_validator", "parse_obj"},
    "policy": {"check_policy", "enforce_policy", "apply_guardrails", "check_guardrails"},
    "retrieval": {"retrieve", "rerank", "query_points", "similarity_search", "embed", "vector_search", "embed_documents", "embed_query", "aembed_documents", "aembed_query"},
    "security controls": {"authorize", "authenticate", "check_permission", "compare_digest"},
    "PII/privacy": {"redact", "redact_pii", "mask_pii", "anonymize"},
    "timeouts/retries": {"retry", "with_retries", "backoff", "wait_for", "timeout"},
    "fallbacks": {"fallback", "circuit_breaker", "use_fallback"},
    "usage controls": {"check_quota", "enforce_rate_limit", "reserve_tokens", "check_budget"},
    "caching": {"lru_cache", "cache", "cached", "Redis", "cache_get", "cache_set"},
    "approval": {"human_approval", "request_approval", "require_approval"},
    "escalation": {"escalate", "manual_review", "request_human_review"},
}
METRICS = {"recall_at_k", "precision_at_k", "mrr", "ndcg", "reciprocal_rank", "score_case"}


def name(node):
    return getattr(node, "id", getattr(node, "attr", ""))


def retrieval_call(node):
    """Distinguish document retrieval from resource lookups."""
    method = name(node.func)
    receiver = name(getattr(node.func, "value", None)).lower()
    keys = {arg.arg for arg in node.keywords}
    if method == "query":
        return bool(keys & {"query_embeddings", "query_texts"})
    if method == "search":
        return any(name(arg) in {"query_embeddings", "query_vectors"} for arg in node.args)
    if method == "retrieve" and isinstance(node.func, ast.Attribute):
        return ("retriev" in receiver or "vector" in receiver or
                bool(keys & {"query", "query_text", "query_embedding"}))
    return method in CALLS["retrieval"]


def python_signals(path, tree):
    is_test = ("tests" in path.parts or "test" in path.parts or path.name.startswith("test_")
               or path.name.endswith("_test.py"))
    is_eval = any(p in {"eval", "evals", "evaluation", "benchmark", "benchmarks"}
                  or p.endswith("_eval") or p.startswith("eval_") for p in path.with_suffix("").parts)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert) and is_eval and not isinstance(node.test, ast.Constant):
            yield "evaluation suite", node.lineno, "evaluation assertion"
            quality = METRICS | {"score", "accuracy", "precision", "recall", "f1", "pass_rate", "exact_match"}
            if any(name(expr) in quality for expr in ast.walk(node.test)):
                yield "quality assertions", node.lineno, "metric assertion"
            for expr in ast.walk(node.test):
                if name(expr) in METRICS:
                    yield "retrieval evaluation", node.lineno, name(expr)
        if isinstance(node, ast.Call) and is_eval and name(node.func) in METRICS:
            yield "retrieval evaluation", node.lineno, name(node.func)
        if is_test or is_eval or "bench" in path.parts[:-1]:
            continue
        if isinstance(node, ast.ClassDef) and any(name(b) == "BaseModel" for b in node.bases):
            yield "validation", node.lineno, "BaseModel"
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for decorator in node.decorator_list:
                if name(decorator) in {"cache", "lru_cache", "retry"}:
                    yield ("timeouts/retries" if name(decorator) == "retry" else "caching",
                           decorator.lineno, name(decorator))
        if not isinstance(node, ast.Call):
            continue
        called = name(node.func)
        if retrieval_call(node):
            yield "retrieval", node.lineno, called
        for label, functions in CALLS.items():
            if label == "retrieval":
                continue
            if called in functions:
                yield label, node.lineno, called
        if isinstance(node.func, ast.Attribute) and name(node.func.value) in {"logger", "logging", "log"}:
            if called in {"warning", "info", "debug", "error", "exception", "critical"}:
                yield "logging", node.lineno, called
        if any(k.arg == "timeout" and not (isinstance(k.value, ast.Constant) and k.value.value is None)
               for k in node.keywords):
            yield "timeouts/retries", node.lineno, "timeout argument"


def candidates(repo):
    found = {}
    for file in repo.files:
        path = file.relative_to(repo.root)
        if {".github", "docs", "examples", "samples", "tutorials"}.intersection(path.parts[:-1]):
            continue
        if file.suffix not in {".py", ".json"} or file.name == ".production-ai-readiness.json":
            continue
        try:
            body = file.read_text(encoding="utf-8")
            if file.suffix == ".py":
                for label, line, term in python_signals(path, ast.parse(body)):
                    found.setdefault(label, Evidence(str(path), line, term))
            elif not {"tests", "test"}.intersection(path.parts):
                data = json.loads(body)
                if not isinstance(data, dict) or "dimensions" in data or "runs" in data:
                    continue
                for key in ("token_budget", "rate_limit", "cost_limit", "quota"):
                    value = data.get(key)
                    if type(value) in (int, float) and math.isfinite(value) and value > 0:
                        line = body[:body.index('"' + key + '"')].count("\n") + 1
                        found.setdefault("usage controls", Evidence(str(path), line, key))
        except (OSError, ValueError, SyntaxError, RecursionError, OverflowError):
            continue
    return found
