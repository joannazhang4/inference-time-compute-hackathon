"""
Six specialized agents for the dependency-driven eligibility pipeline.
Each agent owns a subset of node types and is dispatched by the orchestrator.
"""

import json
import os

from sqlalchemy import text

from app.agents.adjacency_list import AdjacencyList
from app.agents import llm_client
from app.agents.intake_agent import WEIGHTS


class BaseDepAgent:
    def __init__(self, adj: AdjacencyList, patient_summary: dict, trial: dict):
        self.adj             = adj
        self.patient_summary = patient_summary
        self.trial           = trial

    def compute(self, node: dict) -> None:
        raise NotImplementedError


# ── GapResolutionAgent ────────────────────────────────────────────────────────

class GapResolutionAgent(BaseDepAgent):
    """node_type: gap_resolution"""

    def compute(self, node: dict) -> None:
        blocked_deps = [
            d for d in self.adj.get_dependencies(node["id"])
            if d["status"] == "blocked"
        ]
        critical_path = self.adj.get_critical_path()

        if not blocked_deps:
            self.adj.resolve(node["id"], {"gaps_resolved": [], "gaps_unresolvable": []})
            return

        system = (
            "You are a clinical data inference specialist. "
            "For each blocked data field, determine if its value can be inferred "
            "from the available patient data. Respond ONLY with valid JSON:\n"
            '{"resolutions": [{"field": "<name>", "inferred_value": <value or null>, '
            '"resolvable": true/false, "reason": "<explanation>"}]}'
        )

        blocked_summary = [
            {"field": d["label"], "block_reason": (d.get("metadata") or {}).get("block_reason")}
            for d in blocked_deps
        ]
        critical_labels = [c["label"] for c in critical_path[:5]]

        user = (
            f"PATIENT SUMMARY:\n{json.dumps(self.patient_summary, indent=2)}\n\n"
            f"BLOCKED FIELDS:\n{json.dumps(blocked_summary, indent=2)}\n\n"
            f"CRITICAL PATH (longest blocking chain): {critical_labels}\n\n"
            "For each blocked field, can it be inferred from other available patient data? "
            "If yes, provide the inferred value. If no, explain why it cannot be inferred."
        )

        result = llm_client.call(system, user, max_tokens=1024)
        resolutions = result.get("resolutions", [])

        resolved_gaps = []
        unresolvable_gaps = []

        for dep in blocked_deps:
            matching = next(
                (r for r in resolutions if r.get("field") == dep["label"]), None
            )
            if matching and matching.get("resolvable") and matching.get("inferred_value") is not None:
                self.adj.resolve(dep["id"], {"value": matching["inferred_value"], "inferred": True})
                resolved_gaps.append(dep["label"])
            else:
                reason = (matching or {}).get("reason", "Cannot be inferred from available data")
                self.adj.block(dep["id"], reason)
                unresolvable_gaps.append({"field": dep["label"], "reason": reason})

        self.adj.resolve(node["id"], {
            "gaps_resolved": resolved_gaps,
            "gaps_unresolvable": unresolvable_gaps,
        })


# ── EvidenceAgent ─────────────────────────────────────────────────────────────

class EvidenceAgent(BaseDepAgent):
    """node_type: score_dimension"""

    def compute(self, node: dict) -> None:
        deps = self.adj.get_dependencies(node["id"])
        resolved_values = {
            d["label"]: (d.get("value") or {}).get("value")
            for d in deps
            if d["status"] == "resolved"
        }

        dimension = node["label"]
        weight = WEIGHTS.get(dimension, 0.10)

        system = (
            "You are a clinical trial eligibility specialist scoring one dimension. "
            f"Score the '{dimension}' dimension (0-100) based on the patient data and trial criteria. "
            "Respond ONLY with valid JSON:\n"
            '{"score": <integer 0-100>, "reasoning": "<2-3 sentences>"}'
        )

        user = (
            f"DIMENSION: {dimension}\n"
            f"PATIENT DATA FOR THIS DIMENSION:\n{json.dumps(resolved_values, indent=2)}\n\n"
            f"TRIAL CRITERIA:\n{json.dumps(self.trial, indent=2)}\n\n"
            f"Scoring rules for {dimension}:\n"
            + _scoring_rule(dimension)
        )

        result = llm_client.call(system, user, max_tokens=512)
        score = max(0, min(100, int(result.get("score", 50))))
        reasoning = result.get("reasoning", "")

        self.adj.resolve(node["id"], {
            "score": score,
            "reasoning": reasoning,
            "dimension": dimension,
            "weight": weight,
        })


