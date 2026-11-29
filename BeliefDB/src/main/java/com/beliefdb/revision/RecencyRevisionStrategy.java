package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.ParsedBelief;
import org.springframework.stereotype.Component;

@Component
public class RecencyRevisionStrategy implements RevisionStrategy {
    @Override
    public RevisionStrategyType type() {
        return RevisionStrategyType.RECENCY;
    }

    @Override
    public RevisionDecision decide(Belief existingBelief, ParsedBelief candidate, RevisionContext context) {
        if (candidate.hasCue("correction")) {
            return RevisionDecision.of(
                    RevisionAction.SUPERSEDE_EXISTING,
                    "Incoming belief contains a correction cue, so the latest statement supersedes the active belief.",
                    candidate.confidence(),
                    existingBelief.getConfidence()
            );
        }
        if (candidate.confidence() >= 0.70) {
            return RevisionDecision.of(
                    RevisionAction.SUPERSEDE_EXISTING,
                    "Incoming belief is recent and confident enough to replace an exclusive active belief.",
                    candidate.confidence(),
                    existingBelief.getConfidence()
            );
        }
        return RevisionDecision.of(
                RevisionAction.RECORD_CONTRADICTION,
                "Incoming belief conflicts with an active belief but lacks enough confidence to replace it.",
                candidate.confidence(),
                existingBelief.getConfidence()
        );
    }
}
