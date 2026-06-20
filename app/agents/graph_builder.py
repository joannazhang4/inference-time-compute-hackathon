"""
Graph builder — constructs the dependency DAG for one patient × trial run.
Returns a node_map dict keyed by label so agents can look up node IDs.
"""

from app.agents.adjacency_list import AdjacencyList


def build(adj: AdjacencyList, patient_summary: dict, trial: dict) -> dict:
    """
    Build the full adjacency list for one eligibility run.
    Returns {label: node_id} for every created node.
    """
    node_map: dict[str, int] = {}

    # ── 1. Leaf data field nodes ──────────────────────────────────────────
    # Each field is created, then immediately resolved (if data exists) or blocked.

    def _data_node(field: str, value, critical: bool = False) -> int:
        nid = adj.add(
            node_type="data_field",
            label=field,
            dependencies=[],
            metadata={"field": field},
        )
        if value is not None and value != [] and value != {}:
            adj.resolve(nid, {"value": value})
        elif critical:
            adj.block(nid, f"Required field '{field}' is missing from patient record")
        else:
            # Non-critical missing fields resolve with null so dependents can proceed
            adj.resolve(nid, {"value": None, "missing": True})
        return nid

    diagnoses     = patient_summary.get("diagnoses", {})
    vitals        = patient_summary.get("vitals", {})
    social        = patient_summary.get("social", {})
    labs          = patient_summary.get("labs", {})  # may be absent — handled gracefully

    primary_diag  = diagnoses.get("primary") or []
    secondary_diag = diagnoses.get("secondary") or []
    medications   = patient_summary.get("medications") or []
    allergies     = patient_summary.get("allergies") or []

    # HbA1c / eGFR come from raw labs list if present; fall back to None
    def _find_lab(name_fragment: str):
        for lab in (patient_summary.get("labs") or []):
            if isinstance(lab, dict) and name_fragment.lower() in lab.get("test_name", "").lower():
                return lab.get("value")
        return None

    hba1c  = _find_lab("hba1c") or _find_lab("hemoglobin a1c")
    egfr   = _find_lab("egfr") or _find_lab("glomerular")
    bp     = vitals.get("bp")
    smoking = social.get("smoking")
    # Compliance history — derive from medications list length as a proxy if not explicit
    compliance = patient_summary.get("compliance_history") or (
        "documented" if medications else None
    )

    node_map["age"]                  = _data_node("age",                  patient_summary.get("age"), critical=True)
    node_map["primary_diagnosis"]    = _data_node("primary_diagnosis",    primary_diag or None, critical=True)
    node_map["secondary_diagnoses"]  = _data_node("secondary_diagnoses",  secondary_diag or None)
    node_map["medications"]          = _data_node("medications",          medications or None)
    node_map["allergies"]            = _data_node("allergies",            allergies or None)
    node_map["hba1c"]                = _data_node("hba1c",                hba1c)
    node_map["egfr"]                 = _data_node("egfr",                 egfr)
    node_map["blood_pressure"]       = _data_node("blood_pressure",       bp)
    node_map["smoking_status"]       = _data_node("smoking_status",       smoking)
    node_map["compliance_history"]   = _data_node("compliance_history",   compliance)

    # ── 2. Score dimension nodes ──────────────────────────────────────────

    node_map["diagnosis_match"] = adj.add(
        node_type="score_dimension",
        label="diagnosis_match",
        dependencies=[node_map["primary_diagnosis"], node_map["secondary_diagnoses"]],
    )
    node_map["exclusion_check"] = adj.add(
        node_type="score_dimension",
        label="exclusion_check",
        dependencies=[node_map["medications"], node_map["allergies"], node_map["primary_diagnosis"]],
    )
    node_map["age_eligibility"] = adj.add(
        node_type="score_dimension",
        label="age_eligibility",
        dependencies=[node_map["age"]],
    )
    node_map["labs_vitals"] = adj.add(
        node_type="score_dimension",
        label="labs_vitals",
        dependencies=[node_map["hba1c"], node_map["egfr"], node_map["blood_pressure"]],
    )
    node_map["social_history"] = adj.add(
        node_type="score_dimension",
        label="social_history",
        dependencies=[node_map["smoking_status"], node_map["compliance_history"]],
    )

    # ── 3. Composite score ────────────────────────────────────────────────

    score_dim_ids = [
        node_map["diagnosis_match"],
        node_map["exclusion_check"],
        node_map["age_eligibility"],
        node_map["labs_vitals"],
        node_map["social_history"],
    ]
    node_map["composite_score"] = adj.add(
        node_type="composite_score",
        label="composite_score",
        dependencies=score_dim_ids,
    )

    # ── 4. Blind score (no dependency on scored dimensions) ───────────────

    node_map["blind_score"] = adj.add(
        node_type="blind_score",
        label="blind_score",
        dependencies=[
            node_map["primary_diagnosis"],
            node_map["medications"],
            node_map["allergies"],
            node_map["age"],
        ],
    )

    # ── 5. Reconciliation ────────────────────────────────────────────────

    node_map["reconciliation"] = adj.add(
        node_type="reconciliation",
        label="reconciliation",
        dependencies=[node_map["composite_score"], node_map["blind_score"]],
    )

    # ── 6. Pattern match (optional, no hard deps — starts ready) ─────────

    node_map["pattern_match"] = adj.add(
        node_type="pattern_match",
        label="pattern_match",
        dependencies=[],
        optional=[],
    )

    # ── 7. Gap resolution (depends on any blocked data fields) ───────────

    blocked_data_ids = [
        nid for key, nid in node_map.items()
        if key in (
            "age", "primary_diagnosis", "secondary_diagnoses",
            "medications", "allergies", "hba1c", "egfr",
            "blood_pressure", "smoking_status", "compliance_history",
        )
        and _node_is_blocked(adj, nid)
    ]

    node_map["gap_resolution"] = adj.add(
        node_type="gap_resolution",
        label="gap_resolution",
        dependencies=blocked_data_ids if blocked_data_ids else [],
    )

    # ── 8. Timeline ──────────────────────────────────────────────────────

    node_map["timeline"] = adj.add(
        node_type="timeline",
        label="timeline",
        dependencies=[node_map["reconciliation"], node_map["pattern_match"]],
        optional=[False, True],
    )

    # ── 9. Root eligibility decision ─────────────────────────────────────

    node_map["eligibility_decision"] = adj.add(
        node_type="eligibility_decision",
        label="eligibility_decision",
        dependencies=[node_map["timeline"]],
    )

    return node_map


def _node_is_blocked(adj: AdjacencyList, node_id: int) -> bool:
    try:
        node = adj.get(node_id)
        return node.get("status") == "blocked"
    except Exception:
        return False
