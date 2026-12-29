"""Run with python app.py. This local exercise sends nothing externally."""
from functools import lru_cache
import logging
import re

from guardrails.policy import validate_input

logger = logging.getLogger(__name__)
DOCUMENTS = {"returns": "Returns are accepted for 30 days.",
             "shipping": "Standard shipping takes three days."}


def redact_pii(text):
    return re.sub(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]+", "[email]", text)


@lru_cache(maxsize=32)
def retrieve(question):
    terms = set(re.findall(r"[a-z]+", question.lower()))
    return [key for key in DOCUMENTS if key in terms]


def manual_review(reason):
    logger.info("Review requested: %s", reason)
    return {"status": "review", "reason": reason}


def human_approval(text):
    return input(f"Release this draft? {text} [yes/no] ").strip().lower() == "yes"


def answer(question, reviewer=None):
    clean = redact_pii(validate_input(question))
    matches = retrieve(clean)
    if len(matches) != 1:
        return manual_review("unclear request")
    draft = DOCUMENTS[matches[0]]
    approved = human_approval(draft) if reviewer is None else reviewer(draft)
    if approved is not True:
        return manual_review("approval withheld")
    return {"status": "approved", "answer": draft}


if __name__ == "__main__":
    print(answer("What is the returns period?"))
