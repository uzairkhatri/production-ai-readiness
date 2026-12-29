"""Run from the example directory with python -m evals.retrieval_eval."""
from app import answer, redact_pii, retrieve


def recall_at_k(cases, k):
    return sum(expected in retrieve(question)[:k] for question, expected in cases) / len(cases)


def test_retrieval_quality():
    cases = [("Can I make returns?", "returns"), ("How long is shipping?", "shipping")]
    assert recall_at_k(cases, 1) == 1
    assert answer("Returns?", lambda _: False)["status"] == "review"
    assert answer("Returns?", lambda _: True)["answer"] == "Returns are accepted for 30 days."
    assert answer("Shipping or returns?", lambda _: True)["status"] == "review"
    assert redact_pii("Email test@example.org") == "Email [email]"


if __name__ == "__main__":
    test_retrieval_quality()
    print("Retrieval, review and redaction checks passed.")
