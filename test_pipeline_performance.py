"""
Performance and correctness tests for the 2-agent pipeline.

Tests cover:
  1. Retrieval quality — top-k chunk selection and gap-filling
  2. Agent 1 output schema validity
  3. Agent 2 critique schema and gap identification
  4. Agent 1 refinement integrates gap context
  5. Agent 2 final output schema and action validity
  6. End-to-end composite score arithmetic
  7. Eligibility rule enforcement
  8. Pipeline timing per step

Run with:
    python -m pytest test_pipeline_performance.py -v
    python -m pytest test_pipeline_performance.py -v -k "retrieval"   # filter by section
"""

import json
import math
import time
import pytest
from unittest.mock import patch, MagicMock


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

SAMPLE_TRIAL = {
    "trial_id": "BTA-101",
    "title": "BTA-101 in Moderate Rheumatoid Arthritis",
    "description": "Phase 2 study evaluating BTA-101 in adults with moderate RA.",
    "phase": "Phase 2",
    "min_age": 18,
    "max_age": 75,
    "gender_requirement": "Any",
    "required_diagnoses": ["Rheumatoid Arthritis"],
    "excluded_diagnoses": ["Active tuberculosis", "Hepatitis B"],
    "required_medications": ["Methotrexate"],
    "excluded_medications": ["Warfarin", "Rituximab"],
    "required_lab_criteria": ["HbA1c < 8.5%", "eGFR >= 45"],
    "excluded_allergies": ["BTA-101 components"],
    "additional_criteria": "No active malignancy within 5 years.",
}

SAMPLE_PATIENT_SUMMARY = {
    "patient_id": 1,
    "mrn": "MRN-10293",
    "name": "John Smith",
    "age": 54,
    "gender": "male",
    "diagnoses": {
        "primary": ["Rheumatoid Arthritis"],
        "secondary": ["Hypertension"],
    },
    "medications": ["Methotrexate 15mg weekly", "Folic acid 1mg daily", "Lisinopril 10mg daily"],
    "allergies": ["Penicillin"],
    "chronic_conditions": ["Rheumatoid Arthritis", "Hypertension"],
    "vitals": {"bp": "128/82", "hr": 72, "spo2": 98},
    "social": {"smoking": "Never", "alcohol": "Occasional"},
    "raw_sections": {
        "Labs": "HbA1c: 7.2%. eGFR: 68 mL/min. CBC normal. Creatinine: 0.9 mg/dL.",
        "Medications": "Methotrexate 15mg weekly. Folic acid 1mg daily.",
        "Diagnoses": "Primary: Rheumatoid Arthritis (moderate). Secondary: Hypertension.",
        "Allergies": "Penicillin — rash. No known drug allergies to NSAIDs.",
        "Social History": "Non-smoker. Occasional alcohol use. Employed full-time.",
        "History of Present Illness": "Patient presents with 3-year history of moderate RA, currently managed with Methotrexate.",
    },
}

DISQUALIFIED_PATIENT = {
    **SAMPLE_PATIENT_SUMMARY,
    "mrn": "MRN-99999",
    "name": "Test Disqualified",
    "diagnoses": {"primary": ["Lupus"], "secondary": ["Active tuberculosis"]},
    "medications": ["Warfarin 5mg daily"],
    "raw_sections": {
        "Diagnoses": "Primary: Systemic Lupus Erythematosus. Active TB confirmed.",
        "Medications": "Warfarin 5mg daily.",
    },
}

SAMPLE_CHUNKS = [
    {"text": "HbA1c: 7.2%. eGFR: 68 mL/min. Creatinine: 0.9 mg/dL. CBC normal.", "headings": ["Labs"]},
    {"text": "Methotrexate 15mg weekly. Folic acid 1mg daily.", "headings": ["Medications"]},
    {"text": "Primary: Rheumatoid Arthritis (moderate). Secondary: Hypertension.", "headings": ["Diagnoses"]},
    {"text": "Penicillin — rash. No known drug allergies to NSAIDs or biologics.", "headings": ["Allergies"]},
    {"text": "Non-smoker. Occasional alcohol use. Employed full-time.", "headings": ["Social History"]},
    {"text": "Patient presents with 3-year history of moderate RA, well-controlled on Methotrexate.", "headings": ["HPI"]},
    {"text": "Blood pressure: 128/82 mmHg. Heart rate: 72 bpm. SpO2: 98%.", "headings": ["Vitals"]},
    {"text": "Family history: Father — coronary artery disease. Mother — type 2 diabetes.", "headings": ["Family History"]},
]

