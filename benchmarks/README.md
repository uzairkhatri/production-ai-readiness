# Ten Python AI project snapshots

I inspected the first match per check on ten tagged releases. These are purposively selected frameworks, SDKs and applications with different responsibilities. The scores measure detector coverage under equal weights. They say little about which controls a particular project needs. The sample is too small and the review too narrow to estimate overall precision or recall.

| Source | Release | Python files inventoried | Before | After |
| --- | --- | ---: | ---: | ---: |
| [openai/openai-agents-python](https://github.com/openai/openai-agents-python/tree/8fdbe093875ef8ee7a52a170281a9fecae48d14c) | v0.2.0 | 264 | 25 | 25 |
| [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai/tree/11d1cde257b95377438f99bfd5da0d30a34bf9cb) | v0.4.0 | 249 | 44 | 44 |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph/tree/746142fb0752f21440ce0e3b072e46fd8e591a39) | 0.4.8 | 249 | 25 | 31 |
| [deepset-ai/haystack](https://github.com/deepset-ai/haystack/tree/2ba6f8b9905598f6709781ca651459e33db22372) | v2.14.0 | 444 | 50 | 44 |
| [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI/tree/99133104dd1a3f77a8558aa882243d702893a1ca) | 0.130.0 | 323 | 38 | 38 |
| [microsoft/autogen](https://github.com/microsoft/autogen/tree/348bcb17a83d024724bf48ccef53acd8bca9297e) | python-v0.6.1 | 501 | 56 | 50 |
| [open-webui/open-webui](https://github.com/open-webui/open-webui/tree/b5f4c85bb196c16a775802907aedd87366f58b0f) | v0.6.15 | 173 | 38 | 38 |
| [langgenius/dify](https://github.com/langgenius/dify/tree/acb2488fc8f9ba66cea5a4d99571a9f2eeb862b1) | 1.4.2 | 1447 | 44 | 44 |
| [instructor-ai/instructor](https://github.com/instructor-ai/instructor/tree/69294787bef4f43f44a9309580371d7d0783cabf) | 1.7.9 | 291 | 44 | 31 |
| [stanfordnlp/dspy](https://github.com/stanfordnlp/dspy/tree/34e839a8dd73df02ccdadd8cbd5533f48fef547f) | 2.6.27 | 235 | 25 | 25 |

## Where the scanner went wrong

Four of seven original retrieval matches were unrelated lookups. The files and line numbers are recorded in [before.jsonl](before.jsonl) and [after.jsonl](after.jsonl).

- CrewAI looked up a translated role, AutoGen fetched an assistant and DSPy fetched a fine-tuning job. All three now point to vector queries. The score alone hides this change.
- Instructor fetched a message batch. No replacement retrieval candidate was detected.
- LangGraph's memory store called `embed_documents`. The new detector recognizes it. An embedding call alone does not prove a complete retrieval pipeline.
- Evaluation code that only checks a response type or list length no longer earns separate quality metric credit. A metric name is still a heuristic.
- Documentation scripts and examples previously supplied evidence for LangGraph and the OpenAI Agents SDK. Benchmark and evaluation code can supply metric evidence but no longer supplies application controls. Other development tooling can still contribute matches.

The same issue affected this repository. Its configured root score drops from 69 to 7 when examples are excluded. The scanner is a CLI, and the included AI demo is a separate target. CI now explicitly checks that demo at the existing 50-point threshold. The root no longer gets credit for its examples.

## Repeat on Python 3.12

Use a clean checkout and working directory. The following downloads public source archives, verifies their commit identifiers and copies only regular Python and JSON files. It never installs the target projects. The benchmark calls the scanner directly with default weights and exclusions, ignoring project-specific configuration. The Python count includes nested demos before signal filtering.

```bash
work=$(mktemp -d)
python benchmarks/prepare.py "$work"
git worktree add --detach "$work/base" a5431a135c01154235f50d42f4b2b97922dcd9de
PYTHONPATH="$work/base/src" python benchmarks/scan.py "$work" > "$work/before.jsonl"
PYTHONPATH=src python benchmarks/scan.py "$work" > "$work/after.jsonl"
diff benchmarks/before.jsonl "$work/before.jsonl"
diff benchmarks/after.jsonl "$work/after.jsonl"
git worktree remove "$work/base"
```
