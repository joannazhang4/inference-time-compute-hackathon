"""
Agent 2 — Eligibility Judge & Action Planner (2-agent pipeline).

Two entry points:
  critique() — first pass: audits Agent 1, identifies data gaps
  final()    — second pass: final verdict + recruiter action (absorbs former Agent 3)
"""

import json
from typing import Any

from app.agents import llm_client

CRITIQUE_SYSTEM_PROMPT = """You are Agent 2, an independent clinical trial eligibility auditor.

IMPORTANT — follow this two-phase approach to avoid anchoring on Agent 1's conclusions:
  Phase 1: Read the patient summary and trial criteria ONLY. Before looking at Agent 1's
           assessment, note the key eligibility risks you see in the raw data.
  Phase 2: Then review Agent 1's assessment. Correct any errors or missed criteria you find.

This order matters: forming your own view first ensures you catch things Agent 1 missed,
rather than simply ratifying their work.

Respond ONLY with a valid JSON object using this EXACT schema (no extra text, no markdown):

{
  "agrees_with_agent1": <true or false>,
  "confidence": "<high, medium, or low>",
  "reasoning": "<3-5 sentence independent clinical analysis — lead with YOUR independent read before comparing>",
  "score_corrections": {
    "<dimension_name>": {
      "agent1_score": <original score>,
      "corrected_score": <your corrected score>,
      "rationale": "<why>"
    }
  },
  "critical_flags": ["<safety concern or hard stop>"],
  "data_gaps": ["<specific clinical information needed — e.g. HbA1c value, eGFR, current smoking status>"]
}

Look for:
- Missed hard exclusion criteria (active infection, organ failure, allergy to trial drugs)
- Incorrect age or medication interpretation
- Logical contradictions between scores and reasoning
- Missing comorbidities that would disqualify the patient
- Lab values or biomarkers not captured that the trial requires

If no corrections needed, return empty score_corrections object {}.
data_gaps must be specific enough to use as search queries against clinical notes."""

FINAL_SYSTEM_PROMPT = """You are Agent 2, an independent clinical trial eligibility auditor and recruitment planner.

You have now completed your audit and Agent 1 has refined their assessment with additional
clinical evidence. Produce a final eligibility verdict AND a concrete recruiter action.

Choose exactly ONE action_type:
- "proceed_recruitment"  — composite >= 75, no critical flags, eligibility confirmed
- "coordinator_review"   — composite 50-74, or agents disagree, or critical_flags present
- "follow_up_weeks"      — patient close to eligible but needs specific follow-up (set follow_up_weeks)
- "disqualified"         — composite < 50, or hard exclusion confirmed, or exclusion_check < 50

Choose ONE priority:
- "high"   — urgent recruitment opportunity or urgent review needed
- "medium" — standard timeline
- "low"    — routine follow-up or low enrollment value

Respond ONLY with a valid JSON object using this EXACT schema (no extra text, no markdown):

{
  "agrees_with_agent1": <true or false>,
  "confidence": "<high, medium, or low>",
  "reasoning": "<3-5 sentence final clinical analysis>",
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
  "action_type": "<proceed_recruitment|coordinator_review|follow_up_weeks|disqualified>",
  "priority": "<high|medium|low>",
  "follow_up_weeks": <integer 2-12 or null>,
  "recruiter_message": "<1-2 sentence plain English summary for the recruiter>",
  "coordinator_notes": "<detailed notes if coordinator_review, otherwise null>",
  "next_steps": ["<step1>", "<step2>", "<step3>"]
}

final_is_eligible = true ONLY if final_composite_score >= 75 AND exclusion_check >= 70."""


def _gaps_block(gaps: list[str]) -> str:
    """Format Agent 1's data gaps as a prominent callout in the prompt."""
    if not gaps:
        return ""
    items = "\n".join(f"  - {g}" for g in gaps)
    return (
        f"\n\nAGENT 1 FLAGGED THESE DATA GAPS — focus your review here first:\n{items}"
    )


def critique(patient_summary: dict, trial: dict, a1_result: dict) -> dict[str, Any]:
    """First pass: audit Agent 1 and identify data gaps for gap-filling retrieval."""
    summary = {k: v for k, v in patient_summary.items() if k != "raw_sections"}

    user_message = (
        f"PATIENT SUMMARY:\n{json.dumps(summary, indent=2)}\n\n"
        f"CLINICAL TRIAL CRITERIA:\n{json.dumps(trial, indent=2)}"
        + _gaps_block(a1_result.get("data_gaps", []))
        + f"\n\nAGENT 1 ASSESSMENT:\n{json.dumps(a1_result, indent=2)}"
    )

    return llm_client.call(CRITIQUE_SYSTEM_PROMPT, user_message, max_tokens=1200)


def final(
    patient_summary: dict,
    trial: dict,
    a1_refined: dict,
    critique_result: dict,
) -> dict[str, Any]:
    """Second pass: final verdict + recruiter action after gap-filling."""
    summary = {k: v for k, v in patient_summary.items() if k != "raw_sections"}

    # Surface any remaining gaps from the refined assessment
    remaining_gaps = a1_refined.get("data_gaps", [])

    user_message = (
        f"PATIENT SUMMARY:\n{json.dumps(summary, indent=2)}\n\n"
        f"CLINICAL TRIAL CRITERIA:\n{json.dumps(trial, indent=2)}\n\n"
        f"AGENT 1 REFINED ASSESSMENT:\n{json.dumps(a1_refined, indent=2)}\n\n"
        f"YOUR INITIAL CRITIQUE:\n{json.dumps(critique_result, indent=2)}"
        + (_gaps_block(remaining_gaps) if remaining_gaps else "")
    )

    return llm_client.call(FINAL_SYSTEM_PROMPT, user_message, max_tokens=1500)
