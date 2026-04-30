"""Generate a structured bull/bear thesis from a transcript via Claude.

We use cloud Claude (not Qwen) because thesis quality matters and the
output is the product. Caching: the analyst-style system prompt is
ephemeral-cached.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

MODEL = "claude-sonnet-4-6"   # quality > cost on this one


@dataclass
class Thesis:
    ticker: str
    bull_points: list[str]
    bear_points: list[str]
    key_metrics: dict[str, str]
    one_line_take: str
    confidence: str          # "low" | "medium" | "high"


SYSTEM_PROMPT = """You are a buy-side equity analyst. You read earnings releases / transcripts and produce a structured thesis.

Output STRICT JSON:
{
  "bull_points": ["...", "..."],   // 3-5 items, each a single sentence
  "bear_points": ["...", "..."],   // 3-5 items, each a single sentence
  "key_metrics": {
    "revenue_yoy_pct": "...",
    "gross_margin": "...",
    "guidance_next_q": "...",
    ...
  },
  "one_line_take": "<= 25 words. Specific. Not promotional.",
  "confidence": "low|medium|high"
}

Rules:
- Lead with the SPECIFIC observation, not narrative.
- Bull/bear points must be tied to numbers or stated facts. NO speculation.
- key_metrics: include only what's actually disclosed. Skip if not in source.
- one_line_take is the headline of the newsletter blurb.
- "low" confidence if the source is press release only (no Q&A); "medium" if
  full transcript; "high" if transcript + visible follow-through in next quarter.
- NEVER recommend buy/sell. State the facts; reader decides.
"""


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def analyze(*, ticker: str, transcript_text: str, api_key: str | None = None) -> Thesis:
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    client = anthropic.Anthropic(api_key=api_key)

    resp = client.messages.create(
        model=MODEL, max_tokens=1500,
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": f"Ticker: {ticker}\n\nSource:\n{transcript_text[:30_000]}"}],
    )
    text = resp.content[0].text.strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()
    data = json.loads(text)
    return Thesis(
        ticker=ticker.upper(),
        bull_points=list(data.get("bull_points", []) or []),
        bear_points=list(data.get("bear_points", []) or []),
        key_metrics=dict(data.get("key_metrics", {}) or {}),
        one_line_take=str(data.get("one_line_take", ""))[:300],
        confidence=str(data.get("confidence", "low")),
    )
