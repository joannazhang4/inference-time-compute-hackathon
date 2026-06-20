"""
Agent 3 — Action Planner.

Translates the reconciled verdict from Agents 1 & 2 into a concrete
recruiter action with priority and follow-up scheduling.
"""

import json
from typing import Any

from app.agents import llm_client

SYSTEM_PROMPT = """You are Agent 3, a clinical trial recruitment action planner.

Based on the eligibility assessments from Agent 1 and Agent 2, produce a single
actionable recommendation for the recruiter.

Choose exactly ONE action_type:
- "proceed_recruitment"  — composite >= 70, both agents agree eligible, no critical flags
- "coordinator_review"   — composite 50-69, or agents disagree, or critical_flags present
- "follow_up_weeks"      — composite 40-59, or resolvable barrier (specify follow_up_weeks 2-12)
- "disqualified"         — composite < 40, or hard exclusion confirmed, or exclusion_check < 50

Choose ONE priority:
- "high"   — urgent recruitment opportunity or urgent review needed
- "medium" — standard timeline
- "low"    — routine follow-up; low enrollment value

Respond ONLY with a valid JSON object (no extra text, no markdown):

{
  "action_type": "<proceed_recruitment|coordinator_review|follow_up_weeks|disqualified>",
  "priority": "<high|medium|low>",
  "follow_up_weeks": <integer 2-12 or null>,
  "recruiter_message": "<1-2 sentence plain English summary for the recruiter>",
  "reasoning": "<3-5 sentence clinical and operational rationale>",
  "coordinator_notes": "<detailed notes if coordinator_review, otherwise null>",
  "next_steps": ["<step1>", "<step2>", "<step3>"]
}"""


def run(patient_summary: dict, trial: dict, agent1_result: dict, agent2_result: dict) -> dict[str, Any]:
    """Run Agent 3 and return the parsed JSON result."""
    user_message = (
        f"PATIENT SUMMARY:\n{json.dumps(patient_summary, indent=2)}\n\n"
        f"CLINICAL TRIAL CRITERIA:\n{json.dumps(trial, indent=2)}\n\n"
        f"AGENT 1 ASSESSMENT:\n{json.dumps(agent1_result, indent=2)}\n\n"
        f"AGENT 2 REVIEW:\n{json.dumps(agent2_result, indent=2)}"
    )

    return llm_client.call(SYSTEM_PROMPT, user_message, max_tokens=1000)
