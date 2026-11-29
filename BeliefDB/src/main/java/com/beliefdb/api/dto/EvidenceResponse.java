package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefEvidence;

import java.time.Instant;
import java.util.UUID;

public record EvidenceResponse(
        UUID id,
        String conversationId,
        String statement,
        String polarity,
        double confidenceImpact,
        Instant observedAt
) {
    public static EvidenceResponse from(BeliefEvidence evidence) {
        return new EvidenceResponse(
                evidence.getId(),
                evidence.getConversationId(),
                evidence.getStatement(),
                evidence.getPolarity().name(),
                evidence.getConfidenceImpact(),
                evidence.getObservedAt()
        );
    }
}
