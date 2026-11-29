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

@Entity
@Table(name = "belief_evidence")
public class BeliefEvidence extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "belief_id", nullable = false)
    private Belief belief;

    @Column(name = "conversation_id", length = 160)
    private String conversationId;

    @Column(nullable = false, columnDefinition = "text")
    private String statement;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 40)
    private EvidencePolarity polarity;

    @Column(name = "confidence_impact", nullable = false)
    private double confidenceImpact;

    @Column(name = "observed_at", nullable = false)
    private Instant observedAt;

    protected BeliefEvidence() {
    }

    public BeliefEvidence(
            Belief belief,
            String conversationId,
            String statement,
            EvidencePolarity polarity,
            double confidenceImpact,
            Instant observedAt
    ) {
        this.id = UUID.randomUUID();
        this.belief = belief;
        this.conversationId = conversationId;
        this.statement = statement;
        this.polarity = polarity;
        this.confidenceImpact = confidenceImpact;
        this.observedAt = observedAt == null ? Instant.now() : observedAt;
    }

    public UUID getId() {
        return id;
    }

    public Belief getBelief() {
        return belief;
    }

    public String getConversationId() {
        return conversationId;
    }

    public String getStatement() {
        return statement;
    }

    public EvidencePolarity getPolarity() {
        return polarity;
    }

    public double getConfidenceImpact() {
        return confidenceImpact;
    }

    public Instant getObservedAt() {
        return observedAt;
    }
}
