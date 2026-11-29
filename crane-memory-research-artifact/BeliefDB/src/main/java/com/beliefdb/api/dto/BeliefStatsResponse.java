package com.beliefdb.api.dto;

public record BeliefStatsResponse(
        long totalBeliefs,
        long activeBeliefs,
        long archivedBeliefs,
        long conflictingBeliefs,
        long rejectedBeliefs,
        long openConflicts,
        double averageConfidence
) {
}
