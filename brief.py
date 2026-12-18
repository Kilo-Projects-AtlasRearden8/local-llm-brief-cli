"""brief: local-first document summarizer for OpenAI-compatible endpoints.

Reads a document, splits it into chunks, summarizes each chunk through a
configurable OpenAI-compatible endpoint (default Ollama), and writes a local
Markdown brief. No API keys required when using a local endpoint such as Ollama.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_ENDPOINT = "http://localhost:11434/v1"
DEFAULT_MODEL = "llama3"
DEFAULT_CHUNK_SIZE = 4000
DEFAULT_OVERLAP = 400
DEFAULT_TEMPERATURE = 0.3
REQUEST_TIMEOUT_SECONDS = 300

LENGTH_INSTRUCTIONS = {
    "short": "Write a concise summary of about 3-5 sentences.",
    "medium": "Write a summary of about 1-2 paragraphs, covering the main points.",
    "long": "Write a thorough summary of about 3-5 paragraphs with key details.",
}


class BriefError(Exception):
    """Raised when the brief cannot be produced."""


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunk_text(text: str, size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[str]:
    """Split text into chunks of roughly `size` characters, on sentence/paragraph edges."""
    if size <= 0:
        raise BriefError("chunk-size must be positive")
    if overlap < 0 or overlap >= size:
        raise BriefError("overlap must be non-negative and smaller than chunk-size")

    paragraphs = [p for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    def flush() -> None:
        nonlocal current, current_len
        if current:
            chunks.append("\n\n".join(current))
        current = []
        current_len = 0

    def add(piece: str) -> None:
        nonlocal current_len
        addon = len(piece) + (2 if current else 0)
        if current_len + addon > size and current:
            flush()
        current.append(piece)
        current_len += addon

    for para in paragraphs:
        para_len = len(para)
        if para_len > size:
            flush()
            for sentence in _sentences(para):
                if len(sentence) > size:
                    # Split oversized sentences by force.
                    for start in range(0, len(sentence), size - overlap):
                        add(sentence[start : start + size])
                else:
                    add(sentence)
        else:
            add(para)
    flush()

    # Add overlap by carrying the tail of each chunk into the next.
    if overlap > 0 and len(chunks) > 1:
        overlapped: list[str] = []
        for i, chunk in enumerate(chunks):
            if i == 0:
                overlapped.append(chunk)
                continue
            tail = chunks[i - 1][-overlap:]
            overlapped.append(tail + "\n\n" + chunk)
        chunks = overlapped
    return chunks


def _post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
            body = resp.read()
    except URLError as exc:
        raise BriefError(f"cannot reach endpoint {url}: {exc}") from exc
    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        raise BriefError(f"endpoint returned invalid JSON: {exc}") from exc


def summarize_text(
    text: str,
    *,
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
    target_length: str = "medium",
    temperature: float = DEFAULT_TEMPERATURE,
) -> str:
    """Summarize `text` (already a single chunk) via the endpoint."""
    instruction = LENGTH_INSTRUCTIONS.get(target_length, LENGTH_INSTRUCTIONS["medium"])
    payload = {
        "model": model,
        "temperature": temperature,
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": "You are a careful editor. Summarize the text faithfully without adding outside facts.",
            },
            {
                "role": "user",
                "content": f"{instruction}\n\n---\n{text}\n---",
            },
        ],
    }
    url = endpoint.rstrip("/") + "/chat/completions"
    try:
        data = _post_json(url, payload)
    except BriefError:
        raise
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise BriefError(f"unexpected endpoint response shape: {data}") from exc


def summarize_document(
    text: str,
    *,
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
    target_length: str = "medium",
    temperature: float = DEFAULT_TEMPERATURE,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> str:
    """Summarize a whole document, chunking when necessary."""
    chunks = chunk_text(text, size=chunk_size, overlap=overlap)
    if not chunks:
        raise BriefError("input document is empty")

    summaries = [summarize_text(c, endpoint=endpoint, model=model, target_length=target_length, temperature=temperature) for c in chunks]

    if len(summaries) == 1:
        return summaries[0]

    combined = "\n\n".join(f"Part {i + 1}: {s}" for i, s in enumerate(summaries))
    return summarize_text(
        combined,
        endpoint=endpoint,
        model=model,
        target_length=target_length,
        temperature=temperature,
    )


def render_markdown(
    source: Path,
    summary: str,
    *,
    endpoint: str,
    model: str,
    target_length: str,
) -> str:
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Brief: {source.name}",
        "",
        f"Source: `{source}`",
        f"Generated: {generated}",
        f"Endpoint: {endpoint}",
        f"Model: {model}",
        f"Length: {target_length}",
        "",
        "## Summary",
        "",
        summary,
        "",
    ]
    return "\n".join(lines)


def write_brief(
    input_path: Path,
    output_path: Path | None,
    *,
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
    target_length: str = "medium",
    temperature: float = DEFAULT_TEMPERATURE,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> Path:
    text = input_path.read_text(encoding="utf-8")
    summary = summarize_document(
        text,
        endpoint=endpoint,
        model=model,
        target_length=target_length,
        temperature=temperature,
        chunk_size=chunk_size,
        overlap=overlap,
    )
    out = output_path or input_path.with_suffix(input_path.suffix + ".brief.md")
    out.write_text(
        render_markdown(input_path, summary, endpoint=endpoint, model=model, target_length=target_length),
        encoding="utf-8",
    )
    return out


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brief",
        description="Summarize long documents locally using an OpenAI-compatible endpoint (default Ollama).",
    )
    parser.add_argument("input", type=Path, help="document to summarize (Markdown or plain text)")
    parser.add_argument("-o", "--output", type=Path, default=None, help="output Markdown file (default: <input>.brief.md)")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help=f"endpoint URL (default: {DEFAULT_ENDPOINT})")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"model name (default: {DEFAULT_MODEL})")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE, help=f"chunk size in characters (default: {DEFAULT_CHUNK_SIZE})")
    parser.add_argument("--overlap", type=int, default=DEFAULT_OVERLAP, help=f"overlap between chunks (default: {DEFAULT_OVERLAP})")
    parser.add_argument("--length", choices=list(LENGTH_INSTRUCTIONS), default="medium", help="summary length (default: medium)")
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE, help=f"sampling temperature (default: {DEFAULT_TEMPERATURE})")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 2

    try:
        out = write_brief(
            args.input,
            args.output,
            endpoint=args.endpoint,
            model=args.model,
            target_length=args.length,
            temperature=args.temperature,
            chunk_size=args.chunk_size,
            overlap=args.overlap,
        )
    except BriefError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