def _scoring_rule(dimension: str) -> str:
    rules = {
        "diagnosis_match": "100 = required diagnosis confirmed; 0 = no match.",
        "exclusion_check": "100 = no exclusion criteria met; 0 = hard exclusion confirmed. Any disqualifying condition must score below 50.",
        "age_eligibility": "100 = age in range; 0 = outside range; unknown age = 50.",
        "medications": "100 = all required present AND no excluded meds found.",
        "labs_vitals": "100 = values in acceptable range; penalize per abnormal value.",
        "allergies": "100 = no allergy to trial drugs; 0 = confirmed allergy to trial intervention.",
        "social_history": "Penalize current smoking (-15), known non-compliance (-20), housing instability (-10).",
    }
    return rules.get(dimension, "Score 0-100 based on how well the patient meets criteria for this dimension.")


# ── BlindAssessorAgent ────────────────────────────────────────────────────────

class BlindAssessorAgent(BaseDepAgent):
    """node_type: blind_score — must NOT read score_dimension nodes."""

    def compute(self, node: dict) -> None:
        # Fetch only raw data field deps — verified to contain only data_field node_types
        deps = self.adj.get_dependencies(node["id"])
        raw_data = {
            d["label"]: (d.get("value") or {}).get("value")
            for d in deps
            if d["status"] == "resolved" and d["node_type"] == "data_field"
        }

        system = (
            "You are an independent clinical eligibility assessor with NO access to prior scores. "
            "Assess patient eligibility from scratch using only the raw patient data provided. "
            "Respond ONLY with valid JSON:\n"
            '{"blind_scores": {"diagnosis_match": <0-100>, "exclusion_check": <0-100>, '
            '"age_eligibility": <0-100>, "medications": <0-100>, "labs_vitals": <0-100>, '
            '"allergies": <0-100>, "social_history": <0-100>}, '
            '"independent_eligible": <true/false>, "reasoning": "<3-4 sentences>"}'
        )

        user = (
            f"PATIENT RAW DATA:\n{json.dumps(raw_data, indent=2)}\n\n"
            f"TRIAL CRITERIA:\n{json.dumps(self.trial, indent=2)}\n\n"
            "Provide your independent eligibility assessment."
        )

        blind_result = llm_client.call(system, user, max_tokens=1024)
        blind_scores = blind_result.get("blind_scores", {})

        # Now read composite_score to find divergences
        composite_node = self.adj.db.execute(text("""
            SELECT id, value FROM dep_nodes
            WHERE node_type = 'composite_score'
            AND patient_id = :pid
            AND trial_id = :tid
            AND run_id = :run_id
            AND status = 'resolved'
            LIMIT 1
        """), {
            "pid": self.adj.patient_id,
            "tid": self.adj.trial_id,
            "run_id": self.adj.run_id,
        }).mappings().first()

        divergences = []
        if composite_node and composite_node["value"]:
            composite_scores = composite_node["value"].get("scores", {})
            diverge_system = (
                "Compare blind scores vs composite scores. "
                "Identify dimensions where they diverge by more than 15 points and explain why. "
                "Respond ONLY with valid JSON:\n"
                '{"divergences": [{"dimension": "<name>", "blind": <score>, "composite": <score>, "explanation": "<why they differ>"}]}'
            )
            diverge_user = (
                f"BLIND SCORES:\n{json.dumps(blind_scores, indent=2)}\n\n"
                f"COMPOSITE SCORES:\n{json.dumps(composite_scores, indent=2)}"
            )
            diverge_result = llm_client.call(diverge_system, diverge_user, max_tokens=512)
            divergences = diverge_result.get("divergences", [])

        self.adj.resolve(node["id"], {
            "blind_scores": blind_scores,
            "divergences": divergences,
            "independent_eligible": blind_result.get("independent_eligible"),
            "reasoning": blind_result.get("reasoning", ""),
        })


