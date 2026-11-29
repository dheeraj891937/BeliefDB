package com.beliefdb.api.dto;

import com.beliefdb.domain.GroundingAct;

import java.time.Instant;
import java.util.UUID;

public record GroundingActResponse(
        UUID id,
        UUID divergenceId,
        String actType,
        String utterance,
        double expectedBenefit,
        double interruptionCost,
        double netUtility,
        double budgetBefore,
        double budgetAfter,
        String status,
        String outcome,
        String outcomeStatement,
        String reason,
        Instant respondedAt,
        Instant createdAt
) {
    public static GroundingActResponse from(GroundingAct act) {
        return new GroundingActResponse(
                act.getId(),
                act.getDivergence().getId(),
                act.getActType().name(),
                act.getUtterance(),
                act.getExpectedBenefit(),
                act.getInterruptionCost(),
                act.getNetUtility(),
                act.getBudgetBefore(),
                act.getBudgetAfter(),
                act.getStatus().name(),
                act.getOutcome() == null ? null : act.getOutcome().name(),
                act.getOutcomeStatement(),
                act.getReason(),
                act.getRespondedAt(),
                act.getCreatedAt()
        );
    }
}
