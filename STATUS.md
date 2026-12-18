# STATUS

## What was built

`local-llm-brief` — a small, local-first Python CLI that summarizes long
documents using a configurable OpenAI-compatible endpoint (default Ollama,
`http://localhost:11434/v1`) and writes a local Markdown brief.

Files:
- `brief.py` — CLI and summarization logic (stdlib only): sentence/paragraph-aware
  chunking with overlap, per-chunk summarization, final synthesis pass for
  multi-chunk documents, short/medium/long length control, Markdown output with
  source/date/endpoint/model metadata, clear error messages for unreachable or
  malformed endpoints.
- `tests/test_brief.py` — 13 offline tests with a mock OpenAI-compatible HTTP
  endpoint covering chunking (including content preservation), single/multi-chunk
  summarization, error handling, CLI behavior, and Markdown output. No API keys,
  no network required.
- `pyproject.toml` — project metadata and `brief` console script entry point.
- `README.md` — beginner-friendly usage section with copy-paste commands, option
  reference, example output, credits Asdale Dynamics, LLC.
- `LICENSE` — MIT, copyright `Copyright (c) 2026 Asdale Dynamics, LLC`.
- `idea.md` — problem/who/today/alternatives/why-this-wins with `VERDICT: BUILD`.
- `STATUS.md` — this file.

## How to run

```bash
pip install -e .
ollama serve        # in one terminal, if not already running
ollama pull llama3
brief document.txt --output brief.md
```

Custom options:

```bash
brief document.txt --endpoint http://localhost:11434/v1 --model llama3 \
  --length medium --chunk-size 4000 --overlap 400 --output brief.md
```

Or without installing: `python -m brief document.txt --output brief.md`.

## Verification results

- `python3 -m pytest` — 13 passed, fully offline against a mock endpoint.
- CLI `--help` prints usage; `python -m brief` runs without installing.
- Missing input file → exit code 2 with a clear message.
- Unreachable/malformed endpoint → exit code 1 with a clear message.
- `LICENSE` copyright line is exactly `Copyright (c) 2026 Asdale Dynamics, LLC`.
- README credits Asdale Dynamics, LLC and has a Usage section with copy-paste
  commands.
- No TODOs, stubs, placeholder content, secrets, API keys, or personal data.
- No `.github/workflows` files.

## Known gaps

- Requires a running OpenAI-compatible endpoint (Ollama default); no bundled
  model and no remote API key support by design (local-first).
- Summarization quality depends on the local model; chunk boundaries may cut
  mid-topic.
- Output is a single merged Markdown brief; no per-chunk files or citation
  export.
- Tested with Python 3.13 and pytest 9.1.1 only.
