"""
Agent 1 — Intake & Eligibility Assessment.

Scoring weights (must sum to 100):
  diagnosis_match    30 %   — Primary/secondary Dx alignment with required Dx
  exclusion_check    25 %   — Absence of disqualifying conditions / meds
  age_eligibility    15 %   — Within trial age window
  medications        10 %   — Required meds present; excluded meds absent
  labs_vitals        10 %   — Key biomarkers within acceptable ranges
  allergies           5 %   — No allergies to trial interventions
  social_history      5 %   — Compliance factors (smoking, stability, etc.)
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

Eligibility rule: is_eligible = true ONLY if composite >= 60 AND exclusion_check >= 70."""


def run(patient_summary: dict, trial: dict) -> dict[str, Any]:
    """Run Agent 1 and return the parsed JSON result."""
    # Pull raw sections out before serialising the summary so they don't
    # inflate the structured JSON — they're appended separately as plain text.
    raw_sections: dict = patient_summary.pop("raw_sections", {}) or {}

    raw_sections_block = ""
    if raw_sections:
        lines = ["RAW CLINICAL SECTIONS (from PDF chunking — use to fill gaps in the structured summary):"]
        for heading, body in raw_sections.items():
            lines.append(f"\n[{heading}]\n{body[:800]}")  # cap per section to stay within context
        raw_sections_block = "\n".join(lines)

    user_message = (
        f"PATIENT SUMMARY:\n{json.dumps(patient_summary, indent=2)}\n\n"
        f"CLINICAL TRIAL CRITERIA:\n{json.dumps(trial, indent=2)}"
        + (f"\n\n{raw_sections_block}" if raw_sections_block else "")
    )

    result = llm_client.call(SYSTEM_PROMPT, user_message, max_tokens=1500)

    # Recompute composite to guard against model arithmetic errors
    scores = result.get("scores", {})
    composite = sum(scores.get(k, 0) * w for k, w in WEIGHTS.items())
    result["composite_score"] = round(composite, 1)
    result["is_eligible"] = (
        composite >= 60 and scores.get("exclusion_check", 0) >= 70
    )

    return result
