package com.beliefdb.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.Version;

import java.time.Instant;
import java.util.Locale;
import java.util.Objects;
import java.util.UUID;

@Entity
@Table(name = "beliefs")
public class Belief extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false)
    private UUID id;

    @Column(name = "entity_id", nullable = false, length = 160)
    private String entityId;

    @Column(name = "entity_type", nullable = false, length = 80)
    private String entityType;

    @Column(length = 160)
    private String subject;

    @Column(name = "normalized_subject", length = 160)
    private String normalizedSubject;

    @Column(nullable = false, length = 160)
    private String relation;

    @Column(nullable = false, columnDefinition = "text")
    private String value;

    @Column(name = "normalized_value", nullable = false, length = 240)
    private String normalizedValue;

    @Column(nullable = false)
    private double confidence;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 40)
    private BeliefStatus status;

    @Enumerated(EnumType.STRING)
    @Column(name = "belief_type", nullable = false, length = 40)
    private BeliefType beliefType;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 40)
    private BeliefPerspective perspective;

    @Column(name = "grounded_at")
    private Instant groundedAt;

    @Column(name = "evidence_summary", columnDefinition = "text")
    private String evidenceSummary;

    @Column(name = "conversation_id", length = 160)
    private String conversationId;

    @Column(name = "source_statement", nullable = false, columnDefinition = "text")
    private String sourceStatement;

    @Column(name = "revision_count", nullable = false)
    private int revisionCount;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "parent_belief_id")
    private Belief parentBelief;

    @Column(name = "parent_belief_id", insertable = false, updatable = false)
    private UUID parentBeliefId;

    @Column(name = "valid_from", nullable = false)
    private Instant validFrom;

    @Column(name = "valid_to")
    private Instant validTo;

    @Version
    @Column(nullable = false)
    private long version;

    protected Belief() {
    }

    private Belief(Builder builder) {
        this.id = builder.id == null ? UUID.randomUUID() : builder.id;
        this.entityId = requireText(builder.entityId, "entityId");
        this.entityType = builder.entityType == null || builder.entityType.isBlank() ? "USER" : builder.entityType;
        this.subject = builder.subject == null || builder.subject.isBlank() ? null : builder.subject.trim();
        this.normalizedSubject = this.subject == null ? null : normalize(this.subject);
        this.relation = requireText(builder.relation, "relation");
        this.value = requireText(builder.value, "value");
        this.normalizedValue = normalize(builder.value);
        this.confidence = clampConfidence(builder.confidence);
        this.status = builder.status == null ? BeliefStatus.ACTIVE : builder.status;
        this.beliefType = builder.beliefType == null ? BeliefType.FACT : builder.beliefType;
        this.perspective = builder.perspective == null ? BeliefPerspective.AGENT_WORLD : builder.perspective;
        this.groundedAt = builder.groundedAt;
        this.evidenceSummary = builder.evidenceSummary;
        this.conversationId = builder.conversationId;
        this.sourceStatement = requireText(builder.sourceStatement, "sourceStatement");
        this.revisionCount = Math.max(0, builder.revisionCount);
        this.parentBelief = builder.parentBelief;
        this.validFrom = builder.validFrom == null ? Instant.now() : builder.validFrom;
        this.validTo = builder.validTo;
    }

    public static Builder builder() {
        return new Builder();
    }

    public boolean sameBeliefValue(String candidateValue) {
        return normalizedValue.equals(normalize(candidateValue));
    }

    public boolean isActive() {
        return status == BeliefStatus.ACTIVE;
    }

    public void reinforce(double incomingConfidence, String summary) {
        confidence = clampConfidence((confidence * 0.70) + (incomingConfidence * 0.30) + 0.03);
        evidenceSummary = summary;
        revisionCount++;
    }

    public void archive(Instant archivedAt) {
        status = BeliefStatus.ARCHIVED;
        validTo = archivedAt;
    }

    public void markConflicting() {
        status = BeliefStatus.CONFLICTING;
    }

    public void activate() {
        status = BeliefStatus.ACTIVE;
        validTo = null;
    }

    public void reject() {
        status = BeliefStatus.REJECTED;
    }

    /** The human verified this belief: set an explicit confidence and stamp it grounded. */
    public void confirm(double newConfidence, Instant when) {
        confidence = clampConfidence(newConfidence);
        groundedAt = when;
        revisionCount++;
    }

    public void markGrounded(Instant when) {
        groundedAt = when;
    }

    public boolean isGrounded() {
        return groundedAt != null;
    }

    public void inheritRevisionFrom(Belief parent) {
        parentBelief = parent;
        revisionCount = parent.revisionCount + 1;
    }

    private static String requireText(String value, String field) {
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException(field + " must not be blank");
        }
        return value.trim();
    }

    public static String normalize(String value) {
        return Objects.requireNonNullElse(value, "")
                .trim()
                .toLowerCase(Locale.ROOT)
                .replaceAll("[^a-z0-9]+", " ")
                .trim();
    }

    public static double clampConfidence(double value) {
        if (Double.isNaN(value)) {
            return 0.50;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }

    public UUID getId() {
        return id;
    }

    public String getEntityId() {
        return entityId;
    }

    public String getEntityType() {
        return entityType;
    }

    public String getSubject() {
        return subject;
    }

    public String getNormalizedSubject() {
        return normalizedSubject;
    }

    public String getRelation() {
        return relation;
    }

    public String getValue() {
        return value;
    }

    public String getNormalizedValue() {
        return normalizedValue;
    }

    public double getConfidence() {
        return confidence;
    }

    public BeliefStatus getStatus() {
        return status;
    }

    public BeliefType getBeliefType() {
        return beliefType;
    }

    public BeliefPerspective getPerspective() {
        return perspective;
    }

    public Instant getGroundedAt() {
        return groundedAt;
    }

    public String getEvidenceSummary() {
        return evidenceSummary;
    }

    public String getConversationId() {
        return conversationId;
    }

    public String getSourceStatement() {
        return sourceStatement;
    }

    public int getRevisionCount() {
        return revisionCount;
    }

    public Belief getParentBelief() {
        return parentBelief;
    }

    public UUID getParentBeliefId() {
        if (parentBeliefId != null) {
            return parentBeliefId;
        }
        return parentBelief == null ? null : parentBelief.getId();
    }

    public Instant getValidFrom() {
        return validFrom;
    }

    public Instant getValidTo() {
        return validTo;
    }

    public long getVersion() {
        return version;
    }

    public static final class Builder {
        private UUID id;
        private String entityId;
        private String entityType;
        private String subject;
        private String relation;
        private String value;
        private double confidence = 0.50;
        private BeliefStatus status;
        private BeliefType beliefType;
        private BeliefPerspective perspective;
        private Instant groundedAt;
        private String evidenceSummary;
        private String conversationId;
        private String sourceStatement;
        private int revisionCount;
        private Belief parentBelief;
        private Instant validFrom;
        private Instant validTo;

        private Builder() {
        }

        public Builder id(UUID id) {
            this.id = id;
            return this;
        }

        public Builder entityId(String entityId) {
            this.entityId = entityId;
            return this;
        }

        public Builder entityType(String entityType) {
            this.entityType = entityType;
            return this;
        }

        public Builder subject(String subject) {
            this.subject = subject;
            return this;
        }

        public Builder relation(String relation) {
            this.relation = relation;
            return this;
        }

        public Builder value(String value) {
            this.value = value;
            return this;
        }

        public Builder confidence(double confidence) {
            this.confidence = confidence;
            return this;
        }

        public Builder status(BeliefStatus status) {
            this.status = status;
            return this;
        }

        public Builder beliefType(BeliefType beliefType) {
            this.beliefType = beliefType;
            return this;
        }

        public Builder perspective(BeliefPerspective perspective) {
            this.perspective = perspective;
            return this;
        }

        public Builder groundedAt(Instant groundedAt) {
            this.groundedAt = groundedAt;
            return this;
        }

        public Builder evidenceSummary(String evidenceSummary) {
            this.evidenceSummary = evidenceSummary;
            return this;
        }

        public Builder conversationId(String conversationId) {
            this.conversationId = conversationId;
            return this;
        }

        public Builder sourceStatement(String sourceStatement) {
            this.sourceStatement = sourceStatement;
            return this;
        }

        public Builder revisionCount(int revisionCount) {
            this.revisionCount = revisionCount;
            return this;
        }

        public Builder parentBelief(Belief parentBelief) {
            this.parentBelief = parentBelief;
            return this;
        }

        public Builder validFrom(Instant validFrom) {
            this.validFrom = validFrom;
            return this;
        }

        public Builder validTo(Instant validTo) {
            this.validTo = validTo;
            return this;
        }

        public Belief build() {
            return new Belief(this);
        }
    }
}
