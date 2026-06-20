"""
Chunk retrieval service for the 2-agent pipeline.

Embeds trial eligibility criteria and patient PDF chunks using Ollama's
embedding endpoint, then returns the top-K most relevant chunks via cosine
similarity. Falls back to TF-IDF keyword scoring if Ollama embeddings are
unavailable (e.g. nomic-embed-text not pulled).
"""

import os
import math
import logging
import re
from collections import Counter

log = logging.getLogger(__name__)

_OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _embed_batch(texts: list[str]) -> list[list[float]] | None:
    try:
        from openai import OpenAI
        client = OpenAI(base_url=_OLLAMA_BASE_URL, api_key="ollama")
        resp = client.embeddings.create(model=_EMBED_MODEL, input=texts)
        return [item.embedding for item in resp.data]
    except Exception as exc:
        log.debug("Ollama embedding unavailable (%s); using keyword fallback.", exc)
        return None


def _tfidf_scores(texts: list[str], query: str) -> list[float]:
    def tokenize(s: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", s.lower())

    query_terms = set(tokenize(query))
    doc_tokens = [tokenize(t) for t in texts]
    n = len(doc_tokens)
    df: Counter = Counter()
    for tokens in doc_tokens:
        df.update(set(tokens))

    scores = []
    for tokens in doc_tokens:
        tf = Counter(tokens)
        score = sum(
            (1 + math.log(tf[t])) * math.log((n + 1) / (df[t] + 1))
            for t in query_terms if t in tf
        )
        scores.append(score)
    return scores


def top_k_chunks(chunks: list[dict], query: str, k: int = 6) -> list[dict]:
    """
    Return up to k chunks most relevant to query.
    chunks: list of {"text": str, "headings": list[str], ...}
    """
    if not chunks:
        return []

    texts = [c["text"] for c in chunks]
    embeddings = _embed_batch([query] + texts)

    if embeddings and len(embeddings) == len(texts) + 1:
        query_emb = embeddings[0]
        scores = [_cosine(query_emb, e) for e in embeddings[1:]]
    else:
        scores = _tfidf_scores(texts, query)

    ranked = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
    return [chunks[i] for i in ranked[:k]]


def sections_to_chunks(raw_sections: dict) -> list[dict]:
    """Convert the stored {section_name: text} dict back into chunk dicts."""
    return [{"text": text, "headings": [name]} for name, text in raw_sections.items() if text]


def build_eligibility_query(trial: dict) -> str:
    """Flatten trial eligibility criteria into a retrieval query string."""
    parts: list[str] = []
    if trial.get("required_diagnoses"):
        parts.append("diagnoses: " + ", ".join(trial["required_diagnoses"]))
    if trial.get("excluded_diagnoses"):
        parts.append("excluded conditions: " + ", ".join(trial["excluded_diagnoses"]))
    if trial.get("required_medications"):
        parts.append("medications: " + ", ".join(trial["required_medications"]))
    if trial.get("excluded_medications"):
        parts.append("excluded medications: " + ", ".join(trial["excluded_medications"]))
    if trial.get("required_lab_criteria"):
        parts.append("lab criteria: " + ", ".join(trial["required_lab_criteria"]))
    if trial.get("excluded_allergies"):
        parts.append("allergies to exclude: " + ", ".join(trial["excluded_allergies"]))
    if trial.get("additional_criteria"):
        parts.append(trial["additional_criteria"])
    if trial.get("description"):
        parts.append(trial["description"])
    return " ".join(parts) or "clinical trial eligibility criteria"


def retrieve_gap_chunks(
    chunks: list[dict],
    gaps: list[str],
    already_included: list[dict],
    k_per_gap: int = 3,
) -> list[dict]:
    """
    For each identified gap, retrieve top-k chunks not already included.
    Returns deduplicated list of additional chunks.
    """
    included_texts = {c["text"] for c in already_included}
    remaining = [c for c in chunks if c["text"] not in included_texts]
    if not remaining:
        return []

    added: dict[str, dict] = {}
    for gap in gaps:
        for chunk in top_k_chunks(remaining, gap, k=k_per_gap):
            added[chunk["text"]] = chunk

    return list(added.values())
