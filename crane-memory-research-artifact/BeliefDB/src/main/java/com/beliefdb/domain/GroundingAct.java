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
 * A grounding decision made by the policy for one divergence, including the full
 * economic trace (benefit, cost, budget) so every interruption or silence is explainable.
 */
@Entity
@Table(name = "grounding_acts")
public class GroundingAct extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "divergence_id", nullable = false)
    private BeliefDivergence divergence;

    @Enumerated(EnumType.STRING)
    @Column(name = "act_type", nullable = false, length = 40)
    private GroundingActType actType;

    @Column(nullable = false, columnDefinition = "text")
    private String utterance;

    @Column(name = "expected_benefit", nullable = false)
    private double expectedBenefit;

    @Column(name = "interruption_cost", nullable = false)
    private double interruptionCost;

    @Column(name = "net_utility", nullable = false)
    private double netUtility;

    @Column(name = "budget_before", nullable = false)
    private double budgetBefore;

    @Column(name = "budget_after", nullable = false)
    private double budgetAfter;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 40)
    private GroundingActStatus status;

    @Enumerated(EnumType.STRING)
    @Column(length = 40)
    private GroundingOutcome outcome;

    @Column(name = "outcome_statement", columnDefinition = "text")
    private String outcomeStatement;

    @Column(nullable = false, columnDefinition = "text")
    private String reason;

    @Column(name = "responded_at")
    private Instant respondedAt;

    protected GroundingAct() {
    }

    public GroundingAct(
            BeliefDivergence divergence,
            GroundingActType actType,
            String utterance,
            double expectedBenefit,
            double interruptionCost,
            double netUtility,
            double budgetBefore,
            double budgetAfter,
            String reason
    ) {
        this.id = UUID.randomUUID();
        this.divergence = divergence;
        this.actType = actType;
        this.utterance = utterance;
        this.expectedBenefit = expectedBenefit;
        this.interruptionCost = interruptionCost;
        this.netUtility = netUtility;
        this.budgetBefore = budgetBefore;
        this.budgetAfter = budgetAfter;
        this.status = actType == GroundingActType.SILENT ? GroundingActStatus.CLOSED : GroundingActStatus.PLANNED;
        this.reason = reason;
    }

    public void close(GroundingOutcome outcome, String outcomeStatement, Instant when) {
        this.status = GroundingActStatus.CLOSED;
        this.outcome = outcome;
        this.outcomeStatement = outcomeStatement;
        this.respondedAt = when;
    }

    public boolean isAwaitingOutcome() {
        return status == GroundingActStatus.PLANNED;
    }

    public UUID getId() {
        return id;
    }

    public BeliefDivergence getDivergence() {
        return divergence;
    }

    public GroundingActType getActType() {
        return actType;
    }

    public String getUtterance() {
        return utterance;
    }

    public double getExpectedBenefit() {
        return expectedBenefit;
    }

    public double getInterruptionCost() {
        return interruptionCost;
    }

    public double getNetUtility() {
        return netUtility;
    }

    public double getBudgetBefore() {
        return budgetBefore;
    }

    public double getBudgetAfter() {
        return budgetAfter;
    }

    public GroundingActStatus getStatus() {
        return status;
    }

    public GroundingOutcome getOutcome() {
        return outcome;
    }

    public String getOutcomeStatement() {
        return outcomeStatement;
    }

    public String getReason() {
        return reason;
    }

    public Instant getRespondedAt() {
        return respondedAt;
    }
}
