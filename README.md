# local-llm-brief

A small, local-first Python CLI that summarizes long documents using an
OpenAI-compatible endpoint (Ollama by default) and writes a local Markdown
brief. No API keys are needed when you run a model on your own machine.

Built and credited to **Asdale Dynamics, LLC** — beginner-friendly AI
education, books, and practical local-first tools.

## Who this is for

You paste long documents into public chatbots today — a manuscript, a stack
of paperwork, research notes — and copy the answer back by hand. That works,
but it sends your text to someone else's cloud, costs money, needs internet,
and leaves you with nothing you control on your own computer.

This tool is for beginner AI readers, self-published authors, healthcare
workers, and small-business owners who want a private, local, step-by-step
way to turn long documents into short Markdown briefs they can keep, edit,
and publish.

## Features

- **Chunking:** long documents are split into pieces that fit within your
  model's context limit, with overlap so nothing important falls between the
  cracks.
- **Configurable endpoint:** any OpenAI-compatible API works; Ollama is the
  default so everything stays local.
- **Length control:** choose `short`, `medium`, or `long` summaries.
- **Local Markdown output:** a `.md` file with the source, date, endpoint,
  model, and summary — yours to keep.
- **Tested offline:** tests run against a mock endpoint with no API keys and
  no network.
- **MIT licensed.**

## Usage

Install from this folder:

```bash
pip install -e .
```

Start Ollama and pull a model (the default is `llama3`):

```bash
ollama serve        # in one terminal, if not already running
ollama pull llama3
```

Summarize a document:

```bash
brief document.txt --output brief.md
```

That reads `document.txt`, summarizes it through your local Ollama endpoint,
and writes `brief.md`.

### Custom options

Use a different model, length, or chunk size:

```bash
brief document.txt \
  --endpoint http://localhost:11434/v1 \
  --model llama3 \
  --length medium \
  --chunk-size 4000 \
  --overlap 400 \
  --output brief.md
```

Options:

| Option | What it does | Default |
|--------|--------------|---------|
| `input` | Document to summarize (Markdown or plain text) | (required) |
| `-o, --output` | Output Markdown file | `<input>.brief.md` |
| `--endpoint` | OpenAI-compatible endpoint URL | `http://localhost:11434/v1` |
| `--model` | Model name | `llama3` |
| `--chunk-size` | Characters per chunk | `4000` |
| `--overlap` | Characters carried between chunks | `400` |
| `--length` | `short`, `medium`, or `long` | `medium` |
| `--temperature` | Sampling temperature | `0.3` |

### Run without installing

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

Tests run fully offline against a mock endpoint — no API keys, no network:

```bash
python -m pytest
```

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC. See [LICENSE](LICENSE).

## About

Built by Asdale Dynamics, LLC — beginner-friendly AI education, books, and
practical local-first tools. More at dylanasdale.github.io.
