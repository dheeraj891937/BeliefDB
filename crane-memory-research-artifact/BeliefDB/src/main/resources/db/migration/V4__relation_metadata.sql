-- Relation exclusivity/pairing moves from a hardcoded Java Set into data, so
-- new relations (invented dynamically by an external caller's belief parser)
-- can declare their own semantics without a redeploy. Seeded with the
-- previously-hardcoded relations so HeuristicBeliefParser's existing
-- behavior is unchanged, plus a couple of sensible PDDL-style defaults.

CREATE TABLE relation_metadata (
    relation VARCHAR(160) PRIMARY KEY,
    exclusive BOOLEAN NOT NULL DEFAULT false,
    paired_relation VARCHAR(160),
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_relation_metadata_paired_relation
    ON relation_metadata(paired_relation);

INSERT INTO relation_metadata (relation, exclusive, paired_relation, created_at, updated_at) VALUES
    ('lives_in', true, NULL, now(), now()),
    ('works_at', true, NULL, now(), now()),
    ('preferred_topic', true, 'disliked_topic', now(), now()),
    ('disliked_topic', true, 'preferred_topic', now(), now()),
    ('location', true, NULL, now(), now());