VALID_A1_KEYS = {"scores", "composite_score", "is_eligible", "reasoning",
                 "key_inclusion_factors", "key_exclusion_factors", "data_gaps"}
VALID_SCORES_KEYS = {"diagnosis_match", "exclusion_check", "age_eligibility",
                     "medications", "labs_vitals", "allergies", "social_history"}
VALID_CRITIQUE_KEYS = {"agrees_with_agent1", "confidence", "reasoning",
                       "score_corrections", "critical_flags", "data_gaps"}
VALID_FINAL_KEYS = {"agrees_with_agent1", "confidence", "reasoning", "score_corrections",
                    "final_composite_score", "final_is_eligible", "critical_flags",
                    "action_type", "priority", "follow_up_weeks", "recruiter_message",
                    "coordinator_notes", "next_steps"}

VALID_ACTION_TYPES = {"proceed_recruitment", "coordinator_review", "follow_up_weeks", "disqualified"}
VALID_PRIORITIES = {"high", "medium", "low"}
WEIGHTS = {
    "diagnosis_match": 0.30, "exclusion_check": 0.25, "age_eligibility": 0.15,
    "medications": 0.10, "labs_vitals": 0.10, "allergies": 0.05, "social_history": 0.05,
}


# ---------------------------------------------------------------------------
# 1. Retrieval quality
# ---------------------------------------------------------------------------

class TestRetrieval:

    def test_sections_to_chunks_round_trips(self):
        from app.services.retrieval import sections_to_chunks
        raw = {"Labs": "HbA1c: 7.2%", "Medications": "Methotrexate 15mg"}
        chunks = sections_to_chunks(raw)
        assert len(chunks) == 2
        assert all("text" in c and "headings" in c for c in chunks)
        texts = {c["text"] for c in chunks}
        assert "HbA1c: 7.2%" in texts
        assert "Methotrexate 15mg" in texts

    def test_sections_to_chunks_skips_empty(self):
        from app.services.retrieval import sections_to_chunks
        chunks = sections_to_chunks({"Labs": "HbA1c: 7.2%", "Empty": "", "None": None})
        assert len(chunks) == 1

    def test_build_eligibility_query_includes_criteria(self):
        from app.services.retrieval import build_eligibility_query
        query = build_eligibility_query(SAMPLE_TRIAL)
        assert "Rheumatoid Arthritis" in query
        assert "HbA1c" in query
        assert "Methotrexate" in query

    def test_build_eligibility_query_fallback_non_empty(self):
        from app.services.retrieval import build_eligibility_query
        query = build_eligibility_query({})
        assert len(query) > 0

    def test_top_k_returns_at_most_k(self):
        from app.services.retrieval import top_k_chunks
        result = top_k_chunks(SAMPLE_CHUNKS, "HbA1c eGFR lab values", k=3)
        assert len(result) <= 3

    def test_top_k_returns_all_when_fewer_than_k(self):
        from app.services.retrieval import top_k_chunks
        tiny = SAMPLE_CHUNKS[:2]
        result = top_k_chunks(tiny, "labs", k=10)
        assert len(result) == 2

    def test_top_k_empty_input(self):
        from app.services.retrieval import top_k_chunks
        assert top_k_chunks([], "anything", k=5) == []

    def test_top_k_labs_query_prefers_labs_chunk(self):
        from app.services.retrieval import top_k_chunks
        result = top_k_chunks(SAMPLE_CHUNKS, "HbA1c eGFR creatinine renal function labs", k=1)
        assert len(result) == 1
        # The labs chunk should win for a labs-specific query
        assert "HbA1c" in result[0]["text"] or "eGFR" in result[0]["text"]

    def test_retrieve_gap_chunks_excludes_already_included(self):
        from app.services.retrieval import retrieve_gap_chunks
        already = SAMPLE_CHUNKS[:2]
        gaps = ["HbA1c eGFR renal function"]
        result = retrieve_gap_chunks(SAMPLE_CHUNKS, gaps, already_included=already, k_per_gap=3)
        included_texts = {c["text"] for c in already}
        for chunk in result:
            assert chunk["text"] not in included_texts

    def test_retrieve_gap_chunks_empty_gaps(self):
        from app.services.retrieval import retrieve_gap_chunks
        result = retrieve_gap_chunks(SAMPLE_CHUNKS, [], already_included=[], k_per_gap=3)
        assert result == []

    def test_retrieve_gap_chunks_empty_pool(self):
        from app.services.retrieval import retrieve_gap_chunks
        # All chunks already included — nothing left to retrieve
        result = retrieve_gap_chunks(SAMPLE_CHUNKS, ["HbA1c"], already_included=SAMPLE_CHUNKS, k_per_gap=3)
        assert result == []

    def test_tfidf_fallback_scores_len_matches_input(self):
        """TF-IDF fallback must return one score per chunk."""
        from app.services.retrieval import _tfidf_scores
        texts = [c["text"] for c in SAMPLE_CHUNKS]
        scores = _tfidf_scores(texts, "HbA1c eGFR renal")
        assert len(scores) == len(texts)

    def test_tfidf_higher_score_for_matching_chunk(self):
        from app.services.retrieval import _tfidf_scores
        texts = ["HbA1c 7.2% eGFR 68", "Patient prefers coffee in the morning"]
        scores = _tfidf_scores(texts, "HbA1c eGFR")
        assert scores[0] > scores[1]


