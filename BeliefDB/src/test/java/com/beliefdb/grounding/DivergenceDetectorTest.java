package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.DivergenceType;
import com.beliefdb.revision.TestRelationMetadata;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class DivergenceDetectorTest {
    private static final Instant NOW = Instant.parse("2026-08-03T10:00:00Z");

    private final DivergenceDetector detector =
            new DivergenceDetector(defaultProperties(), TestRelationMetadata.seededWithLegacyDefaults());

    @Test
    void detectsContradictionAcrossPerspectives() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "works_at", "acme", 0.9, NOW, null);
        Belief human = belief(BeliefPerspective.HUMAN_MODEL, "works_at", "globex", 0.8, NOW, null);

        List<DivergenceFinding> findings = detector.detect(List.of(agent), List.of(human), NOW);

        assertThat(findings).hasSize(1);
        assertThat(findings.get(0).type()).isEqualTo(DivergenceType.CONTRADICTORY);
        assertThat(findings.get(0).humanBelief()).isEqualTo(human);
    }

    @Test
    void classifiesStaleGroundingWhenAgentBeliefMovedAfterLastSync() {
        Instant groundedAt = NOW.minus(10, ChronoUnit.DAYS);
        Instant agentChangedAt = NOW.minus(2, ChronoUnit.DAYS);
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "works_at", "initech", 0.9, agentChangedAt, null);
        Belief human = belief(BeliefPerspective.HUMAN_MODEL, "works_at", "acme", 0.8, NOW.minus(11, ChronoUnit.DAYS), groundedAt);

        List<DivergenceFinding> findings = detector.detect(List.of(agent), List.of(human), NOW);

        assertThat(findings).hasSize(1);
        assertThat(findings.get(0).type()).isEqualTo(DivergenceType.STALE_GROUNDING);
    }

    @Test
    void flagsUngroundedExclusiveRelationWithNoHumanModelCoverage() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "works_at", "acme", 0.9, NOW, null);

        List<DivergenceFinding> findings = detector.detect(List.of(agent), List.of(), NOW);

        assertThat(findings).hasSize(1);
        assertThat(findings.get(0).type()).isEqualTo(DivergenceType.UNGROUNDED);
        assertThat(findings.get(0).humanBelief()).isNull();
    }

    @Test
    void doesNotFlagNonExclusiveRelationsAsUngrounded() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "hobby", "chess", 0.9, NOW, null);

        assertThat(detector.detect(List.of(agent), List.of(), NOW)).isEmpty();
    }

    @Test
    void staysSilentWhenPerspectivesAgree() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "works_at", "acme", 0.9, NOW, null);
        Belief human = belief(BeliefPerspective.HUMAN_MODEL, "works_at", "acme", 0.8, NOW, NOW);

        assertThat(detector.detect(List.of(agent), List.of(human), NOW)).isEmpty();
    }

    @Test
    void doesNotReflagRecentlyGroundedBelief() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "works_at", "acme", 0.9, NOW, NOW.minus(1, ChronoUnit.HOURS));

        assertThat(detector.detect(List.of(agent), List.of(), NOW)).isEmpty();
    }

    static GroundingProperties defaultProperties() {
        return new GroundingProperties(0, 0, 0, 0, 0, 0, 0, 0, 0);
    }

    static Belief belief(
            BeliefPerspective perspective,
            String relation,
            String value,
            double confidence,
            Instant validFrom,
            Instant groundedAt
    ) {
        return Belief.builder()
                .entityId("user-1")
                .relation(relation)
                .value(value)
                .confidence(confidence)
                .status(BeliefStatus.ACTIVE)
                .beliefType(BeliefType.FACT)
                .perspective(perspective)
                .groundedAt(groundedAt)
                .sourceStatement("test statement about " + relation)
                .validFrom(validFrom)
                .build();
    }
}
