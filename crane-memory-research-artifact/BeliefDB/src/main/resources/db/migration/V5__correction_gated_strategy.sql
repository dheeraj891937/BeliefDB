-- Allow the CORRECTION_GATED revision strategy (cross-session human statements:
-- explicit corrections supersede, other contradictions become open conflicts).
ALTER TABLE belief_revisions
    DROP CONSTRAINT IF EXISTS belief_revisions_strategy_check;

ALTER TABLE belief_revisions
    ADD CONSTRAINT belief_revisions_strategy_check CHECK (
        strategy IN ('RECENCY', 'CONFIDENCE', 'WEIGHTED', 'MANUAL', 'CORRECTION_GATED')
    );
