package com.beliefdb.api.dto;

import com.beliefdb.domain.Belief;

import java.time.Instant;
import java.util.UUID;

public record BeliefResponse(
        UUID id,
        String entityId,
        String entityType,
        String subject,
        String relation,
        String value,
        double confidence,
        String status,
        String beliefType,
        String perspective,
        Instant groundedAt,
        String evidenceSummary,
        String conversationId,
        String sourceStatement,
        int revisionCount,
        UUID parentBeliefId,
        Instant validFrom,
        Instant validTo,
        Instant createdAt,
        Instant updatedAt
) {
    public static BeliefResponse from(Belief belief) {
        return new BeliefResponse(
                belief.getId(),
                belief.getEntityId(),
                belief.getEntityType(),
                belief.getSubject(),
                belief.getRelation(),
                belief.getValue(),
                belief.getConfidence(),
                belief.getStatus().name(),
                belief.getBeliefType().name(),
                belief.getPerspective().name(),
                belief.getGroundedAt(),
                belief.getEvidenceSummary(),
                belief.getConversationId(),
                belief.getSourceStatement(),
                belief.getRevisionCount(),
                belief.getParentBeliefId(),
                belief.getValidFrom(),
                belief.getValidTo(),
                belief.getCreatedAt(),
                belief.getUpdatedAt()
        );
    }
}
