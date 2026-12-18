# local-llm-brief

A small, local-first Python CLI that summarizes long documents using a
configurable OpenAI-compatible endpoint (default Ollama) and writes a local
Markdown brief. No API keys are needed when you run a local model. Built and
credited to **Asdale Dynamics, LLC**.

## Who this is for

Beginner AI readers, self-published authors, healthcare workers, and
small-business owners who want to summarize long documents (manuscripts,
paperwork, research notes) without pasting them into a public chatbot.

## Features

- Chunks long documents automatically so they fit within context limits.
- Summarizes each chunk through an OpenAI-compatible endpoint (Ollama by default).
- Merges multi-chunk summaries into one final brief.
- Controls summary length: short, medium, or long.
- Writes a local Markdown file with source, date, endpoint, and model metadata.
- Tested offline with a mock endpoint — no keys, no network required for tests.
- MIT licensed.

## Usage

Install from this folder:

```bash
pip install -e .
```

Run Ollama locally (default endpoint `http://localhost:11434/v1`) and pull a model:

```bash
ollama pull llama3
```

Summarize a document:

```bash
brief document.txt --output brief.md
```

Custom endpoint, model, and length:

```bash
brief document.txt \
  --endpoint http://localhost:11434/v1 \
  --model llama3 \
  --length medium \
  --chunk-size 4000 \
  --overlap 400 \
  --output brief.md
```

Run as a module without installing:

```bash
python -m brief document.txt --output brief.md
```

### Example output (`brief.md`)

```markdown
# Brief: document.txt

Source: `document.txt`
Generated: 2026-12-18 11:30 UTC
Endpoint: http://localhost:11434/v1
Model: llama3
Length: medium

## Summary

The document covers ...
```

## Tests

Tests run fully offline against a mock endpoint and require no API keys:

```bash
python -m pytest
```

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC. See [LICENSE](LICENSE).

## About

Built by Asdale Dynamics, LLC — beginner-friendly AI education, books, and
practical local-first tools. More at dylanasdale.github.io.
