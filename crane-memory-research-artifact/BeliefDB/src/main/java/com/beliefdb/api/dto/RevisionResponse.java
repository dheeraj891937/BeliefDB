package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefRevision;

import java.time.Instant;
import java.util.UUID;

public record RevisionResponse(
        UUID id,
        UUID beliefId,
        UUID previousBeliefId,
        String action,
        String strategy,
        Double previousConfidence,
        double newConfidence,
        String reason,
        Instant createdAt
) {
    public static RevisionResponse from(BeliefRevision revision) {
        return new RevisionResponse(
                revision.getId(),
                revision.getBeliefId(),
                revision.getPreviousBeliefId(),
                revision.getAction().name(),
                revision.getStrategy().name(),
                revision.getPreviousConfidence(),
                revision.getNewConfidence(),
                revision.getReason(),
                revision.getCreatedAt()
        );
    }
}
