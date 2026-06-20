CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE dep_nodes (
    id              SERIAL PRIMARY KEY,
    node_type       VARCHAR(50) NOT NULL,
    label           VARCHAR(255),
    status          VARCHAR(20) DEFAULT 'pending'
                    CHECK (status IN ('pending','ready','computing','resolved','blocked')),
    value           JSONB,
    dependencies    INT[] DEFAULT '{}',
    dependents      INT[] DEFAULT '{}',
    is_optional     BOOLEAN[] DEFAULT '{}',
    metadata        JSONB,
    ref_id          INT,
    patient_id      INT REFERENCES patients(id) ON DELETE CASCADE,
    trial_id        INT REFERENCES clinical_trials(id) ON DELETE CASCADE,
    run_id          UUID,
    embedding       vector(1536),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_dep_nodes_dependencies ON dep_nodes USING GIN(dependencies);
CREATE INDEX idx_dep_nodes_dependents   ON dep_nodes USING GIN(dependents);
CREATE INDEX idx_dep_nodes_status       ON dep_nodes(status, patient_id);
CREATE INDEX idx_dep_nodes_embedding    ON dep_nodes USING ivfflat(embedding vector_cosine_ops);

CREATE OR REPLACE FUNCTION add_dep_node(
    p_node_type  VARCHAR,
    p_label      VARCHAR,
    p_patient_id INT,
    p_trial_id   INT,
    p_run_id     UUID,
    p_deps       INT[],
    p_optional   BOOLEAN[],
    p_metadata   JSONB
) RETURNS INT AS $$
DECLARE
    new_id INT;
    dep_id INT;
    i      INT;
BEGIN
    INSERT INTO dep_nodes (node_type, label, patient_id, trial_id, run_id,
                           dependencies, is_optional, metadata, ref_id)
    VALUES (p_node_type, p_label, p_patient_id, p_trial_id, p_run_id,
            COALESCE(p_deps, '{}'), COALESCE(p_optional, '{}'),
            p_metadata, p_patient_id)
    RETURNING id INTO new_id;

    -- Register as dependent on each dependency
    IF p_deps IS NOT NULL THEN
        FOR i IN 1..array_length(p_deps, 1) LOOP
            dep_id := p_deps[i];
            UPDATE dep_nodes
            SET dependents = array_append(dependents, new_id)
            WHERE id = dep_id;
        END LOOP;
    END IF;

    -- If node has no required dependencies, it starts ready
    IF p_deps IS NULL OR array_length(p_deps, 1) = 0 THEN
        UPDATE dep_nodes SET status = 'ready' WHERE id = new_id;
    END IF;

    RETURN new_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION propagate_resolution(resolved_id INT)
RETURNS void AS $$
DECLARE
    dep_ids         INT[];
    dependent_id    INT;
    all_resolved    BOOLEAN;
    any_hard_block  BOOLEAN;
    opt_flags       BOOLEAN[];
    dep_list        INT[];
    i               INT;
BEGIN
    SELECT dependents INTO dep_ids FROM dep_nodes WHERE id = resolved_id;
    IF dep_ids IS NULL THEN RETURN; END IF;

    FOREACH dependent_id IN ARRAY dep_ids LOOP
        SELECT dependencies, is_optional
        INTO dep_list, opt_flags
        FROM dep_nodes WHERE id = dependent_id;

        all_resolved   := TRUE;
        any_hard_block := FALSE;

        FOR i IN 1..COALESCE(array_length(dep_list, 1), 0) LOOP
            DECLARE dep_status VARCHAR(20);
            BEGIN
                SELECT status INTO dep_status
                FROM dep_nodes WHERE id = dep_list[i];

                IF dep_status = 'blocked' AND NOT COALESCE(opt_flags[i], FALSE) THEN
                    any_hard_block := TRUE;
                ELSIF dep_status != 'resolved' AND NOT COALESCE(opt_flags[i], FALSE) THEN
                    all_resolved := FALSE;
                END IF;
            END;
        END LOOP;

        IF any_hard_block THEN
            UPDATE dep_nodes SET status = 'blocked', updated_at = NOW()
            WHERE id = dependent_id AND status NOT IN ('resolved', 'blocked');
        ELSIF all_resolved THEN
            UPDATE dep_nodes SET status = 'ready', updated_at = NOW()
            WHERE id = dependent_id AND status = 'pending';
        END IF;
    END LOOP;
END;
$$ LANGUAGE plpgsql;