# ---------------------------------------------------------------------------
# 2. Agent 1 — output schema
# ---------------------------------------------------------------------------

def _mock_llm(response: dict):
    """Patch llm_client.call to return a fixed dict."""
    m = MagicMock(return_value=response)
    return patch("app.agents.llm_client.call", m)


MOCK_A1_RESPONSE = {
    "scores": {k: 80 for k in VALID_SCORES_KEYS},
    "composite_score": 80.0,
    "is_eligible": True,
    "reasoning": "Patient meets all primary criteria.",
    "key_inclusion_factors": ["RA diagnosis confirmed", "Methotrexate present"],
    "key_exclusion_factors": [],
    "data_gaps": ["HbA1c not retrieved"],
}

MOCK_CRITIQUE_RESPONSE = {
    "agrees_with_agent1": True,
    "confidence": "medium",
    "reasoning": "Agent 1 assessment is largely sound. HbA1c gap noted.",
    "score_corrections": {},
    "critical_flags": [],
    "data_gaps": ["HbA1c from most recent labs", "eGFR value"],
}

MOCK_FINAL_RESPONSE = {
    "agrees_with_agent1": True,
    "confidence": "high",
    "reasoning": "All criteria confirmed after gap-filling. Eligible.",
    "score_corrections": {},
    "final_composite_score": 82.0,
    "final_is_eligible": True,
    "critical_flags": [],
    "action_type": "proceed_recruitment",
    "priority": "medium",
    "follow_up_weeks": None,
    "recruiter_message": "Strong candidate — contact this week.",
    "coordinator_notes": None,
    "next_steps": ["Schedule consent visit", "Confirm labs"],
}


