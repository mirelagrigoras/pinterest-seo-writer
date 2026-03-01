from __future__ import annotations

import argparse
import json
import logging
import os
import random
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Literal

import pandas as pd
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError
from tqdm import tqdm


logger = logging.getLogger("pinterest_seo_writer")
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


@dataclass(frozen=True)
class RunConfig:
    model: str = DEFAULT_MODEL
    retries: int = 3
    temperature: float = 0.7


class PinterestSEO(BaseModel):
    pin_title: str = Field(min_length=5, max_length=100)
    pin_description: str = Field(min_length=20, max_length=500)
    keywords: List[str] = Field(min_length=3, max_length=15)
    hashtags: List[str] = Field(min_length=3, max_length=10)
    board_name: Optional[str] = Field(default=None, max_length=60)
    board_description: Optional[str] = Field(default=None, max_length=500)
    needs_review: bool = False
    error_reason: Optional[str] = None


Mode = Literal["pin", "board"]


def build_system_prompt(mode: Mode, brand_voice: str = "") -> str:
    voice = f"- Brand voice: {brand_voice}\n" if brand_voice.strip() else ""

    if mode == "board":
        task = "Generate a Pinterest board name + board description optimized for search."
    else:
        task = "Generate a Pinterest pin title + pin description optimized for search."

    return f"""You are a Pinterest SEO specialist.

Task:
{task}

Hard rules:
- Avoid keyword stuffing, spam, and clickbait.
- Do not invent product claims (medical, certifications, guarantees).
- Use natural language with long-tail keywords.
- Hashtags must be relevant; max 10; no duplicates.
- Keywords must be relevant; 3–15 items.
- Pin title must be <= 100 chars.
- Pin description must be <= 500 chars.
{voice}

Return ONLY valid JSON matching this schema exactly:
{{
  "pin_title": "string",
  "pin_description": "string",
  "keywords": ["string", "..."],
  "hashtags": ["#tag", "..."],
  "board_name": "string or null",
  "board_description": "string or null",
  "needs_review": false,
  "error_reason": null
}}
"""


def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")


def parse_json_strict(content: str) -> Dict[str, Any]:
    s = content.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[-1]
        if s.endswith("```"):
            s = s.rsplit("```", 1)[0]
        s = s.strip()
    return json.loads(s)


def _is_transient_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(x in msg for x in ["timeout", "rate limit", "429", "503", "overloaded", "connection"])


def _sleep_backoff(attempt: int) -> None:
    base = min(6.0, 0.4 * (2**attempt))
    jitter = random.uniform(0, 0.25)
    time.sleep(base + jitter)


def _fallback(topic: str, reason: str) -> PinterestSEO:
    title = topic.strip()[:90] or "Pinterest idea"
    return PinterestSEO(
        pin_title=f"(Needs review) {title}",
        pin_description="Needs review: generation failed or returned invalid output. Please refine input topic or try again.",
        keywords=[topic.strip()[:40] or "idea", "pinterest", "inspiration"],
        hashtags=["#pinterest", "#inspiration", "#ideas"],
        board_name=None,
        board_description=None,
        needs_review=True,
        error_reason=reason,
    )


def generate_seo(topic: str, mode: Mode, cfg: RunConfig, brand_voice: str = "") -> PinterestSEO:
    client = OpenAI()
    system = build_system_prompt(mode=mode, brand_voice=brand_voice)

    last_exc: Optional[Exception] = None
    for attempt in range(cfg.retries + 1):
        try:
            resp = client.chat.completions.create(
                model=cfg.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": f"Topic: {topic}"},
                ],
                temperature=cfg.temperature,
            )
            content = resp.choices[0].message.content or ""
            data = parse_json_strict(content)
            out = PinterestSEO.model_validate(data)

            if mode == "board":
                if not out.board_name or not out.board_description:
                    return _fallback(topic, "missing_board_fields")

            return out

        except (json.JSONDecodeError, ValidationError):
            return _fallback(topic, "invalid_model_output")
        except Exception as exc:
            last_exc = exc
            if _is_transient_error(exc) and attempt < cfg.retries:
                logger.debug("Transient error, retrying (%s/%s): %s", attempt + 1, cfg.retries, exc)
                _sleep_backoff(attempt)
                continue
            break

    return _fallback(topic, f"request_error: {type(last_exc).__name__}" if last_exc else "request_error")


def run_bulk_csv(infile: str, outfile: str, mode: Mode, cfg: RunConfig, brand_voice: str = "") -> None:
    df = pd.read_csv(infile)
    df.columns = [c.strip().lower() for c in df.columns]

    if "topic" not in df.columns:
        raise ValueError("Input CSV must contain a 'topic' column.")

    results: List[PinterestSEO] = []
    for t in tqdm(df["topic"].astype(str).tolist(), desc="Generating", unit="row"):
        results.append(generate_seo(t, mode=mode, cfg=cfg, brand_voice=brand_voice))

    df["pin_title"] = [r.pin_title for r in results]
    df["pin_description"] = [r.pin_description for r in results]
    df["keywords_json"] = [json.dumps(r.keywords, ensure_ascii=False) for r in results]
    df["hashtags_json"] = [json.dumps(r.hashtags, ensure_ascii=False) for r in results]
    df["board_name"] = [r.board_name for r in results]
    df["board_description"] = [r.board_description for r in results]
    df["needs_review"] = [r.needs_review for r in results]
    df["error_reason"] = [r.error_reason for r in results]

    df.to_csv(outfile, index=False)


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Pinterest SEO Description Writer")
    p.add_argument("--topic", help="Single topic to generate copy for")
    p.add_argument("--mode", choices=["pin", "board"], default="pin")
    p.add_argument("--brand-voice", default="", help='e.g. "minimal, warm, modern"')
    p.add_argument("--in", dest="infile", help="Input CSV (must include 'topic' column)")
    p.add_argument("--out", dest="outfile", help="Output CSV")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--verbose", action="store_true")
    return p


def run_cli(argv: Optional[List[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    setup_logging(args.verbose)

    if not os.getenv("OPENAI_API_KEY"):
        logger.error("OPENAI_API_KEY is not set.")
        return 2

    cfg = RunConfig(model=args.model, retries=max(0, args.retries), temperature=args.temperature)

    if args.infile and args.outfile:
        run_bulk_csv(args.infile, args.outfile, mode=args.mode, cfg=cfg, brand_voice=args.brand_voice)
        logger.info("Wrote %s", args.outfile)
        return 0

    if args.topic:
        out = generate_seo(args.topic, mode=args.mode, cfg=cfg, brand_voice=args.brand_voice)
        print(json.dumps(out.model_dump(), indent=2, ensure_ascii=False))
        return 0

    logger.error("Provide either --topic OR --in + --out.")
    return 3


if __name__ == "__main__":
    raise SystemExit(run_cli())