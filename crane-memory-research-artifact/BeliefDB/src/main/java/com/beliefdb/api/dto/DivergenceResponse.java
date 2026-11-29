package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefDivergence;

import java.time.Instant;
import java.util.UUID;

public record DivergenceResponse(
        UUID id,
        String entityId,
        String relation,
        String divergenceType,
        UUID agentBeliefId,
        String agentSubject,
        String agentRelation,
        String agentValue,
        UUID humanBeliefId,
        String humanRelation,
        String humanValue,
        Instant humanGroundedAt,
        double severity,
        double expectedCost,
        String status,
        String reason,
        Instant detectedAt,
        Instant resolvedAt
) {
    public static DivergenceResponse from(BeliefDivergence divergence) {
        var agent = divergence.getAgentBelief();
        var human = divergence.getHumanBelief();
        return new DivergenceResponse(
                divergence.getId(),
                divergence.getEntityId(),
                divergence.getRelation(),
                divergence.getDivergenceType().name(),
                agent.getId(),
                agent.getSubject(),
                agent.getRelation(),
                agent.getValue(),
                human == null ? null : human.getId(),
                human == null ? null : human.getRelation(),
                human == null ? null : human.getValue(),
                human == null ? null : human.getGroundedAt(),
                divergence.getSeverity(),
                divergence.getExpectedCost(),
                divergence.getStatus().name(),
                divergence.getReason(),
                divergence.getDetectedAt(),
                divergence.getResolvedAt()
        );
    }
}
