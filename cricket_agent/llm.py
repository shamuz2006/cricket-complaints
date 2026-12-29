"""LLM backends. Both take a system prompt, text and a pydantic model, and return that model."""
import json
import os
import subprocess
import tempfile

import requests
from pydantic import BaseModel


def ask[T: BaseModel](system: str, text: str, schema: type[T], strong: bool = False) -> T:
    """`strong` uses the better model, for the few calls that shape the whole result."""
    backend = os.getenv("LLM_BACKEND", "claude-cli")
    if backend == "claude-cli":
        return _claude_cli(system, text, schema, strong)
    if backend == "gemini":
        return _gemini(system, text, schema, strong)
    raise RuntimeError(f"Unknown LLM_BACKEND: {backend}")


def _claude_cli(system, text, schema, strong):
    model = os.getenv("CLAUDE_STRONG_MODEL", "claude-sonnet-5-6") if strong \
        else os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")
    # The text is untrusted, so the model gets no tools, no settings and an empty folder.
    with tempfile.TemporaryDirectory() as folder:
        p = subprocess.run(
            ["claude", "-p", "--model", model,
             "--tools", "", "--strict-mcp-config", "--setting-sources", "",
             "--no-session-persistence", "--output-format", "json",
             "--system-prompt", system, "--json-schema", json.dumps(schema.model_json_schema())],
            input=text, capture_output=True, text=True, timeout=600, cwd=folder)
    try:
        out = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude exited {p.returncode}: {(p.stderr or p.stdout)[:500]}") from None
    if out.get("is_error") or not out.get("structured_output"):
        raise RuntimeError(f"claude failed: {str(out.get('result'))[:500]}")
    return schema.model_validate(out["structured_output"])


def _gemini(system, text, schema, strong):
    model = os.getenv("GEMINI_STRONG_MODEL", "gemini-2.5-pro") if strong \
        else os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=300,
        json={"systemInstruction": {"parts": [{"text": system}]},
              "contents": [{"parts": [{"text": text}]}],
              "generationConfig": {"responseMimeType": "application/json",
                                   "responseJsonSchema": schema.model_json_schema()}})
    r.raise_for_status()
    return schema.model_validate_json(r.json()["candidates"][0]["content"]["parts"][0]["text"])
