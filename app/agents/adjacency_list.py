"""
Adjacency list client — the shared interface all agents use to read
dependencies and write results back into the dep_nodes table.
"""

import json
import uuid
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session


class AdjacencyList:

    def __init__(self, db: Session, patient_id: int, trial_id: int):
        self.db         = db
        self.patient_id = patient_id
        self.trial_id   = trial_id
        self.run_id     = str(uuid.uuid4())
        self._cache:    dict[int, dict] = {}
        self._dirty:    set[int]        = set()

    # ── Node creation ─────────────────────────────────────────────────────

    def add(
        self,
        node_type:    str,
        label:        str,
        dependencies: list[int]   = None,
        optional:     list[bool]  = None,
        metadata:     dict        = None,
    ) -> int:
        node_id = self.db.execute(text("""
            SELECT add_dep_node(
                :node_type, :label, :patient_id, :trial_id,
                :run_id, :deps, :opt, :metadata
            )
        """), {
            "node_type":  node_type,
            "label":      label,
            "patient_id": self.patient_id,
            "trial_id":   self.trial_id,
            "run_id":     self.run_id,
            "deps":       dependencies,
            "opt":        optional,
            "metadata":   json.dumps(metadata or {}),
        }).scalar()
        self.db.commit()
        for dep_id in (dependencies or []):
            self._dirty.add(dep_id)
        return node_id

    # ── Reading ───────────────────────────────────────────────────────────

    def get(self, node_id: int) -> dict:
        if node_id not in self._cache or node_id in self._dirty:
            row = self.db.execute(
                text("SELECT * FROM dep_nodes WHERE id = :id"),
                {"id": node_id}
            ).mappings().one()
            self._cache[node_id] = dict(row)
            self._dirty.discard(node_id)
        return self._cache[node_id]

    def get_dependencies(self, node_id: int) -> list[dict]:
        node = self.get(node_id)
        return [self.get(d) for d in (node["dependencies"] or [])]

    def get_dependents(self, node_id: int) -> list[dict]:
        node = self.get(node_id)
        return [self.get(d) for d in (node["dependents"] or [])]

    def get_ready(self) -> list[dict]:
        rows = self.db.execute(text("""
            SELECT * FROM dep_nodes
            WHERE patient_id = :pid
            AND   trial_id   = :tid
            AND   run_id     = :run_id
            AND   status     = 'ready'
            ORDER BY id
        """), {
            "pid":    self.patient_id,
            "tid":    self.trial_id,
            "run_id": self.run_id,
        }).mappings().all()
        return [dict(r) for r in rows]

    def get_blocked(self) -> list[dict]:
        rows = self.db.execute(text("""
            SELECT * FROM dep_nodes
            WHERE patient_id = :pid
            AND   trial_id   = :tid
            AND   run_id     = :run_id
            AND   status     = 'blocked'
        """), {
            "pid":    self.patient_id,
            "tid":    self.trial_id,
            "run_id": self.run_id,
        }).mappings().all()
        return [dict(r) for r in rows]

    def is_complete(self) -> bool:
        row = self.db.execute(text("""
            SELECT status FROM dep_nodes
            WHERE patient_id = :pid
            AND   trial_id   = :tid
            AND   run_id     = :run_id
            AND   node_type  = 'eligibility_decision'
        """), {
            "pid":    self.patient_id,
            "tid":    self.trial_id,
            "run_id": self.run_id,
        }).scalar()
        return row == "resolved"

    def get_critical_path(self) -> list[dict]:
        rows = self.db.execute(text("""
            WITH RECURSIVE critical AS (
                SELECT id, label, status, dependencies,
                       0 AS depth, label::TEXT AS path, ARRAY[id] AS visited
                FROM dep_nodes
                WHERE node_type = 'eligibility_decision'
                AND   patient_id = :pid AND trial_id = :tid AND run_id = :run_id

                UNION ALL

                SELECT child.id, child.label, child.status, child.dependencies,
                       c.depth + 1,
                       c.path || ' → ' || child.label,
                       c.visited || child.id
                FROM critical c
                JOIN dep_nodes child ON child.id = ANY(c.dependencies)
                WHERE child.status != 'resolved'
                AND NOT child.id = ANY(c.visited)
                AND c.depth < 12
            )
            SELECT id, label, status, depth, path
            FROM critical
            ORDER BY depth DESC
        """), {
            "pid":    self.patient_id,
            "tid":    self.trial_id,
            "run_id": self.run_id,
        }).mappings().all()
        return [dict(r) for r in rows]

    def get_similar_patients(self, embedding: list[float], top_k: int = 5) -> list[dict]:
        rows = self.db.execute(text("""
            SELECT id, label, value, patient_id,
                   1 - (embedding <=> :emb::vector) AS similarity
            FROM dep_nodes
            WHERE node_type  = 'pattern_match'
            AND   status     = 'resolved'
            AND   patient_id != :pid
            ORDER BY embedding <=> :emb::vector
            LIMIT :k
        """), {
            "emb": str(embedding),
            "pid": self.patient_id,
            "k":   top_k,
        }).mappings().all()
        return [dict(r) for r in rows]

    # ── Writing ───────────────────────────────────────────────────────────

    def resolve(self, node_id: int, value: dict, embedding: list[float] = None):
        """Write result and trigger downstream propagation."""
        emb_str = str(embedding) if embedding is not None else None
        self.db.execute(text("""
            UPDATE dep_nodes
            SET status     = 'resolved',
                value      = :value,
                embedding  = :emb::vector,
                updated_at = NOW()
            WHERE id = :id
        """), {
            "id":    node_id,
            "value": json.dumps(value),
            "emb":   emb_str,
        })
        self.db.execute(
            text("SELECT propagate_resolution(:id)"),
            {"id": node_id}
        )
        self.db.commit()
        node = self._cache.get(node_id, {})
        for dep_id in (node.get("dependents") or []):
            self._dirty.add(dep_id)
        self._dirty.add(node_id)

    def block(self, node_id: int, reason: str):
        self.db.execute(text("""
            UPDATE dep_nodes
            SET status   = 'blocked',
                metadata = jsonb_set(COALESCE(metadata,'{}'), '{block_reason}', :r),
                updated_at = NOW()
            WHERE id = :id
        """), {"id": node_id, "r": json.dumps(reason)})
        self.db.execute(
            text("SELECT propagate_resolution(:id)"),
            {"id": node_id}
        )
        self.db.commit()
        self._dirty.add(node_id)

    def set_computing(self, node_id: int):
        self.db.execute(text("""
            UPDATE dep_nodes SET status = 'computing', updated_at = NOW()
            WHERE id = :id
        """), {"id": node_id})
        self.db.commit()
        self._dirty.add(node_id)