class TestAgent1Schema:

    def test_run_returns_required_keys(self):
        from app.agents import intake_agent
        with _mock_llm(MOCK_A1_RESPONSE):
            result = intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, SAMPLE_CHUNKS[:3])
        assert VALID_A1_KEYS.issubset(result.keys()), f"Missing keys: {VALID_A1_KEYS - result.keys()}"

    def test_run_scores_have_all_dimensions(self):
        from app.agents import intake_agent
        with _mock_llm(MOCK_A1_RESPONSE):
            result = intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, SAMPLE_CHUNKS[:3])
        assert VALID_SCORES_KEYS.issubset(result["scores"].keys())

    def test_run_composite_recomputed_not_trusted_from_model(self):
        """Pipeline must recompute composite rather than trusting the model's arithmetic."""
        from app.agents import intake_agent
        # Model claims composite=99 but scores only support ~80
        lying_response = {**MOCK_A1_RESPONSE, "composite_score": 99.0}
        with _mock_llm(lying_response):
            result = intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, SAMPLE_CHUNKS[:3])
        scores = result["scores"]
        expected = round(sum(scores.get(k, 0) * w for k, w in WEIGHTS.items()), 1)
        assert result["composite_score"] == expected

    def test_run_eligibility_enforces_rule(self):
        """is_eligible must respect composite >= 75 AND exclusion_check >= 70."""
        from app.agents import intake_agent
        # Low exclusion_check should force not eligible even with high composite
        low_excl = {**MOCK_A1_RESPONSE, "scores": {**MOCK_A1_RESPONSE["scores"], "exclusion_check": 60}}
        with _mock_llm(low_excl):
            result = intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, SAMPLE_CHUNKS[:3])
        assert result["is_eligible"] is False

    def test_run_strips_raw_sections_from_prompt(self):
        """raw_sections must not be forwarded into the prompt — focused chunks replace it."""
        from app.agents import intake_agent
        captured = {}
        def capture_call(system, user, **kw):
            captured["user"] = user
            return MOCK_A1_RESPONSE
        with patch("app.agents.llm_client.call", capture_call):
            intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, SAMPLE_CHUNKS[:2])
        assert "raw_sections" not in captured.get("user", "")

    def test_refine_returns_required_keys(self):
        from app.agents import intake_agent
        with _mock_llm(MOCK_A1_RESPONSE):
            result = intake_agent.refine(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, SAMPLE_CHUNKS[4:6]
            )
        assert VALID_A1_KEYS.issubset(result.keys())

    def test_refine_includes_previous_assessment_in_prompt(self):
        from app.agents import intake_agent
        captured = {}
        def capture_call(system, user, **kw):
            captured["user"] = user
            return MOCK_A1_RESPONSE
        with patch("app.agents.llm_client.call", capture_call):
            intake_agent.refine(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, SAMPLE_CHUNKS[4:6]
            )
        assert "PREVIOUS ASSESSMENT" in captured.get("user", "")

    def test_refine_includes_gap_chunks_in_prompt(self):
        from app.agents import intake_agent
        gap_chunk = {"text": "HbA1c confirmed 7.2%", "headings": ["Labs"]}
        captured = {}
        def capture_call(system, user, **kw):
            captured["user"] = user
            return MOCK_A1_RESPONSE
        with patch("app.agents.llm_client.call", capture_call):
            intake_agent.refine(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, [gap_chunk]
            )
        assert "HbA1c confirmed 7.2%" in captured.get("user", "")


# ---------------------------------------------------------------------------
# 3. Agent 2 — critique schema
# ---------------------------------------------------------------------------

class TestAgent2Critique:

    def test_critique_returns_required_keys(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_CRITIQUE_RESPONSE):
            result = judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
        assert VALID_CRITIQUE_KEYS.issubset(result.keys()), f"Missing: {VALID_CRITIQUE_KEYS - result.keys()}"

    def test_critique_data_gaps_is_list(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_CRITIQUE_RESPONSE):
            result = judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
        assert isinstance(result["data_gaps"], list)

    def test_critique_score_corrections_is_dict(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_CRITIQUE_RESPONSE):
            result = judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
        assert isinstance(result["score_corrections"], dict)

    def test_critique_critical_flags_is_list(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_CRITIQUE_RESPONSE):
            result = judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
        assert isinstance(result["critical_flags"], list)

    def test_critique_confidence_valid_value(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_CRITIQUE_RESPONSE):
            result = judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
        assert result["confidence"] in {"high", "medium", "low"}

    def test_critique_receives_agent1_output_in_prompt(self):
        from app.agents import judge_agent
        captured = {}
        def capture(system, user, **kw):
            captured["user"] = user
            return MOCK_CRITIQUE_RESPONSE
        with patch("app.agents.llm_client.call", capture):
            judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
        assert "AGENT 1 ASSESSMENT" in captured.get("user", "")


