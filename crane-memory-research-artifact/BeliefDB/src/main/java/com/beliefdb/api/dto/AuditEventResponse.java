package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefAuditEvent;

import java.time.Instant;
import java.util.UUID;

public record AuditEventResponse(
        UUID id,
        UUID beliefId,
        String eventType,
        String actor,
        String summary,
        String metadataJson,
        Instant createdAt
) {
    public static AuditEventResponse from(BeliefAuditEvent event) {
        return new AuditEventResponse(
                event.getId(),
                event.getBeliefId(),
                event.getEventType().name(),
                event.getActor(),
                event.getSummary(),
                event.getMetadataJson(),
                event.getCreatedAt()
        );
    }
}
