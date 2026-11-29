package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefConflict;

import java.time.Instant;
import java.util.UUID;

/**
 * An open contradiction between two of the human's own statements. {@code earlier} is
 * the belief that was active first; {@code later} is the contradicting statement kept
 * aside (status CONFLICTING) until the human says which one holds.
 */
public record HumanConflictResponse(
        UUID id,
        BeliefResponse earlier,
        BeliefResponse later,
        String reason,
        Instant createdAt
) {
    public static HumanConflictResponse from(BeliefConflict conflict) {
        return new HumanConflictResponse(
                conflict.getId(),
                BeliefResponse.from(conflict.getBeliefA()),
                BeliefResponse.from(conflict.getBeliefB()),
                conflict.getReason(),
                conflict.getCreatedAt()
        );
    }
}
