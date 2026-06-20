"""
Dependency-driven orchestrator — polls for ready nodes and dispatches agents.
Toggle with USE_DEPENDENCY_PIPELINE=true.
"""

from sqlalchemy.orm import Session

from app.agents.adjacency_list import AdjacencyList
from app.agents.dep_agents import (
    GapResolutionAgent,
    EvidenceAgent,
    BlindAssessorAgent,
    ReconciliationAgent,
    RecruiterMemoryAgent,
    CyclePlanningAgent,
)

NODE_TO_AGENT = {
    "gap_resolution":   GapResolutionAgent,
    "score_dimension":  EvidenceAgent,
    "blind_score":      BlindAssessorAgent,
    "reconciliation":   ReconciliationAgent,
    "pattern_match":    RecruiterMemoryAgent,
    "timeline":         CyclePlanningAgent,
}


class DependencyOrchestrator:

    def __init__(self, db: Session):
        self.db = db

    def run(self, patient_id: int, trial_id: int, include_timeline: bool = True) -> dict:
        from app import models
        from app.services.patient_service import get_patient_summary
        from app.agents.pipeline import _trial_to_dict
        from app.agents.graph_builder import build

        patient = self.db.query(models.Patient).get(patient_id)
        trial   = self.db.query(models.ClinicalTrial).get(trial_id)

        if patient is None:
            raise ValueError(f"Patient {patient_id} not found")
        if trial is None:
            raise ValueError(f"Trial {trial_id} not found")

        patient_summary = get_patient_summary(patient)
        trial_dict      = _trial_to_dict(trial)

        adj      = AdjacencyList(self.db, patient_id, trial_id)
        node_map = build(adj, patient_summary, trial_dict)

        max_iterations = 15
        for _ in range(max_iterations):
            ready = adj.get_ready()

            if not ready:
                if adj.is_complete():
                    break
                blocked = adj.get_blocked()
                if blocked:
                    return self._build_partial_result(adj, node_map, blocked)
                break

            for node in ready:
                if not include_timeline and node["node_type"] == "timeline":
                    continue
                agent_cls = NODE_TO_AGENT.get(node["node_type"])
                if agent_cls:
                    adj.set_computing(node["id"])
                    agent_cls(adj, patient_summary, trial_dict).compute(node)
                elif node["node_type"] == "data_field":
                    # Data fields are pre-resolved by graph_builder; skip
                    pass
                elif node["node_type"] in ("composite_score", "eligibility_decision"):
                    # These are resolved by their dependency agents' side-effects
                    # composite_score is resolved when all score_dimension nodes resolve
                    # eligibility_decision is resolved after timeline
                    _auto_resolve_aggregator(adj, node, node_map, patient_summary, trial_dict)

        result = self._build_final_result(adj, node_map)
        result["run_id"] = adj.run_id
        return result

    def run_timeline(self, patient_id: int, trial_id: int, run_id: str) -> dict:
        """Run only the CyclePlanningAgent against an existing dep_nodes run."""
        from app import models
        from app.services.patient_service import get_patient_summary
        from app.agents.pipeline import _trial_to_dict
        from sqlalchemy import text

        patient = self.db.query(models.Patient).get(patient_id)
        trial   = self.db.query(models.ClinicalTrial).get(trial_id)
        patient_summary = get_patient_summary(patient)
        trial_dict      = _trial_to_dict(trial)

        adj = AdjacencyList(self.db, patient_id, trial_id)
        adj.run_id = run_id  # reuse the existing run's nodes

        # Find the timeline node that is still ready (not yet computed)
        row = self.db.execute(text("""
            SELECT * FROM dep_nodes
            WHERE node_type = 'timeline'
            AND patient_id = :pid AND trial_id = :tid AND run_id = :run_id
            AND status IN ('ready', 'computing')
            LIMIT 1
        """), {"pid": patient_id, "tid": trial_id, "run_id": run_id}).mappings().first()

        if not row:
            # Already resolved — just return the stored value
            resolved = self.db.execute(text("""
                SELECT value FROM dep_nodes
                WHERE node_type = 'timeline'
                AND patient_id = :pid AND trial_id = :tid AND run_id = :run_id
                AND status = 'resolved'
                LIMIT 1
            """), {"pid": patient_id, "tid": trial_id, "run_id": run_id}).scalar()
            return resolved or {}

        node = dict(row)
        adj.set_computing(node["id"])
        CyclePlanningAgent(adj, patient_summary, trial_dict).compute(node)

        tl = adj.get(node["id"])
        return tl.get("value") or {}

    def _build_final_result(self, adj: AdjacencyList, node_map: dict) -> dict:
        def _val(key: str) -> dict:
            nid = node_map.get(key)
            if nid is None:
                return {}
            try:
                node = adj.get(nid)
                return node.get("value") or {}
            except Exception:
                return {}

        recon    = _val("reconciliation")
        timeline = _val("timeline")
        pattern  = _val("pattern_match")

        # Collect dimension scores
        dim_scores = {}
        for dim in ("diagnosis_match", "exclusion_check", "age_eligibility",
                    "labs_vitals", "social_history"):
            nid = node_map.get(dim)
            if nid:
                try:
                    node = adj.get(nid)
                    dim_scores[dim] = (node.get("value") or {}).get("score")
                except Exception:
                    pass

        final_score    = recon.get("final_score") or timeline.get("final_score")
        final_eligible = recon.get("final_eligible") or timeline.get("final_eligible")

        # Determine action type
        override_risk = pattern.get("override_risk", "low")
        predicted     = pattern.get("predicted_decision", "coordinator_review")
        if final_eligible:
            action_type = "proceed_recruitment"
        elif override_risk == "high":
            action_type = "coordinator_review"
        else:
            action_type = predicted or "coordinator_review"

        return {
            "composite_score":    final_score,
            "is_eligible":        final_eligible,
            "scores": {
                "diagnosis_match": dim_scores.get("diagnosis_match"),
                "exclusion_check": dim_scores.get("exclusion_check"),
                "age_eligibility": dim_scores.get("age_eligibility"),
                "medications":     dim_scores.get("medications"),
                "labs_vitals":     dim_scores.get("labs_vitals"),
                "allergies":       dim_scores.get("allergies"),
                "social_history":  dim_scores.get("social_history"),
            },
            "reasoning":          recon.get("reasoning"),
            "flags":              recon.get("flags", []),
            "data_still_needed":  recon.get("data_still_needed", []),
            "timeline":           timeline.get("timeline"),
            "milestones":         timeline.get("milestones", []),
            "patient_benefit":    timeline.get("patient_benefit"),
            "risk_flags":         timeline.get("risk_flags", []),
            "recruiter_pattern":  pattern.get("pattern"),
            "override_risk":      override_risk,
            "action_type":        action_type,
            "priority":           "high" if final_eligible else "medium",
            "recruiter_message":  recon.get("reasoning"),
            "coordinator_notes":  "; ".join(recon.get("flags", [])) or None,
        }

    def _build_partial_result(self, adj: AdjacencyList, node_map: dict, blocked: list[dict]) -> dict:
        missing_fields = [
            {
                "field": b["label"],
                "reason": (b.get("metadata") or {}).get("block_reason", "Unknown"),
            }
            for b in blocked
            if b["node_type"] == "data_field"
        ]
        return {
            "action_type":        "coordinator_review",
            "priority":           "high",
            "is_eligible":        False,
            "composite_score":    None,
            "reasoning":          "Pipeline blocked: required patient data is missing.",
            "coordinator_notes":  "Missing required fields: " + ", ".join(f["field"] for f in missing_fields),
            "missing_fields":     missing_fields,
            "blocked_node_count": len(blocked),
        }


