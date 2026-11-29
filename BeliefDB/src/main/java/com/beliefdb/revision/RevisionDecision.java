package com.beliefdb.revision;

import com.beliefdb.domain.RevisionAction;

public record RevisionDecision(
        RevisionAction action,
        String reason,
        double candidateScore,
        double existingScore
) {
    public static RevisionDecision of(RevisionAction action, String reason, double candidateScore, double existingScore) {
        return new RevisionDecision(action, reason, candidateScore, existingScore);
    }
}
