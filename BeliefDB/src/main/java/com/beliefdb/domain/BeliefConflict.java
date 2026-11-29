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
@Table(name = "belief_conflicts")
public class BeliefConflict extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "belief_a_id", nullable = false)
    private Belief beliefA;

    @Column(name = "belief_a_id", insertable = false, updatable = false)
    private UUID beliefAId;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "belief_b_id", nullable = false)
    private Belief beliefB;

    @Column(name = "belief_b_id", insertable = false, updatable = false)
    private UUID beliefBId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 40)
    private ConflictStatus status;

    @Column(nullable = false, columnDefinition = "text")
    private String reason;

    @Column(name = "resolved_at")
    private Instant resolvedAt;

    protected BeliefConflict() {
    }

    public BeliefConflict(Belief beliefA, Belief beliefB, ConflictStatus status, String reason) {
        this.id = UUID.randomUUID();
        this.beliefA = beliefA;
        this.beliefB = beliefB;
        this.status = status;
        this.reason = reason;
        this.resolvedAt = status == ConflictStatus.RESOLVED ? Instant.now() : null;
    }

    public void resolve(String resolutionReason) {
        this.status = ConflictStatus.RESOLVED;
        this.resolvedAt = Instant.now();
        if (resolutionReason != null && !resolutionReason.isBlank()) {
            this.reason = reason + " Resolution: " + resolutionReason.trim();
        }
    }

    public UUID getId() {
        return id;
    }

    public Belief getBeliefA() {
        return beliefA;
    }

    public UUID getBeliefAId() {
        if (beliefAId != null) {
            return beliefAId;
        }
        return beliefA == null ? null : beliefA.getId();
    }

    public Belief getBeliefB() {
        return beliefB;
    }

    public UUID getBeliefBId() {
        if (beliefBId != null) {
            return beliefBId;
        }
        return beliefB == null ? null : beliefB.getId();
    }

    public ConflictStatus getStatus() {
        return status;
    }

    public String getReason() {
        return reason;
    }

    public Instant getResolvedAt() {
        return resolvedAt;
    }
}