# ── ReconciliationAgent ───────────────────────────────────────────────────────

class ReconciliationAgent(BaseDepAgent):
    """node_type: reconciliation"""

    def compute(self, node: dict) -> None:
        deps = {d["node_type"]: d for d in self.adj.get_dependencies(node["id"])}

        composite = deps.get("composite_score", {})
        blind     = deps.get("blind_score", {})

        composite_val = composite.get("value") or {}
        blind_val     = blind.get("value") or {}

        # Compute weighted composite from dimension scores
        dim_scores = {}
        for d in self.adj.db.execute(text("""
            SELECT label, value FROM dep_nodes
            WHERE node_type = 'score_dimension'
            AND patient_id = :pid AND trial_id = :tid AND run_id = :run_id
            AND status = 'resolved'
        """), {
            "pid": self.adj.patient_id,
            "tid": self.adj.trial_id,
            "run_id": self.adj.run_id,
        }).mappings().all():
            dim_scores[d["label"]] = (d["value"] or {}).get("score", 0)

        server_composite = round(
            sum(dim_scores.get(k, 0) * w for k, w in WEIGHTS.items()), 1
        )

        system = (
            "You are a senior clinical trial eligibility reconciler. "
            "Given scored dimension results and an independent blind assessment, "
            "produce a final reconciled eligibility decision. "
            "Respond ONLY with valid JSON:\n"
            '{"final_score": <float 0-100>, "final_eligible": <true/false>, '
            '"flags": ["<unresolved disagreement or concern>"], '
            '"data_still_needed": ["<info that would change outcome>"], '
            '"reasoning": "<3-5 sentences>"}'
        )

        user = (
            f"DIMENSION SCORES:\n{json.dumps(dim_scores, indent=2)}\n"
            f"SERVER COMPOSITE SCORE: {server_composite}\n\n"
            f"BLIND ASSESSMENT:\n{json.dumps(blind_val, indent=2)}\n\n"
            f"DIVERGENCES: {json.dumps(blind_val.get('divergences', []), indent=2)}\n\n"
            f"TRIAL CRITERIA:\n{json.dumps(self.trial, indent=2)}\n\n"
            "Produce a final reconciled eligibility decision."
        )

        result = llm_client.call(system, user, max_tokens=1024)

        self.adj.resolve(node["id"], {
            "final_score": result.get("final_score", server_composite),
            "final_eligible": result.get("final_eligible"),
            "flags": result.get("flags", []),
            "data_still_needed": result.get("data_still_needed", []),
            "reasoning": result.get("reasoning", ""),
            "dimension_scores": dim_scores,
            "server_composite": server_composite,
        })


# ── RecruiterMemoryAgent ──────────────────────────────────────────────────────

class RecruiterMemoryAgent(BaseDepAgent):
    """node_type: pattern_match"""

    def compute(self, node: dict) -> None:
        embedding = _get_embedding(self.patient_summary)
        similar = self.adj.get_similar_patients(embedding, top_k=5) if embedding else []

        # Query recruiter's recent decisions in the ambiguous zone (60–80)
        recent_decisions = self.adj.db.execute(text("""
            SELECT ea.composite_score, ea.is_eligible, ea.action_type,
                   ea.agent2_reasoning, p.age, p.gender
            FROM eligibility_assessments ea
            JOIN patients p ON p.id = ea.patient_id
            WHERE ea.trial_id = :tid
            AND ea.composite_score BETWEEN 60 AND 80
            ORDER BY ea.updated_at DESC
            LIMIT 10
        """), {"tid": self.adj.trial_id}).mappings().all()
        recent_list = [dict(r) for r in recent_decisions]

        system = (
            "You are a recruiter behavior pattern analyst. "
            "Based on similar past cases and recruiter history, predict outcomes. "
            "Respond ONLY with valid JSON:\n"
            '{"predicted_decision": "<proceed_recruitment|coordinator_review|follow_up_weeks|disqualified>", '
            '"pattern": "<what pattern this patient fits>", '
            '"override_risk": "<low|medium|high>", '
            '"override_reason": "<why recruiter might override the score>"}'
        )

        user = (
            f"CURRENT PATIENT:\n{json.dumps(self.patient_summary, indent=2)}\n\n"
            f"SIMILAR PAST CASES:\n{json.dumps(similar, indent=2)}\n\n"
            f"RECRUITER HISTORY (ambiguous zone 60-80):\n{json.dumps(recent_list, indent=2)}\n\n"
            "Predict what this recruiter would likely decide and what pattern this patient fits."
        )

        result = llm_client.call(system, user, max_tokens=768)

        self.adj.resolve(node["id"], {
            "predicted_decision": result.get("predicted_decision"),
            "pattern": result.get("pattern"),
            "override_risk": result.get("override_risk"),
            "override_reason": result.get("override_reason"),
            "similar_cases_count": len(similar),
        }, embedding=embedding)


