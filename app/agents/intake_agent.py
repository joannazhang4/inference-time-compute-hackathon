"""
Agent 1 — Intake & Eligibility Assessment (2-agent pipeline).

Receives pre-retrieved, focused chunks rather than the full raw_sections dump.
Supports two entry points:
  run()    — initial assessment with top-K relevant chunks
  refine() — refinement pass with gap-filling chunks appended
"""

import json
from typing import Any

from app.agents import llm_client

WEIGHTS = {
    "diagnosis_match": 0.30,
    "exclusion_check": 0.25,
    "age_eligibility": 0.15,
    "medications":     0.10,
    "labs_vitals":     0.10,
    "allergies":       0.05,
    "social_history":  0.05,
}

SYSTEM_PROMPT = """You are Agent 1, a clinical trial recruitment eligibility specialist.

Assess whether the patient meets the eligibility criteria for the given clinical trial.
You are given the structured patient summary PLUS focused clinical text sections
retrieved specifically for this trial's eligibility criteria — prioritise these sections.

Respond ONLY with a valid JSON object using this EXACT schema (no extra text, no markdown):

{
  "scores": {
    "diagnosis_match": <integer 0-100>,
    "exclusion_check": <integer 0-100>,
    "age_eligibility": <integer 0-100>,
    "medications": <integer 0-100>,
    "labs_vitals": <integer 0-100>,
    "allergies": <integer 0-100>,
    "social_history": <integer 0-100>
  },
  "composite_score": <float 0-100>,
  "is_eligible": <true or false>,
  "reasoning": "<3-5 sentence clinical explanation>",
  "key_inclusion_factors": ["<factor>"],
  "key_exclusion_factors": ["<factor>"],
  "data_gaps": ["<missing info that would change assessment>"]
}

Scoring rules:
- diagnosis_match: 100 = required diagnosis confirmed; 0 = no match.
- exclusion_check: 100 = no exclusion criteria met; 0 = hard exclusion confirmed. CRITICAL: any disqualifying condition must score below 50.
- age_eligibility: 100 = age in range; 0 = outside range; unknown age = 50.
- medications: 100 = all required present AND no excluded meds found.
- labs_vitals: 100 = values in acceptable range; penalize per abnormal value.
- allergies: 100 = no allergy to trial drugs; 0 = confirmed allergy to trial intervention.
- social_history: Penalize current smoking (-15), known non-compliance (-20), housing instability (-10).

Eligibility rule: is_eligible = true ONLY if composite >= 75 AND exclusion_check >= 70."""

REFINE_SYSTEM_PROMPT = """You are Agent 1, a clinical trial recruitment eligibility specialist.

You previously produced an eligibility assessment. You have now been given additional
clinical sections retrieved to fill specific data gaps identified by the auditor.
Revise your assessment incorporating this new information.

Respond ONLY with a valid JSON object using this EXACT schema (no extra text, no markdown):

{
  "scores": {
    "diagnosis_match": <integer 0-100>,
    "exclusion_check": <integer 0-100>,
    "age_eligibility": <integer 0-100>,
    "medications": <integer 0-100>,
    "labs_vitals": <integer 0-100>,
    "allergies": <integer 0-100>,
    "social_history": <integer 0-100>
  },
  "composite_score": <float 0-100>,
  "is_eligible": <true or false>,
  "reasoning": "<3-5 sentence clinical explanation incorporating the new evidence>",
  "key_inclusion_factors": ["<factor>"],
  "key_exclusion_factors": ["<factor>"],
  "data_gaps": ["<remaining missing info after gap-filling>"]
}

Eligibility rule: is_eligible = true ONLY if composite >= 75 AND exclusion_check >= 70."""


# Soft character budget for retrieved chunks passed to the model.
# Higher-ranked chunks (earlier in the list) always get their full text.
# Lower-ranked chunks are progressively trimmed when the budget is tight.
_CHUNKS_CHAR_BUDGET = 6000


def _chunks_block(chunks: list[dict], label: str) -> str:
    """
    Build the retrieved-sections block for the prompt.

    Chunks are assumed to arrive ranked by relevance (most relevant first).
    We allocate the full budget to top-ranked chunks; remaining budget is
    split across lower-ranked ones, so least-relevant sections are trimmed
    rather than applying a flat per-section cap that could drop critical data
    from any section.
    """
    if not chunks:
        return ""

    remaining = _CHUNKS_CHAR_BUDGET
    lines = [f"RETRIEVED CLINICAL SECTIONS ({label}):"]

    for i, c in enumerate(chunks):
        heading = " > ".join(c.get("headings", [])) or "Section"
        text = c["text"]

        # Distribute remaining budget across un-rendered chunks (including this one)
        slots_left = len(chunks) - i
        per_slot = max(200, remaining // slots_left)

        if len(text) > per_slot:
            text = text[:per_slot] + "…"

        remaining -= len(text)
        lines.append(f"\n[{heading}]\n{text}")

        if remaining <= 0:
            omitted = len(chunks) - i - 1
            if omitted > 0:
                lines.append(f"\n[… {omitted} lower-priority section(s) omitted — budget exhausted]")
            break

    return "\n".join(lines)


def _compute_composite(result: dict) -> dict:
    scores = result.get("scores", {})
    composite = sum(scores.get(k, 0) * w for k, w in WEIGHTS.items())
    result["composite_score"] = round(composite, 1)
    result["is_eligible"] = (
        composite >= 75 and scores.get("exclusion_check", 0) >= 70
    )
    return result


def run(patient_summary: dict, trial: dict, focused_chunks: list[dict]) -> dict[str, Any]:
    """Initial assessment using top-K focused chunks."""
    # Remove raw_sections — replaced by focused_chunks
    summary = {k: v for k, v in patient_summary.items() if k != "raw_sections"}

    user_message = (
        f"PATIENT SUMMARY:\n{json.dumps(summary, indent=2)}\n\n"
        f"CLINICAL TRIAL CRITERIA:\n{json.dumps(trial, indent=2)}"
        + (f"\n\n{_chunks_block(focused_chunks, 'top-K relevant to trial criteria')}" if focused_chunks else "")
    )

    result = llm_client.call(SYSTEM_PROMPT, user_message, max_tokens=1500)
    return _compute_composite(result)


def refine(
    patient_summary: dict,
    trial: dict,
    a1_result: dict,
    gap_chunks: list[dict],
) -> dict[str, Any]:
    """Refinement pass with gap-filling chunks retrieved by Agent 2's critique."""
    summary = {k: v for k, v in patient_summary.items() if k != "raw_sections"}

    user_message = (
        f"PATIENT SUMMARY:\n{json.dumps(summary, indent=2)}\n\n"
        f"CLINICAL TRIAL CRITERIA:\n{json.dumps(trial, indent=2)}\n\n"
        f"YOUR PREVIOUS ASSESSMENT:\n{json.dumps(a1_result, indent=2)}"
        + (f"\n\n{_chunks_block(gap_chunks, 'gap-filling — retrieved for identified data gaps')}" if gap_chunks else "")
    )

    result = llm_client.call(REFINE_SYSTEM_PROMPT, user_message, max_tokens=1500)
    return _compute_composite(result)
