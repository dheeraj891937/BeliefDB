package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.parser.ParsedBelief;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;

class RevisionStrategyTest {
    @Test
    void recencyStrategySupersedesWhenIncomingBeliefHasCorrectionCue() {
        Belief existing = activePreference("Java", 0.91, Instant.now());
        ParsedBelief incoming = parsedPreference("Rust", 0.80, Set.of("correction"));

        RevisionDecision decision = new RecencyRevisionStrategy()
                .decide(existing, incoming, RevisionContext.now());

        assertThat(decision.action()).isEqualTo(RevisionAction.SUPERSEDE_EXISTING);
        assertThat(decision.reason()).contains("correction");
    }

    @Test
    void confidenceStrategyRejectsMuchWeakerContradictions() {
        Belief existing = activePreference("Java", 0.95, Instant.now());
        ParsedBelief incoming = parsedPreference("Rust", 0.60, Set.of());

        RevisionDecision decision = new ConfidenceRevisionStrategy()
                .decide(existing, incoming, RevisionContext.now());

        assertThat(decision.action()).isEqualTo(RevisionAction.REJECT_CANDIDATE);
    }

    @Test
    void weightedStrategyUsesCorrectionCueToOvercomeOldBelief() {
        Belief existing = activePreference("Java", 0.91, Instant.now().minusSeconds(400L * 24L * 60L * 60L));
        ParsedBelief incoming = parsedPreference("Rust", 0.84, Set.of("correction"));

        RevisionDecision decision = new WeightedRevisionStrategy()
                .decide(existing, incoming, RevisionContext.now());

        assertThat(decision.action()).isEqualTo(RevisionAction.SUPERSEDE_EXISTING);
        assertThat(decision.candidateScore()).isGreaterThanOrEqualTo(decision.existingScore());
    }

    private static Belief activePreference(String value, double confidence, Instant validFrom) {
        return Belief.builder()
                .entityId("user")
                .entityType("USER")
                .relation("preferred_topic")
                .value(value)
                .confidence(confidence)
                .beliefType(BeliefType.OPINION)
                .sourceStatement("I like " + value)
                .validFrom(validFrom)
                .build();
    }

    private static ParsedBelief parsedPreference(String value, double confidence, Set<String> cues) {
        return new ParsedBelief(
                "user",
                "USER",
                null,
                "preferred_topic",
                value,
                confidence,
                BeliefType.OPINION,
                "test evidence",
                "conversation",
                "Actually " + value + " is my favorite.",
                Instant.now(),
                cues
        );
    }
}
