package com.beliefdb.parser;

import com.beliefdb.domain.BeliefType;

import java.time.Instant;
import java.util.Set;

public record ParsedBelief(
        String entityId,
        String entityType,
        String subject,
        String relation,
        String value,
        double confidence,
        BeliefType beliefType,
        String evidenceSummary,
        String conversationId,
        String sourceStatement,
        Instant observedAt,
        Set<String> cues
) {
    public boolean hasCue(String cue) {
        return cues != null && cues.contains(cue);
    }
}
