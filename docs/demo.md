# Compare the examples

Install with `python -m pip install -e .` from the repository root.

1. Run `production-ai-readiness audit examples/sample-ai-app` for the minimal application.
2. Run `production-ai-readiness audit examples/production-ready`. Inspect the paths behind the findings. The directory name is historical. This exercise still has gaps.
3. Run `python examples/production-ready/app.py` twice. Enter `no` and then `yes`. Only an explicit yes releases the returns answer.
4. Run `python -m pip install -e ".[dev]"` and `python -m pytest tests/test_examples.py` to check the executable behavior.

The prompt runs in a local terminal. It does not authenticate reviewers. The email pattern covers a narrow subset of sensitive data. The cache is process-local.
