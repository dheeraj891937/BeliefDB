package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.RevisionStrategyType;
import jakarta.validation.constraints.NotBlank;

public record IngestBeliefRequest(
        @NotBlank String statement,
        String entityId,
        String entityType,
        String conversationId,
        RevisionStrategyType strategy,
        BeliefPerspective perspective
) {
    public BeliefPerspective perspectiveOrDefault() {
        return perspective == null ? BeliefPerspective.AGENT_WORLD : perspective;
    }
}
