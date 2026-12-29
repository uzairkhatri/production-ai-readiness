import json
import sys
import pytest
from production_ai_readiness.cli import main
from production_ai_readiness.rules import evaluate
from production_ai_readiness.scanner import Repository
from production_ai_readiness.reporters import sarif
from production_ai_readiness.scoring import build_result


def audit(monkeypatch, root, *args):
    monkeypatch.setattr(sys, "argv", ["cli", "audit", str(root), *map(str, args)])
    return main()


@pytest.mark.parametrize("fmt,ext", [("json", "json"), ("markdown", "md"), ("sarif", "sarif")])
def test_repeated_scan_stays_empty(tmp_path, monkeypatch, fmt, ext):
    out = tmp_path / ("evaluation-policy." + ext)
    assert audit(monkeypatch, tmp_path, "--format", fmt, "--output", out) == 0
    out.rename(tmp_path / ("renamed-policy." + ext))
    assert audit(monkeypatch, tmp_path, "--fail-below", "60") == 1
    assert build_result(".", evaluate(Repository(tmp_path))).score == 0


def test_mentions_and_report_artifacts_never_pass(tmp_path):
    for path, content in {
        "Dockerfile": "RUN pip install --no-cache-dir .",
        "test_hybrid.py": "def test_no_fallback():\n    fallback()",
        "guide.md": "logging retry fallback approval privacy schema cache score trace_id",
        "app.py": 'verbs = "redact"\n# logger.info()\nhelp_text = "human review"',
        "evaluation-policy.json": '{"message":"secret, redact, approve, expected, cache"}',
    }.items():
        (tmp_path / path).write_text(content)
    result = build_result(".", evaluate(Repository(tmp_path)))
    assert result.score == 0
    for item in json.loads(sarif(result))["runs"][0]["results"]:
        assert item["locations"] == [{"physicalLocation": {"artifactLocation": {"uri": "./"}}}]


def test_positive_evidence_and_strict_exit(tmp_path, monkeypatch):
    (tmp_path / "app.py").write_text("logger.info('start')\nredact_pii(text)\nfallback()\n")
    (tmp_path / "settings.json").write_text('{"token_budget":1200}')
    result = build_result(".", evaluate(Repository(tmp_path)))
    assert sum(f.severity == "PASS" for d in result.dimensions for f in d.findings) == 4
    assert audit(monkeypatch, tmp_path, "--fail-below", "0", "--fail-on-high") == 1


@pytest.mark.parametrize("call", [
    "i18n.retrieve('manager', 'role')", "client.jobs.retrieve(job_id)",
    "client.assistants.retrieve(assistant_id=key)", "client.batches.retrieve(batch_id)",
    "database.query(user)", "re.search(pattern, text)",
])
def test_resource_lookup_is_not_rag(tmp_path, call):
    from production_ai_readiness.signals import candidates
    (tmp_path / "app.py").write_text(call)
    assert "retrieval" not in candidates(Repository(tmp_path))


@pytest.mark.parametrize("call", [
    "collection.query(query_texts=[q])", "model.embed_documents(texts)",
    "index.search(query_embeddings, 5)", "retriever.retrieve(q)", "store.retrieve(query=q)",
])
def test_vector_calls(tmp_path, call):
    from production_ai_readiness.signals import candidates
    (tmp_path / "app.py").write_text(call)
    assert "retrieval" in candidates(Repository(tmp_path))


def test_example_must_be_scanned_explicitly(tmp_path):
    from production_ai_readiness.signals import candidates
    for folder in ("examples", "docs", ".github", "samples", "tutorials"):
        path = tmp_path / folder
        path.mkdir()
        (path / "app.py").write_text("retrieve(q)")
        assert "retrieval" in candidates(Repository(path))
    assert not candidates(Repository(tmp_path))


def test_generic_benchmark_assertion_is_not_a_quality_metric(tmp_path):
    from production_ai_readiness.signals import candidates
    (tmp_path / "evals").mkdir()
    path = tmp_path / "evals" / "check.py"
    path.write_text("assert isinstance(response, User)")
    assert "quality assertions" not in candidates(Repository(tmp_path))
    path.write_text("assert result.accuracy > 0.8")
    assert "quality assertions" in candidates(Repository(tmp_path))


def test_benchmark_timeout_does_not_count_as_an_app_control(tmp_path):
    from production_ai_readiness.signals import candidates
    (tmp_path / "benchmarks").mkdir()
    (tmp_path / "benchmarks" / "prepare.py").write_text("fetch(url, timeout=30)")
    assert not candidates(Repository(tmp_path))