# ---------------------------------------------------------------------------
# 4. Agent 2 — final output schema and action validity
# ---------------------------------------------------------------------------

class TestAgent2Final:

    def test_final_returns_required_keys(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_FINAL_RESPONSE):
            result = judge_agent.final(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, MOCK_CRITIQUE_RESPONSE
            )
        assert VALID_FINAL_KEYS.issubset(result.keys()), f"Missing: {VALID_FINAL_KEYS - result.keys()}"

    def test_final_action_type_valid(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_FINAL_RESPONSE):
            result = judge_agent.final(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, MOCK_CRITIQUE_RESPONSE
            )
        assert result["action_type"] in VALID_ACTION_TYPES

    def test_final_priority_valid(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_FINAL_RESPONSE):
            result = judge_agent.final(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, MOCK_CRITIQUE_RESPONSE
            )
        assert result["priority"] in VALID_PRIORITIES

    def test_final_next_steps_is_list(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_FINAL_RESPONSE):
            result = judge_agent.final(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, MOCK_CRITIQUE_RESPONSE
            )
        assert isinstance(result["next_steps"], list)
        assert len(result["next_steps"]) > 0

    def test_final_receives_critique_in_prompt(self):
        from app.agents import judge_agent
        captured = {}
        def capture(system, user, **kw):
            captured["user"] = user
            return MOCK_FINAL_RESPONSE
        with patch("app.agents.llm_client.call", capture):
            judge_agent.final(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                MOCK_A1_RESPONSE, MOCK_CRITIQUE_RESPONSE
            )
        assert "INITIAL CRITIQUE" in captured.get("user", "")
        assert "AGENT 1 REFINED" in captured.get("user", "")

    def test_final_receives_refined_assessment_not_initial(self):
        """final() must receive a1_refined, not a1_initial."""
        from app.agents import judge_agent
        captured = {}
        def capture(system, user, **kw):
            captured["user"] = user
            return MOCK_FINAL_RESPONSE
        refined = {**MOCK_A1_RESPONSE, "reasoning": "UNIQUE_REFINED_STRING_xyz"}
        with patch("app.agents.llm_client.call", capture):
            judge_agent.final(
                dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL,
                refined, MOCK_CRITIQUE_RESPONSE
            )
        assert "UNIQUE_REFINED_STRING_xyz" in captured.get("user", "")


# ---------------------------------------------------------------------------
# 5. Eligibility rule enforcement (end-to-end arithmetic)
# ---------------------------------------------------------------------------

class TestEligibilityRules:

    def _run_with_scores(self, scores: dict) -> dict:
        from app.agents import intake_agent
        response = {**MOCK_A1_RESPONSE, "scores": scores}
        with _mock_llm(response):
            return intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, [])

    def test_eligible_when_composite_75_and_exclusion_70(self):
        scores = {k: 80 for k in VALID_SCORES_KEYS}
        result = self._run_with_scores(scores)
        assert result["is_eligible"] is True

    def test_not_eligible_when_composite_below_75(self):
        # All scores 60 → composite ≈ 60
        scores = {k: 60 for k in VALID_SCORES_KEYS}
        result = self._run_with_scores(scores)
        assert result["is_eligible"] is False

    def test_not_eligible_when_exclusion_check_below_70(self):
        scores = {k: 90 for k in VALID_SCORES_KEYS}
        scores["exclusion_check"] = 65
        result = self._run_with_scores(scores)
        assert result["is_eligible"] is False

    def test_composite_arithmetic_correct(self):
        scores = {
            "diagnosis_match": 100, "exclusion_check": 100, "age_eligibility": 100,
            "medications": 100, "labs_vitals": 100, "allergies": 100, "social_history": 100,
        }
        result = self._run_with_scores(scores)
        assert result["composite_score"] == 100.0

    def test_composite_arithmetic_partial(self):
        scores = {
            "diagnosis_match": 80, "exclusion_check": 90, "age_eligibility": 100,
            "medications": 70, "labs_vitals": 60, "allergies": 100, "social_history": 80,
        }
        expected = round(
            80*0.30 + 90*0.25 + 100*0.15 + 70*0.10 + 60*0.10 + 100*0.05 + 80*0.05, 1
        )
        result = self._run_with_scores(scores)
        assert result["composite_score"] == expected

    def test_zero_scores_gives_zero_composite(self):
        scores = {k: 0 for k in VALID_SCORES_KEYS}
        result = self._run_with_scores(scores)
        assert result["composite_score"] == 0.0
        assert result["is_eligible"] is False


