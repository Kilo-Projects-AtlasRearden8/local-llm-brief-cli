"""Offline tests for brief.py using a mock OpenAI-compatible endpoint."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

import brief


class MockHandler(BaseHTTPRequestHandler):
    """Handler that echoes back a fixed summary and records received requests."""

    responses: list[dict] = []
    requests: list[dict] = []

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        payload = json.loads(body)
        MockHandler.requests.append(payload)
        response = MockHandler.responses.pop(0) if MockHandler.responses else {
            "choices": [{"message": {"content": "mock summary"}}]
        }
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(response).encode("utf-8"))

    def log_message(self, format, *args):  # noqa: ARG002 - silence stdlib logging
        return None


@pytest.fixture(autouse=True)
def reset_mock():
    MockHandler.responses = []
    MockHandler.requests = []
    yield


def _start_server() -> HTTPServer:
    server = HTTPServer(("127.0.0.1", 0), MockHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def _endpoint(server: HTTPServer) -> str:
    return f"http://127.0.0.1:{server.server_address[1]}/v1"


def test_chunk_text_splits_long_document():
    text = "Sentence one. " * 300
    chunks = brief.chunk_text(text, size=500, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 500 + 50 + 2 for c in chunks)
    reassembled = " ".join(chunks)
    assert "Sentence one." in reassembled


def test_chunk_text_short_document_stays_one_chunk():
    text = "Just a short document."
    chunks = brief.chunk_text(text, size=500, overlap=50)
    assert chunks == [text]


def test_chunk_text_preserves_all_content():
    text = ("First paragraph about something important. " * 20) + "\n\n" + (
        "Second paragraph about something else important. " * 20
    )
    chunks = brief.chunk_text(text, size=300, overlap=50)
    assert len(chunks) > 1
    # Every sentence from the original appears in at least one chunk.
    for sentence in brief._sentences(text):
        assert any(sentence in c for c in chunks), f"lost sentence: {sentence!r}"


def test_chunk_text_rejects_bad_size():
    with pytest.raises(brief.BriefError):
        brief.chunk_text("x", size=0)
    with pytest.raises(brief.BriefError):
        brief.chunk_text("x", size=10, overlap=10)


def test_summarize_document_single_chunk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    server = _start_server()
    MockHandler.responses = [{"choices": [{"message": {"content": "summary of the doc"}}]}]
    monkeypatch.setattr(brief, "DEFAULT_ENDPOINT", _endpoint(server))

    text = "The quick brown fox jumps over the lazy dog. " * 10
    result = brief.summarize_document(text, endpoint=_endpoint(server), model="test-model")
    assert result == "summary of the doc"
    assert MockHandler.requests
    assert MockHandler.requests[0]["model"] == "test-model"
    assert MockHandler.requests[0]["stream"] is False
    server.shutdown()


def test_summarize_document_multiple_chunks_uses_final_pass():
    server = _start_server()
    # One response per chunk, then one for the combined synthesis.
    MockHandler.responses = [
        {"choices": [{"message": {"content": "part one summary"}}]},
        {"choices": [{"message": {"content": "part two summary"}}]},
        {"choices": [{"message": {"content": "final merged summary"}}]},
    ]
    # ~1000 chars in two paragraphs -> exactly two chunks with size=500.
    text = ("alpha. " * 70) + "\n\n" + ("beta. " * 70)
    result = brief.summarize_document(text, endpoint=_endpoint(server), chunk_size=500, overlap=50)
    assert result == "final merged summary"
    assert len(MockHandler.requests) == 3
    server.shutdown()


def test_summarize_document_empty_raises():
    with pytest.raises(brief.BriefError):
        brief.summarize_document("")


def test_summarize_text_unreachable_endpoint_raises():
    with pytest.raises(brief.BriefError, match="cannot reach endpoint"):
        brief.summarize_document("some text", endpoint="http://127.0.0.1:9/", model="x")


def test_summarize_text_bad_response_shape_raises():
    server = _start_server()
    MockHandler.responses = [{"not": "choices"}]
    with pytest.raises(brief.BriefError, match="unexpected endpoint response shape"):
        brief.summarize_document("some text", endpoint=_endpoint(server))
    server.shutdown()


def test_write_brief_creates_markdown_file(tmp_path: Path):
    server = _start_server()
    MockHandler.responses = [{"choices": [{"message": {"content": "the brief summary"}}]}]
    input_file = tmp_path / "doc.txt"
    input_file.write_text("Hello world. " * 5, encoding="utf-8")

    out = brief.write_brief(
        input_file,
        tmp_path / "out.md",
        endpoint=_endpoint(server),
        model="ollama-model",
        target_length="short",
    )
    server.shutdown()

    assert out.is_file()
    content = out.read_text(encoding="utf-8")
    assert content.startswith("# Brief: doc.txt")
    assert "Source:" in content
    assert "Generated:" in content
    assert "Endpoint:" in content
    assert "Model: ollama-model" in content
    assert "Length: short" in content
    assert "the brief summary" in content


def test_default_output_name(tmp_path: Path):
    server = _start_server()
    MockHandler.responses = [{"choices": [{"message": {"content": "s"}}]}]
    input_file = tmp_path / "notes.md"
    input_file.write_text("notes content", encoding="utf-8")
    out = brief.write_brief(input_file, None, endpoint=_endpoint(server))
    server.shutdown()
    assert out == tmp_path / "notes.md.brief.md"
    assert out.is_file()


def test_cli_main_writes_and_prints(tmp_path: Path, capsys):
    server = _start_server()
    MockHandler.responses = [{"choices": [{"message": {"content": "cli summary"}}]}]
    input_file = tmp_path / "doc.txt"
    input_file.write_text("x. " * 3, encoding="utf-8")

    code = brief.main([str(input_file), "--output", str(tmp_path / "o.md"), "--endpoint", _endpoint(server), "--length", "long"])
    server.shutdown()

    assert code == 0
    captured = capsys.readouterr()
    assert "wrote" in captured.out
    assert (tmp_path / "o.md").read_text(encoding="utf-8") == (
        f"# Brief: doc.txt\n\n"
        f"Source: `{input_file}`\n"
        f"Generated: {__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
        f"Endpoint: {_endpoint(server)}\n"
        f"Model: {brief.DEFAULT_MODEL}\n"
        f"Length: long\n\n"
        f"## Summary\n\n"
        f"cli summary\n"
    )


def test_cli_main_missing_input_returns_error_code(capsys):
    code = brief.main(["/nonexistent/file.txt"])
    assert code == 2
    captured = capsys.readouterr()
    assert "input file not found" in captured.err
