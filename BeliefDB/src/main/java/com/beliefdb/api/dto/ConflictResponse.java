package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefConflict;

import java.time.Instant;
import java.util.UUID;

public record ConflictResponse(
        UUID id,
        UUID beliefAId,
        UUID beliefBId,
        String status,
        String reason,
        Instant resolvedAt,
        Instant createdAt
) {
    public static ConflictResponse from(BeliefConflict conflict) {
        return new ConflictResponse(
                conflict.getId(),
                conflict.getBeliefAId(),
                conflict.getBeliefBId(),
                conflict.getStatus().name(),
                conflict.getReason(),
                conflict.getResolvedAt(),
                conflict.getCreatedAt()
        );
    }
}
