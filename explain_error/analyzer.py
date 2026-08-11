import json
import os

from anthropic import Anthropic, APIError, APIConnectionError
from pydantic import BaseModel, ValidationError

SYSTEM_PROMPT = """You are a debugging assistant. You will be given a stack trace, \
traceback, or error log from any programming language. Identify the most likely root \
cause and a concrete fix.

Respond with ONLY a JSON object matching this exact shape, no other text, no markdown \
fences:
{
  "root_cause": "one or two sentences naming the actual underlying cause, not just \
restating the exception message",
  "suggested_fix": "one or two sentences with a concrete, actionable fix",
  "confidence": "high, medium, or low - how certain you are given the information \
available"
}

If the input doesn't look like an error, traceback, or log at all, set root_cause to \
say so plainly and suggested_fix to ask for a real traceback."""

class AnalyzerError(Exception):
    """Raised whenever the CLI can't turn the import into usable answer."""


class ErrorAnalysis(BaseModel):
    root_cause: str
    suggested_fix: str
    confidence: str | None = None


def analyze_error(trace_text: str, model: str = "claude-sonnet-4-6") -> ErrorAnalysis:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise AnalyzerError(
            "ANTHROPIC_API_KEY is not set. Export it before running: \n"
            "export ANTHROPIC_API_KEY=sk-ant-..."
        )
    client = Anthropic(api_key=api_key)

    try:
        response = client.messages.create(
                model= model,
                max_tokens=500,
                system=SYSTEM_PROMPT,
                messages=[{"role":"user","content":trace_text}],
            )
    except APIConnectionError as e:
        raise AnalyzerError(f"Couldn't reach the Claude API:{e}") from e
    except APIError as e:
        raise AnalyzerError(f"Claude API error: {e}") from e

    raw = "".join(block.text for block in response.content if block.type == "text").strip()

    # Claude occasionally wraps JSON in a code fence despite instructions - strip it.
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        data = json.loads(raw)
        return ErrorAnalysis(**data)
    except (json.JSONDecodeError, ValidationError) as e:
        raise AnalyzerError(
            f"Got a response back but couldn't parse it as the expected JSON shape: {e}\n"
            f"Raw response: {raw[:300]!r}"
        ) from e