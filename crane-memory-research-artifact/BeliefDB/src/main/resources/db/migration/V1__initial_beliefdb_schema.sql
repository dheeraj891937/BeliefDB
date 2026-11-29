CREATE TABLE beliefs (
    id UUID PRIMARY KEY,
    entity_id VARCHAR(160) NOT NULL,
    entity_type VARCHAR(80) NOT NULL,
    relation VARCHAR(160) NOT NULL,
    value TEXT NOT NULL,
    normalized_value VARCHAR(240) NOT NULL,
    confidence DOUBLE PRECISION NOT NULL CHECK (confidence >= 0.0 AND confidence <= 1.0),
    status VARCHAR(40) NOT NULL CHECK (status IN ('ACTIVE', 'ARCHIVED', 'CONFLICTING', 'REJECTED')),
    belief_type VARCHAR(40) NOT NULL CHECK (belief_type IN ('FACT', 'OPINION', 'UNCERTAIN', 'INTENTION', 'HYPOTHETICAL')),
    evidence_summary TEXT,
    conversation_id VARCHAR(160),
    source_statement TEXT NOT NULL,
    revision_count INTEGER NOT NULL DEFAULT 0 CHECK (revision_count >= 0),
    parent_belief_id UUID REFERENCES beliefs(id),
    valid_from TIMESTAMPTZ NOT NULL,
    valid_to TIMESTAMPTZ,
    version BIGINT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT belief_valid_time_order CHECK (valid_to IS NULL OR valid_to >= valid_from)
);

CREATE TABLE belief_evidence (
    id UUID PRIMARY KEY,
    belief_id UUID NOT NULL REFERENCES beliefs(id) ON DELETE CASCADE,
    conversation_id VARCHAR(160),
    statement TEXT NOT NULL,
    polarity VARCHAR(40) NOT NULL CHECK (polarity IN ('SUPPORTS', 'CONTRADICTS')),
    confidence_impact DOUBLE PRECISION NOT NULL CHECK (confidence_impact >= -1.0 AND confidence_impact <= 1.0),
    observed_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE belief_revisions (
    id UUID PRIMARY KEY,
    belief_id UUID NOT NULL REFERENCES beliefs(id) ON DELETE CASCADE,
    previous_belief_id UUID REFERENCES beliefs(id),
    action VARCHAR(60) NOT NULL CHECK (
        action IN (
            'CREATE_NEW',
            'REINFORCE_EXISTING',
            'SUPERSEDE_EXISTING',
            'RECORD_CONTRADICTION',
            'REJECT_CANDIDATE',
            'RESOLVE_CONFLICT'
        )
    ),
    strategy VARCHAR(60) NOT NULL CHECK (strategy IN ('RECENCY', 'CONFIDENCE', 'WEIGHTED', 'MANUAL')),
    previous_confidence DOUBLE PRECISION,
    new_confidence DOUBLE PRECISION NOT NULL CHECK (new_confidence >= 0.0 AND new_confidence <= 1.0),
    reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE belief_conflicts (
    id UUID PRIMARY KEY,
    belief_a_id UUID NOT NULL REFERENCES beliefs(id) ON DELETE CASCADE,
    belief_b_id UUID NOT NULL REFERENCES beliefs(id) ON DELETE CASCADE,
    status VARCHAR(40) NOT NULL CHECK (status IN ('OPEN', 'RESOLVED')),
    reason TEXT NOT NULL,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT no_self_conflict CHECK (belief_a_id <> belief_b_id)
);

CREATE TABLE belief_audit_events (
    id UUID PRIMARY KEY,
    belief_id UUID REFERENCES beliefs(id) ON DELETE SET NULL,
    event_type VARCHAR(80) NOT NULL CHECK (
        event_type IN (
            'BELIEF_CREATED',
            'BELIEF_REINFORCED',
            'BELIEF_SUPERSEDED',
            'CONTRADICTION_RECORDED',
            'CANDIDATE_REJECTED',
            'CONFLICT_RESOLVED'
        )
    ),
    actor VARCHAR(160) NOT NULL,
    summary TEXT NOT NULL,
    metadata_json TEXT,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_beliefs_entity_relation_status
    ON beliefs(entity_id, relation, status);

CREATE INDEX idx_beliefs_entity_updated
    ON beliefs(entity_id, updated_at DESC);

CREATE INDEX idx_beliefs_confidence
    ON beliefs(confidence DESC);

CREATE INDEX idx_beliefs_valid_time
    ON beliefs(valid_from DESC, valid_to);

CREATE INDEX idx_beliefs_conversation
    ON beliefs(conversation_id);

CREATE INDEX idx_belief_evidence_belief_observed
    ON belief_evidence(belief_id, observed_at ASC);

CREATE INDEX idx_belief_evidence_conversation
    ON belief_evidence(conversation_id);

CREATE INDEX idx_belief_revisions_belief_created
    ON belief_revisions(belief_id, created_at ASC);

CREATE INDEX idx_belief_revisions_previous
    ON belief_revisions(previous_belief_id);

CREATE INDEX idx_belief_conflicts_status_created
    ON belief_conflicts(status, created_at DESC);

CREATE INDEX idx_belief_conflicts_a
    ON belief_conflicts(belief_a_id);

CREATE INDEX idx_belief_conflicts_b
    ON belief_conflicts(belief_b_id);

CREATE INDEX idx_belief_audit_events_belief_created
    ON belief_audit_events(belief_id, created_at ASC);

CREATE INDEX idx_belief_audit_events_type_created
    ON belief_audit_events(event_type, created_at DESC);
