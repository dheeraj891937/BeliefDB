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

import java.util.UUID;

@Entity
@Table(name = "belief_revisions")
public class BeliefRevision extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "belief_id", nullable = false)
    private Belief belief;

    @Column(name = "belief_id", insertable = false, updatable = false)
    private UUID beliefId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "previous_belief_id")
    private Belief previousBelief;

    @Column(name = "previous_belief_id", insertable = false, updatable = false)
    private UUID previousBeliefId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 60)
    private RevisionAction action;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 60)
    private RevisionStrategyType strategy;

    @Column(name = "previous_confidence")
    private Double previousConfidence;

    @Column(name = "new_confidence", nullable = false)
    private double newConfidence;

    @Column(nullable = false, columnDefinition = "text")
    private String reason;

    protected BeliefRevision() {
    }

    public BeliefRevision(
            Belief belief,
            Belief previousBelief,
            RevisionAction action,
            RevisionStrategyType strategy,
            Double previousConfidence,
            double newConfidence,
            String reason
    ) {
        this.id = UUID.randomUUID();
        this.belief = belief;
        this.previousBelief = previousBelief;
        this.action = action;
        this.strategy = strategy;
        this.previousConfidence = previousConfidence;
        this.newConfidence = newConfidence;
        this.reason = reason;
    }

    public UUID getId() {
        return id;
    }

    public Belief getBelief() {
        return belief;
    }

    public UUID getBeliefId() {
        if (beliefId != null) {
            return beliefId;
        }
        return belief == null ? null : belief.getId();
    }

    public Belief getPreviousBelief() {
        return previousBelief;
    }

    public UUID getPreviousBeliefId() {
        if (previousBeliefId != null) {
            return previousBeliefId;
        }
        return previousBelief == null ? null : previousBelief.getId();
    }

    public RevisionAction getAction() {
        return action;
    }

    public RevisionStrategyType getStrategy() {
        return strategy;
    }

    public Double getPreviousConfidence() {
        return previousConfidence;
    }

    public double getNewConfidence() {
        return newConfidence;
    }

    public String getReason() {
        return reason;
    }
}
