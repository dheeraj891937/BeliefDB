package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.ParsedBelief;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;

@Component
public class WeightedRevisionStrategy implements RevisionStrategy {
    @Override
    public RevisionStrategyType type() {
        return RevisionStrategyType.WEIGHTED;
    }

    @Override
    public RevisionDecision decide(Belief existingBelief, ParsedBelief candidate, RevisionContext context) {
        double existingScore = existingBelief.getConfidence() * recencyDecay(existingBelief.getValidFrom(), context.observedAt());
        double candidateScore = candidate.confidence();
        if (candidate.hasCue("correction")) {
            candidateScore += 0.12;
        }
        if (candidateScore >= existingScore) {
            return RevisionDecision.of(
                    RevisionAction.SUPERSEDE_EXISTING,
                    "Weighted score favors the incoming belief after confidence, correction cues, and age decay.",
                    candidateScore,
                    existingScore
            );
        }
        if (candidateScore >= existingScore - 0.15) {
            return RevisionDecision.of(
                    RevisionAction.RECORD_CONTRADICTION,
                    "Weighted scores are close, so BeliefDB preserves both beliefs as an unresolved conflict.",
                    candidateScore,
                    existingScore
            );
        }
        return RevisionDecision.of(
                RevisionAction.REJECT_CANDIDATE,
                "Weighted score favors the active belief by a clear margin.",
                candidateScore,
                existingScore
        );
    }

    private static double recencyDecay(Instant validFrom, Instant observedAt) {
        if (validFrom == null || observedAt == null) {
            return 1.0;
        }
        long ageDays = Math.max(0, Duration.between(validFrom, observedAt).toDays());
        return Math.max(0.55, Math.exp(-ageDays / 365.0));
    }
}
