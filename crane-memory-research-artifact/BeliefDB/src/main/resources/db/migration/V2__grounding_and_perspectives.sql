-- Two-perspective belief ledger + divergence-aware grounding.
-- AGENT_WORLD: what the agent believes about the world/task.
-- HUMAN_MODEL: what the agent believes the human collaborator believes.

ALTER TABLE beliefs
    ADD COLUMN perspective VARCHAR(40) NOT NULL DEFAULT 'AGENT_WORLD'
        CHECK (perspective IN ('AGENT_WORLD', 'HUMAN_MODEL'));

ALTER TABLE beliefs
    ADD COLUMN grounded_at TIMESTAMPTZ;

CREATE INDEX idx_beliefs_entity_perspective_status
    ON beliefs(entity_id, perspective, status);

-- Allow grounding-related audit event types.
ALTER TABLE belief_audit_events
    DROP CONSTRAINT belief_audit_events_event_type_check;

ALTER TABLE belief_audit_events
    ADD CONSTRAINT belief_audit_events_event_type_check CHECK (
        event_type IN (
            'BELIEF_CREATED',
            'BELIEF_REINFORCED',
            'BELIEF_SUPERSEDED',
            'CONTRADICTION_RECORDED',
            'CANDIDATE_REJECTED',
            'CONFLICT_RESOLVED',
            'DIVERGENCE_DETECTED',
            'GROUNDING_ACT_PLANNED',
            'GROUNDING_OUTCOME_RECORDED',
            'BELIEF_GROUNDED'
        )
    );

CREATE TABLE belief_divergences (
    id UUID PRIMARY KEY,
    entity_id VARCHAR(160) NOT NULL,
    relation VARCHAR(160) NOT NULL,
    divergence_type VARCHAR(40) NOT NULL CHECK (
        divergence_type IN ('CONTRADICTORY', 'UNGROUNDED', 'STALE_GROUNDING')
    ),
    agent_belief_id UUID NOT NULL REFERENCES beliefs(id) ON DELETE CASCADE,
    human_belief_id UUID REFERENCES beliefs(id) ON DELETE CASCADE,
    severity DOUBLE PRECISION NOT NULL CHECK (severity >= 0.0 AND severity <= 1.0),
    expected_cost DOUBLE PRECISION NOT NULL CHECK (expected_cost >= 0.0 AND expected_cost <= 1.0),
    status VARCHAR(40) NOT NULL CHECK (
        status IN ('OPEN', 'REPAIR_PLANNED', 'REPAIRED', 'DISMISSED', 'OBSOLETE')
    ),
    reason TEXT NOT NULL,
    detected_at TIMESTAMPTZ NOT NULL,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE grounding_acts (
    id UUID PRIMARY KEY,
    divergence_id UUID NOT NULL REFERENCES belief_divergences(id) ON DELETE CASCADE,
    act_type VARCHAR(40) NOT NULL CHECK (act_type IN ('ASK', 'TELL', 'CONFIRM', 'SILENT')),
    utterance TEXT NOT NULL,
    expected_benefit DOUBLE PRECISION NOT NULL,
    interruption_cost DOUBLE PRECISION NOT NULL,
    net_utility DOUBLE PRECISION NOT NULL,
    budget_before DOUBLE PRECISION NOT NULL,
    budget_after DOUBLE PRECISION NOT NULL,
    status VARCHAR(40) NOT NULL CHECK (status IN ('PLANNED', 'CLOSED')),
    outcome VARCHAR(40) CHECK (
        outcome IN ('HUMAN_CONFIRMED', 'HUMAN_CORRECTED', 'HUMAN_UNSURE', 'NO_RESPONSE')
    ),
    outcome_statement TEXT,
    reason TEXT NOT NULL,
    responded_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_belief_divergences_entity_status
    ON belief_divergences(entity_id, status);

CREATE INDEX idx_belief_divergences_agent_belief
    ON belief_divergences(agent_belief_id);

CREATE INDEX idx_belief_divergences_human_belief
    ON belief_divergences(human_belief_id);

CREATE INDEX idx_grounding_acts_divergence
    ON grounding_acts(divergence_id, created_at ASC);

CREATE INDEX idx_grounding_acts_status_created
    ON grounding_acts(status, created_at DESC);

CREATE INDEX idx_grounding_acts_type_created
    ON grounding_acts(act_type, created_at DESC);
