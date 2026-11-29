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

import java.time.Instant;
import java.util.UUID;

/**
 * A detected gap between the agent's world model and its model of the human.
 * Divergences are first-class, auditable records: every grounding act links back
 * to the divergence that justified it.
 */
@Entity
@Table(name = "belief_divergences")
public class BeliefDivergence extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false)
    private UUID id;

    @Column(name = "entity_id", nullable = false, length = 160)
    private String entityId;

    @Column(nullable = false, length = 160)
    private String relation;

    @Enumerated(EnumType.STRING)
    @Column(name = "divergence_type", nullable = false, length = 40)
    private DivergenceType divergenceType;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "agent_belief_id", nullable = false)
    private Belief agentBelief;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "human_belief_id")
    private Belief humanBelief;

    @Column(nullable = false)
    private double severity;

    @Column(name = "expected_cost", nullable = false)
    private double expectedCost;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 40)
    private DivergenceStatus status;

    @Column(nullable = false, columnDefinition = "text")
    private String reason;

    @Column(name = "detected_at", nullable = false)
    private Instant detectedAt;

    @Column(name = "resolved_at")
    private Instant resolvedAt;

    protected BeliefDivergence() {
    }

    public BeliefDivergence(
            String entityId,
            String relation,
            DivergenceType divergenceType,
            Belief agentBelief,
            Belief humanBelief,
            double severity,
            double expectedCost,
            String reason,
            Instant detectedAt
    ) {
        this.id = UUID.randomUUID();
        this.entityId = entityId;
        this.relation = relation;
        this.divergenceType = divergenceType;
        this.agentBelief = agentBelief;
        this.humanBelief = humanBelief;
        this.severity = severity;
        this.expectedCost = expectedCost;
        this.status = DivergenceStatus.OPEN;
        this.reason = reason;
        this.detectedAt = detectedAt;
    }

    public void markRepairPlanned() {
        status = DivergenceStatus.REPAIR_PLANNED;
    }

    public void markRepaired(Instant when) {
        status = DivergenceStatus.REPAIRED;
        resolvedAt = when;
    }

    public void markObsolete(Instant when) {
        status = DivergenceStatus.OBSOLETE;
        resolvedAt = when;
    }

    public void reopen() {
        status = DivergenceStatus.OPEN;
        resolvedAt = null;
    }

    public boolean isActionable() {
        return status == DivergenceStatus.OPEN || status == DivergenceStatus.REPAIR_PLANNED;
    }

    public UUID getId() {
        return id;
    }

    public String getEntityId() {
        return entityId;
    }

    public String getRelation() {
        return relation;
    }

    public DivergenceType getDivergenceType() {
        return divergenceType;
    }

    public Belief getAgentBelief() {
        return agentBelief;
    }

    public Belief getHumanBelief() {
        return humanBelief;
    }

    public double getSeverity() {
        return severity;
    }

    public double getExpectedCost() {
        return expectedCost;
    }

    public DivergenceStatus getStatus() {
        return status;
    }

    public String getReason() {
        return reason;
    }

    public Instant getDetectedAt() {
        return detectedAt;
    }

    public Instant getResolvedAt() {
        return resolvedAt;
    }
}
