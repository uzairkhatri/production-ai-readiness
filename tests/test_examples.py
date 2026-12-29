from pathlib import Path
import subprocess
import sys


def test_example_behavior():
    root = Path(__file__).resolve().parents[1] / "examples" / "production-ready"
    subprocess.run([sys.executable, "-m", "evals.retrieval_eval"], cwd=root, check=True)
    for choice, expected in [("no", "approval withheld"), ("yes", "30 days")]:
        response = subprocess.run([sys.executable, "app.py"], cwd=root, check=True,
                                  text=True, input=choice + "\n", capture_output=True)
        assert expected in response.stdout
