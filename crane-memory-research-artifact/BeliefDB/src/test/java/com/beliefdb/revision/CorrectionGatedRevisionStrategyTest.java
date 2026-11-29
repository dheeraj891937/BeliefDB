package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.parser.ParsedBelief;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;

class CorrectionGatedRevisionStrategyTest {
    private static final Instant NOW = Instant.parse("2026-10-18T10:00:00Z");
    private final CorrectionGatedRevisionStrategy strategy = new CorrectionGatedRevisionStrategy();
    private final Belief nineDaysAgo = Belief.builder()
            .entityId("bw").subject("pick-up").relation("does_not_forbid").value("flagged").confidence(0.9)
            .status(BeliefStatus.ACTIVE).beliefType(BeliefType.FACT).perspective(BeliefPerspective.HUMAN_MODEL)
            .sourceStatement("Picking up from a flagged table is fine.").validFrom(NOW.minus(9, ChronoUnit.DAYS))
            .build();

    @Test
    void explicitCorrectionSupersedes() {
        assertThat(strategy.decide(nineDaysAgo, statement(4, Set.of("correction")), new RevisionContext(NOW)).action())
                .isEqualTo(RevisionAction.SUPERSEDE_EXISTING);
    }

    @Test
    void uncuedContradictionIsKeptForClarification() {
        assertThat(strategy.decide(nineDaysAgo, statement(2, Set.of()), new RevisionContext(NOW)).action())
                .isEqualTo(RevisionAction.RECORD_CONTRADICTION);
    }

    @Test
    void statementOlderThanTheActiveBeliefIsRejectedEvenIfCued() {
        assertThat(strategy.decide(nineDaysAgo, statement(12, Set.of("correction")), new RevisionContext(NOW)).action())
                .isEqualTo(RevisionAction.REJECT_CANDIDATE);
    }

    private static ParsedBelief statement(int daysAgo, Set<String> cues) {
        return new ParsedBelief("bw", "DOMAIN", "pick-up", "forbids", "flagged", 0.9, BeliefType.FACT, null, "s",
                "You can't pick up from a flagged table.", NOW.minus(daysAgo, ChronoUnit.DAYS), cues);
    }
}