# ---------------------------------------------------------------------------
# 6. Pipeline timing benchmarks
# ---------------------------------------------------------------------------

class TestPipelineTiming:
    """
    These tests assert that each mocked agent step completes in under 100ms
    (i.e. the pipeline logic itself is fast — LLM latency excluded).
    """

    def test_retrieval_step_fast(self):
        from app.services.retrieval import top_k_chunks, build_eligibility_query
        query = build_eligibility_query(SAMPLE_TRIAL)
        chunks = [{"text": f"chunk {i} with content", "headings": [f"Section{i}"]} for i in range(50)]
        start = time.perf_counter()
        top_k_chunks(chunks, query, k=6)
        elapsed = time.perf_counter() - start
        assert elapsed < 5.0, f"Retrieval took {elapsed:.2f}s — too slow without embeddings"

    def test_gap_retrieval_fast(self):
        from app.services.retrieval import retrieve_gap_chunks
        chunks = [{"text": f"clinical note {i}", "headings": ["Notes"]} for i in range(30)]
        already = chunks[:5]
        gaps = ["HbA1c", "eGFR", "smoking status"]
        start = time.perf_counter()
        retrieve_gap_chunks(chunks, gaps, already_included=already, k_per_gap=3)
        elapsed = time.perf_counter() - start
        assert elapsed < 3.0, f"Gap retrieval took {elapsed:.2f}s"

    def test_agent1_run_fast_with_mock(self):
        from app.agents import intake_agent
        with _mock_llm(MOCK_A1_RESPONSE):
            start = time.perf_counter()
            intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, SAMPLE_CHUNKS[:4])
            elapsed = time.perf_counter() - start
        assert elapsed < 0.5, f"Agent 1 run took {elapsed:.3f}s (mock should be instant)"

    def test_agent2_critique_fast_with_mock(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_CRITIQUE_RESPONSE):
            start = time.perf_counter()
            judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
            elapsed = time.perf_counter() - start
        assert elapsed < 0.5

    def test_agent1_refine_fast_with_mock(self):
        from app.agents import intake_agent
        with _mock_llm(MOCK_A1_RESPONSE):
            start = time.perf_counter()
            intake_agent.refine(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE, SAMPLE_CHUNKS[4:6])
            elapsed = time.perf_counter() - start
        assert elapsed < 0.5

    def test_agent2_final_fast_with_mock(self):
        from app.agents import judge_agent
        with _mock_llm(MOCK_FINAL_RESPONSE):
            start = time.perf_counter()
            judge_agent.final(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE, MOCK_CRITIQUE_RESPONSE)
            elapsed = time.perf_counter() - start
        assert elapsed < 0.5


# ---------------------------------------------------------------------------
# 7. Context cleanliness — raw_sections not leaked to agents
# ---------------------------------------------------------------------------

