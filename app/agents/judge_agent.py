"""
Agent 2 — Eligibility Judge.

Independently audits Agent 1's decision for clinical accuracy.
"""

import json
from typing import Any

from app.agents import llm_client

SYSTEM_PROMPT = """You are Agent 2, an independent clinical trial eligibility auditor.

Review Agent 1's assessment for errors, missed exclusion criteria, or inconsistencies.

Respond ONLY with a valid JSON object using this EXACT schema (no extra text, no markdown):

{
  "agrees_with_agent1": <true or false>,
  "confidence": "<high, medium, or low>",
  "reasoning": "<3-5 sentence independent clinical analysis>",
  "score_corrections": {
    "<dimension_name>": {
      "agent1_score": <original score>,
      "corrected_score": <your corrected score>,
      "rationale": "<why>"
    }
  },
  "final_composite_score": <float 0-100>,
  "final_is_eligible": <true or false>,
  "critical_flags": ["<safety concern or hard stop>"],
  "recommended_additional_data": ["<test or information needed>"]
}

Look for:
- Missed hard exclusion criteria (active infection, organ failure, allergy to trial drugs)
- Incorrect age or medication interpretation
- Logical contradictions between scores and reasoning
- Missing comorbidities that would disqualify the patient

If no corrections needed, return empty score_corrections object {}.
final_is_eligible = true ONLY if final_composite_score >= 60 AND exclusion_check >= 70."""


def run(patient_summary: dict, trial: dict, agent1_result: dict) -> dict[str, Any]:
    """Run Agent 2 and return the parsed JSON result."""
    user_message = (
        f"PATIENT SUMMARY:\n{json.dumps(patient_summary, indent=2)}\n\n"
        f"CLINICAL TRIAL CRITERIA:\n{json.dumps(trial, indent=2)}\n\n"
        f"AGENT 1 ASSESSMENT:\n{json.dumps(agent1_result, indent=2)}"
    )

    return llm_client.call(SYSTEM_PROMPT, user_message, max_tokens=1500)
