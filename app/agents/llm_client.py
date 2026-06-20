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

# Module-level singleton — avoids re-initialising the client on every call
_anthropic_client = None

def _get_anthropic_client():
    global _anthropic_client
    if _anthropic_client is None:
        import anthropic
        if not _ANTHROPIC_API_KEY:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY is not set. "
                "Either set it in .env or switch to LLM_BACKEND=ollama."
            )
        _anthropic_client = anthropic.Anthropic(api_key=_ANTHROPIC_API_KEY)
    return _anthropic_client


def _clean_json(text: str) -> str:
    """Strip markdown fences and extract first JSON object."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    m = re.search(r"\{.*\}", text, re.DOTALL)
    return m.group(0) if m else text


def _parse_with_retry(raw: str, retries: int = 2) -> dict:
    """Attempt JSON parse; on failure strip trailing noise and retry."""
    cleaned = _clean_json(raw)
    for attempt in range(retries + 1):
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            if attempt == retries:
                raise
            # Try progressively stripping content after the last closing brace
            last_brace = cleaned.rfind("}")
            if last_brace == -1:
                raise
            cleaned = cleaned[: last_brace + 1]


def call(system_prompt: str, user_message: str, max_tokens: int = 2048) -> dict:
    """
    Call the configured LLM backend with a system + user message.
    Returns the parsed JSON dict from the model response.
    """
    if _BACKEND == "anthropic":
        return _call_anthropic(system_prompt, user_message, max_tokens)
    return _call_ollama(system_prompt, user_message, max_tokens)


def call_with_context(
    system: str,
    shared_context: str,
    agent_context: str,
    max_tokens: int = 2048,
) -> dict:
    """
    Call Anthropic with shared_context under cache_control: ephemeral so that the
    patient+trial prefix is reused across all agent calls in one run.
    Falls back to a plain concatenated call for Ollama.
    """
    if _BACKEND == "anthropic":
        return _call_anthropic_with_cache(system, shared_context, agent_context, max_tokens)
    return _call_ollama(system, shared_context + "\n\n" + agent_context, max_tokens)


def _call_ollama(system_prompt: str, user_message: str, max_tokens: int) -> dict:
    from openai import OpenAI

    client = OpenAI(
        base_url=_OLLAMA_BASE_URL,
        api_key="ollama",
    )

    response = client.chat.completions.create(
        model=_OLLAMA_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_tokens=max_tokens,
        temperature=0.1,
    )

    raw = response.choices[0].message.content or ""
    return _parse_with_retry(raw)


def _call_anthropic(system_prompt: str, user_message: str, max_tokens: int) -> dict:
    client = _get_anthropic_client()
    response = client.messages.create(
        model=_CLAUDE_MODEL,
        max_tokens=max_tokens,
        temperature=0.1,
        system=[{
            "type": "text",
            "text": system_prompt,
            "cache_control": {"type": "ephemeral"},
        }],
        messages=[{"role": "user", "content": user_message}],
    )

    raw = response.content[0].text.strip()
    return _parse_with_retry(raw)


def _call_anthropic_with_cache(
    system: str,
    shared_context: str,
    agent_context: str,
    max_tokens: int,
) -> dict:
    """
    Pass shared_context with cache_control: ephemeral so the token prefix is cached
    across all six agent calls in one pipeline run.
    """
    client = _get_anthropic_client()
    response = client.messages.create(
        model=_CLAUDE_MODEL,
        max_tokens=max_tokens,
        temperature=0.1,
        system=[{
            "type": "text",
            "text": system,
            "cache_control": {"type": "ephemeral"},
        }],
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": shared_context,
                    "cache_control": {"type": "ephemeral"},
                },
                {
                    "type": "text",
                    "text": agent_context,
                },
            ],
        }],
    )

    raw = response.content[0].text.strip()
    return _parse_with_retry(raw)


def current_backend_info() -> str:
    if _BACKEND == "anthropic":
        return f"Anthropic / {_CLAUDE_MODEL}"
    return f"Ollama / {_OLLAMA_MODEL} @ {_OLLAMA_BASE_URL}"
