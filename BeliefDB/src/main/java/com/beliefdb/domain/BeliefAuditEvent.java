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
@Table(name = "belief_audit_events")
public class BeliefAuditEvent extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "belief_id")
    private Belief belief;

    @Column(name = "belief_id", insertable = false, updatable = false)
    private UUID beliefId;

    @Enumerated(EnumType.STRING)
    @Column(name = "event_type", nullable = false, length = 80)
    private AuditEventType eventType;

    @Column(nullable = false, length = 160)
    private String actor;

    @Column(nullable = false, columnDefinition = "text")
    private String summary;

    @Column(name = "metadata_json", columnDefinition = "text")
    private String metadataJson;

    protected BeliefAuditEvent() {
    }

    public BeliefAuditEvent(Belief belief, AuditEventType eventType, String actor, String summary, String metadataJson) {
        this.id = UUID.randomUUID();
        this.belief = belief;
        this.eventType = eventType;
        this.actor = actor == null || actor.isBlank() ? "system" : actor;
        this.summary = summary;
        this.metadataJson = metadataJson;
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

    public AuditEventType getEventType() {
        return eventType;
    }

    public String getActor() {
        return actor;
    }

    public String getSummary() {
        return summary;
    }

    public String getMetadataJson() {
        return metadataJson;
    }
}