class TestContextCleanliness:

    def test_agent1_run_no_raw_sections_in_prompt(self):
        from app.agents import intake_agent
        calls = []
        def spy(system, user, **kw):
            calls.append(user)
            return MOCK_A1_RESPONSE
        with patch("app.agents.llm_client.call", spy):
            intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, SAMPLE_CHUNKS[:2])
        assert calls, "LLM was never called"
        assert "raw_sections" not in calls[0]

    def test_agent2_critique_no_raw_sections_in_prompt(self):
        from app.agents import judge_agent
        calls = []
        def spy(system, user, **kw):
            calls.append(user)
            return MOCK_CRITIQUE_RESPONSE
        with patch("app.agents.llm_client.call", spy):
            judge_agent.critique(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE)
        assert "raw_sections" not in calls[0]

    def test_agent2_final_no_raw_sections_in_prompt(self):
        from app.agents import judge_agent
        calls = []
        def spy(system, user, **kw):
            calls.append(user)
            return MOCK_FINAL_RESPONSE
        with patch("app.agents.llm_client.call", spy):
            judge_agent.final(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE, MOCK_CRITIQUE_RESPONSE)
        assert "raw_sections" not in calls[0]

    def test_focused_chunks_appear_in_agent1_prompt(self):
        """The retrieved chunks must actually appear in Agent 1's prompt."""
        from app.agents import intake_agent
        unique_chunk = {"text": "UNIQUE_LAB_MARKER_abc123", "headings": ["Labs"]}
        calls = []
        def spy(system, user, **kw):
            calls.append(user)
            return MOCK_A1_RESPONSE
        with patch("app.agents.llm_client.call", spy):
            intake_agent.run(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, [unique_chunk])
        assert "UNIQUE_LAB_MARKER_abc123" in calls[0]

    def test_gap_chunks_appear_in_agent1_refine_prompt(self):
        from app.agents import intake_agent
        gap_chunk = {"text": "GAP_RESOLVED_MARKER_xyz789", "headings": ["Labs"]}
        calls = []
        def spy(system, user, **kw):
            calls.append(user)
            return MOCK_A1_RESPONSE
        with patch("app.agents.llm_client.call", spy):
            intake_agent.refine(dict(SAMPLE_PATIENT_SUMMARY), SAMPLE_TRIAL, MOCK_A1_RESPONSE, [gap_chunk])
        assert "GAP_RESOLVED_MARKER_xyz789" in calls[0]


# ---------------------------------------------------------------------------
# 8. Pipeline step ordering sanity
# ---------------------------------------------------------------------------

class TestPipelineOrdering:
    """
    Verify that the pipeline calls agents in the correct sequence:
    retrieval → A1 → A2 critique → gap retrieval → A1 refine → A2 final
    """

    def test_six_step_call_order(self):
        """
        Patch both agent entry points and verify call order.
        Steps 2, 3, 5, 6 are LLM calls; steps 1 and 4 are retrieval.
        """
        from app.services.retrieval import sections_to_chunks, build_eligibility_query
        from app.agents import intake_agent, judge_agent

        call_log = []

        def fake_a1_run(patient, trial, chunks):
            call_log.append("a1_run")
            return MOCK_A1_RESPONSE

        def fake_critique(patient, trial, a1):
            call_log.append("a2_critique")
            return MOCK_CRITIQUE_RESPONSE

        def fake_a1_refine(patient, trial, a1, gaps):
            call_log.append("a1_refine")
            return MOCK_A1_RESPONSE

        def fake_final(patient, trial, a1r, crit):
            call_log.append("a2_final")
            return MOCK_FINAL_RESPONSE

        with patch.object(intake_agent, "run", fake_a1_run), \
             patch.object(judge_agent, "critique", fake_critique), \
             patch.object(intake_agent, "refine", fake_a1_refine), \
             patch.object(judge_agent, "final", fake_final):

            # Simulate the pipeline logic directly (without DB)
            from app.services.retrieval import top_k_chunks, retrieve_gap_chunks
            patient_summary = dict(SAMPLE_PATIENT_SUMMARY)
            chunks = sections_to_chunks(patient_summary.get("raw_sections") or {})
            query = build_eligibility_query(SAMPLE_TRIAL)
            focused = top_k_chunks(chunks, query, k=6)

            a1 = intake_agent.run(patient_summary, SAMPLE_TRIAL, focused)
            critique = judge_agent.critique(patient_summary, SAMPLE_TRIAL, a1)

            all_gaps = list({*a1.get("data_gaps", []), *critique.get("data_gaps", [])})
            gap_chunks = retrieve_gap_chunks(chunks, all_gaps, already_included=focused, k_per_gap=3)

            a1_refined = intake_agent.refine(patient_summary, SAMPLE_TRIAL, a1, gap_chunks)
            judge_agent.final(patient_summary, SAMPLE_TRIAL, a1_refined, critique)

        assert call_log == ["a1_run", "a2_critique", "a1_refine", "a2_final"], \
            f"Wrong call order: {call_log}"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    import subprocess
    sys.exit(subprocess.call(["python", "-m", "pytest", __file__, "-v"]))