def _get_embedding(patient_summary: dict) -> list[float] | None:
    """Generate a 1536-dim embedding of the patient summary."""
    _backend = os.getenv("LLM_BACKEND", "ollama").lower()
    if _backend != "anthropic":
        # For Ollama: return a zero vector (no embedding support)
        return None

    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        return None

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        text_input = json.dumps({
            k: v for k, v in patient_summary.items()
            if k != "raw_sections"
        })[:3000]
        # Anthropic doesn't have an embeddings endpoint; use voyage-3 via their API
        # or fall back to a simple hash-based placeholder for local testing
        # In production, integrate with voyage-ai or OpenAI embeddings
        return None
    except Exception:
        return None


# ── CyclePlanningAgent ────────────────────────────────────────────────────────

class CyclePlanningAgent(BaseDepAgent):
    """node_type: timeline"""

    def compute(self, node: dict) -> None:
        deps = {d["node_type"]: d for d in self.adj.get_dependencies(node["id"])}

        reconciliation = deps.get("reconciliation", {})
        pattern_match  = deps.get("pattern_match", {})

        recon_val   = reconciliation.get("value") or {}
        pattern_val = pattern_match.get("value") or {}

        # Historical enrollment timings for this trial
        historical = self.adj.db.execute(text("""
            SELECT ea.composite_score, ea.is_eligible, ea.action_type,
                   ea.created_at, ea.updated_at, p.age, p.gender
            FROM eligibility_assessments ea
            JOIN patients p ON p.id = ea.patient_id
            WHERE ea.trial_id = :tid
            AND ea.is_eligible = true
            ORDER BY ea.created_at DESC
            LIMIT 5
        """), {"tid": self.adj.trial_id}).mappings().all()
        historical_list = [dict(r) for r in historical]

        system = (
            "You are a clinical trial enrollment timeline planner. "
            "Based on eligibility results, recruiter memory, and historical timelines, "
            "produce a detailed enrollment plan. "
            "Respond ONLY with valid JSON:\n"
            '{"timeline": "<overall screening-to-enrollment timeline>", '
            '"milestones": [{"week": <int>, "milestone": "<description>", "risk": "<low|medium|high>"}], '
            '"patient_benefit": "<why this trial benefits this specific patient>", '
            '"risk_flags": ["<patient-specific risks at enrollment>"]}'
        )

        user = (
            f"RECONCILED ELIGIBILITY:\n{json.dumps(recon_val, indent=2)}\n\n"
            f"RECRUITER MEMORY PATTERN:\n{json.dumps(pattern_val, indent=2)}\n\n"
            f"HISTORICAL ENROLLMENT TIMELINES:\n{json.dumps(historical_list, indent=2)}\n\n"
            f"PATIENT PROFILE:\n{json.dumps({k: v for k, v in self.patient_summary.items() if k != 'raw_sections'}, indent=2)}\n\n"
            f"TRIAL:\n{json.dumps(self.trial, indent=2)}\n\n"
            "Produce a week-by-week enrollment timeline with patient-specific risks and benefit statement."
        )

        result = llm_client.call(system, user, max_tokens=1500)

        self.adj.resolve(node["id"], {
            "timeline": result.get("timeline"),
            "milestones": result.get("milestones", []),
            "patient_benefit": result.get("patient_benefit"),
            "risk_flags": result.get("risk_flags", []),
            "final_score": recon_val.get("final_score"),
            "final_eligible": recon_val.get("final_eligible"),
        })
