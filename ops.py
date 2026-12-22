"""Shared classroom inputs and Gemini connection. Offline is the default."""
import argparse
import json
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite"
INCIDENT = ("T-1024 is OPEN. Customers cannot complete payments. "
            "payment-api returns HTTP 503. CPU is 96%. One of three replicas is available.")
RULES = ("You are an IT operations analyst. Use only supplied evidence. "
         "State observed impact. Do not claim a confirmed cause or a completed change.")


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    ticket_id: str = Field(pattern=r"^T-[0-9]{4}$")
    application: str
    summary: str = Field(min_length=1)
    action: Literal["INVESTIGATE", "RESTART"]
    cause_confirmed: bool


def options(cases=()):
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    if cases:
        parser.add_argument("--case", choices=cases, default=cases[0])
    args = parser.parse_args()
    print("LIVE " + MODEL if args.live else "OFFLINE (scripted model)")
    return args


def generate(live, contents, example, **settings):
    config = types.GenerateContentConfig(**settings)
    if not live:
        return example
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Missing GEMINI_API_KEY. Configure .env or omit --live.")
    try:
        with genai.Client(api_key=key, http_options={"timeout": 45000}) as client:
            response = client.models.generate_content(
                model=MODEL, contents=contents, config=config)
    except Exception as exc:
        raise SystemExit(f"Gemini request failed: {type(exc).__name__} "
                         f"{getattr(exc, 'code', '')}. Check access, quota and network.") from None
    if not response.candidates or response.candidates[0].finish_reason != "STOP":
        reason = response.candidates[0].finish_reason if response.candidates else "no candidate"
        raise SystemExit(f"Incomplete response: {reason}")
    result = response.candidates[0].content
    if not result or not result.parts:
        raise SystemExit("No usable content.")
    return result


def text(live, prompt, example, **settings):
    sample = types.ModelContent(parts=[types.Part(text=example)])
    result = generate(live, prompt, sample, **settings)
    answer = "".join(p.text for p in result.parts if p.text and not p.thought)
    if not answer:
        raise SystemExit("Expected a text response.")
    return answer


def report_json(live):
    example = json.dumps(dict(ticket_id="T-1024", application="payment-api",
        summary="Payments fail with HTTP 503.", action="INVESTIGATE", cause_confirmed=False))
    return text(live, INCIDENT + " Recommend investigation. Cause is unconfirmed.",
                example, system_instruction=RULES, response_mime_type="application/json",
                response_json_schema=Report.model_json_schema())
