package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.ParsedBelief;
import org.springframework.stereotype.Component;

@Component
public class ConfidenceRevisionStrategy implements RevisionStrategy {
    private static final double REPLACEMENT_MARGIN = 0.05;

    @Override
    public RevisionStrategyType type() {
        return RevisionStrategyType.CONFIDENCE;
    }

    @Override
    public RevisionDecision decide(Belief existingBelief, ParsedBelief candidate, RevisionContext context) {
        double existing = existingBelief.getConfidence();
        double incoming = candidate.confidence();
        if (incoming >= existing + REPLACEMENT_MARGIN) {
            return RevisionDecision.of(
                    RevisionAction.SUPERSEDE_EXISTING,
                    "Incoming belief confidence exceeds the active belief by the configured replacement margin.",
                    incoming,
                    existing
            );
        }
        if (incoming < existing - 0.20) {
            return RevisionDecision.of(
                    RevisionAction.REJECT_CANDIDATE,
                    "Incoming belief is materially weaker than the active belief.",
                    incoming,
                    existing
            );
        }
        return RevisionDecision.of(
                RevisionAction.RECORD_CONTRADICTION,
                "Beliefs have comparable confidence, so both are retained with an explicit conflict.",
                incoming,
                existing
        );
    }
}
