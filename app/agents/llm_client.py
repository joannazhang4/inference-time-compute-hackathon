"""
Unified LLM client that supports both Ollama (local) and Anthropic (cloud).

Set LLM_BACKEND=ollama in .env to use Ollama locally.
Set LLM_BACKEND=anthropic to use Claude via the Anthropic API.

Ollama uses the OpenAI-compatible endpoint at http://localhost:11434/v1
so we use the openai package for both backends.
"""

import json
import os
import re

from dotenv import load_dotenv

load_dotenv()

_BACKEND = os.getenv("LLM_BACKEND", "ollama").lower()
_OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
_OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")
_CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
_ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")


def _clean_json(text: str) -> str:
    """Strip markdown fences and extract first JSON object."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    # Find the first { ... } block in case the model adds preamble
    m = re.search(r"\{.*\}", text, re.DOTALL)
    return m.group(0) if m else text


def call(system_prompt: str, user_message: str, max_tokens: int = 2048) -> dict:
    """
    Call the configured LLM backend with a system + user message.
    Returns the parsed JSON dict from the model response.
    """
    if _BACKEND == "anthropic":
        return _call_anthropic(system_prompt, user_message, max_tokens)
    return _call_ollama(system_prompt, user_message, max_tokens)


def _call_ollama(system_prompt: str, user_message: str, max_tokens: int) -> dict:
    from openai import OpenAI

    client = OpenAI(
        base_url=_OLLAMA_BASE_URL,
        api_key="ollama",  # Ollama requires any non-empty string
    )

    response = client.chat.completions.create(
        model=_OLLAMA_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=max_tokens,
        temperature=0.1,  # Low temperature for consistent clinical reasoning
    )

    raw = response.choices[0].message.content or ""
    cleaned = _clean_json(raw)
    return json.loads(cleaned)


def _call_anthropic(system_prompt: str, user_message: str, max_tokens: int) -> dict:
    import anthropic

    if not _ANTHROPIC_API_KEY:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY is not set. "
            "Either set it in .env or switch to LLM_BACKEND=ollama."
        )

    client = anthropic.Anthropic(api_key=_ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=_CLAUDE_MODEL,
        max_tokens=max_tokens,
        temperature=0.1,
        system=[{
            "type": "text",
            "text": system_prompt,
            "cache_control": {"type": "ephemeral"}
        }],
        messages=[{"role": "user", "content": user_message}],
    )

    raw = response.content[0].text.strip()
    cleaned = _clean_json(raw)
    return json.loads(cleaned)


def current_backend_info() -> str:
    if _BACKEND == "anthropic":
        return f"Anthropic / {_CLAUDE_MODEL}"
    return f"Ollama / {_OLLAMA_MODEL} @ {_OLLAMA_BASE_URL}"