-- Adds a subject column so a belief can be the triple (subject, relation, value)
-- scoped under one entity_id, instead of only (relation, value) scoped under
-- entity_id. Existing single-entity callers (e.g. the personal-assistant use
-- case) leave subject null and are entirely unaffected -- matching/contradiction
-- logic treats "both subjects null" as equal, same as before this migration.

ALTER TABLE beliefs
    ADD COLUMN subject VARCHAR(160);

ALTER TABLE beliefs
    ADD COLUMN normalized_subject VARCHAR(160);

CREATE INDEX idx_beliefs_entity_perspective_subject_relation_status
    ON beliefs(entity_id, perspective, subject, relation, status);
