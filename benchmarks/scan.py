"""Scan prepared snapshots without importing or executing target code."""
import json
import sys
from pathlib import Path

from production_ai_readiness.rules import evaluate
from production_ai_readiness.scanner import Repository
from production_ai_readiness.scoring import build_result


def collect(root):
    for line in Path(__file__).with_name("sources.txt").read_text().splitlines():
        repo, tag, sha = line.split()
        path = root / repo.split("/")[1]
        source = Repository(path)
        result = build_result(repo, evaluate(source))
        print(json.dumps(dict(repo=repo, tag=tag, commit=sha, score=result.score,
                              python=sum(f.suffix == ".py" for f in source.files),
                              matches={f.message.removesuffix(" implementation candidate."): f.evidence
                                       for d in result.dimensions for f in d.findings
                                       if f.severity == "PASS"})), flush=True)


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
