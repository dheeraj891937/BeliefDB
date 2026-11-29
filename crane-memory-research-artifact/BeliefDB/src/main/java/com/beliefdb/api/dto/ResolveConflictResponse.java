package com.beliefdb.api.dto;

import com.beliefdb.service.ConflictResolutionService;

public record ResolveConflictResponse(
        ConflictResponse conflict,
        BeliefResponse winner,
        BeliefResponse archived
) {
    public static ResolveConflictResponse from(ConflictResolutionService.ConflictResolutionResult result) {
        return new ResolveConflictResponse(
                ConflictResponse.from(result.conflict()),
                BeliefResponse.from(result.winner()),
                BeliefResponse.from(result.archived())
        );
    }
}