def _auto_resolve_aggregator(
    adj: AdjacencyList,
    node: dict,
    node_map: dict,
    patient_summary: dict,
    trial_dict: dict,
) -> None:
    """Handle composite_score and eligibility_decision which have no dedicated agent."""
    if node["node_type"] == "composite_score":
        # Read all resolved score_dimension deps and compute weighted composite
        from app.agents.intake_agent import WEIGHTS
        scores = {}
        for dep in adj.get_dependencies(node["id"]):
            if dep["status"] == "resolved":
                scores[dep["label"]] = (dep.get("value") or {}).get("score", 0)
        composite = round(sum(scores.get(k, 0) * w for k, w in WEIGHTS.items()), 1)
        eligible = composite >= 75 and scores.get("exclusion_check", 0) >= 70
        adj.resolve(node["id"], {"composite": composite, "is_eligible": eligible, "scores": scores})

    elif node["node_type"] == "eligibility_decision":
        # Read timeline dep and pass through
        for dep in adj.get_dependencies(node["id"]):
            if dep["status"] == "resolved":
                adj.resolve(node["id"], {
                    "final_eligible": (dep.get("value") or {}).get("final_eligible"),
                    "final_score":    (dep.get("value") or {}).get("final_score"),
                    "source":         dep["node_type"],
                })
                return
        # If no deps resolved, mark as blocked
        adj.block(node["id"], "No resolved timeline dependency")
