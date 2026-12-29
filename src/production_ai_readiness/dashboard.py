import json
from pathlib import Path

from .scenarios import scenarios


def render():
    template = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    return template.replace("__SCENARIOS__", json.dumps(list(scenarios())).replace("<", r"\u003c"))
