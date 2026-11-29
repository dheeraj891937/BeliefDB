package com.beliefdb.api.dto;

import com.beliefdb.grounding.GroundedContext;

import java.time.Instant;
import java.util.List;

public record GroundedContextResponse(
        String entityId,
        List<BeliefResponse> agentWorldBeliefs,
        List<BeliefResponse> humanModelBeliefs,
        List<DivergenceResponse> openDivergences,
        List<HumanConflictResponse> openHumanConflicts,
        Instant generatedAt
) {
    public static GroundedContextResponse from(GroundedContext context) {
        return new GroundedContextResponse(
                context.entityId(),
                context.agentWorldBeliefs().stream().map(BeliefResponse::from).toList(),
                context.humanModelBeliefs().stream().map(BeliefResponse::from).toList(),
                context.openDivergences().stream().map(DivergenceResponse::from).toList(),
                context.openHumanConflicts().stream().map(HumanConflictResponse::from).toList(),
                context.generatedAt()
        );
    }
}
