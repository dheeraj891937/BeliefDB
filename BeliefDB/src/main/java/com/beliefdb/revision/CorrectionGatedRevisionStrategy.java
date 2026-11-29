package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.ParsedBelief;
import org.springframework.stereotype.Component;

/**
 * Revision for statements a human makes across sessions, where recency alone must not
 * decide which of two contradicting statements holds:
 * <ul>
 *   <li>an incoming statement made <em>before</em> the active belief began is outdated
 *       evidence and is rejected;</li>
 *   <li>a statement explicitly framed as a correction ("I was wrong...") supersedes;</li>
 *   <li>any other contradiction keeps both sides as an open conflict, so the
 *       contradiction is surfaced for clarification instead of silently resolved.</li>
 * </ul>
 */
@Component
public class CorrectionGatedRevisionStrategy implements RevisionStrategy {
    @Override
    public RevisionStrategyType type() {
        return RevisionStrategyType.CORRECTION_GATED;
    }

    @Override
    public RevisionDecision decide(Belief existingBelief, ParsedBelief candidate, RevisionContext context) {
        double existingScore = existingBelief.getConfidence();
        double candidateScore = candidate.confidence();
        if (candidate.observedAt() != null && existingBelief.getValidFrom() != null
                && candidate.observedAt().isBefore(existingBelief.getValidFrom())) {
            return RevisionDecision.of(
                    RevisionAction.REJECT_CANDIDATE,
                    "Incoming statement predates the active belief; older evidence does not override a newer statement.",
                    candidateScore,
                    existingScore
            );
        }
        if (candidate.hasCue("correction")) {
            return RevisionDecision.of(
                    RevisionAction.SUPERSEDE_EXISTING,
                    "Statement explicitly corrects the earlier belief.",
                    candidateScore,
                    existingScore
            );
        }
        return RevisionDecision.of(
                RevisionAction.RECORD_CONTRADICTION,
                "Statements from different times contradict without an explicit correction; both kept for clarification.",
                candidateScore,
                existingScore
        );
    }
}
