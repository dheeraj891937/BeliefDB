package com.beliefdb.api.dto;

import com.beliefdb.revision.RevisionResult;

public record IngestBeliefResponse(
        BeliefResponse belief,
        String action,
        String strategy,
        String message
) {
    public static IngestBeliefResponse from(RevisionResult result) {
        return new IngestBeliefResponse(
                BeliefResponse.from(result.belief()),
                result.action().name(),
                result.strategy().name(),
                result.message()
        );
    }
}
