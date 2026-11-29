package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.DivergenceType;
import com.beliefdb.domain.GroundingActType;
import com.beliefdb.revision.TestRelationMetadata;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.temporal.ChronoUnit;

import static org.assertj.core.api.Assertions.assertThat;

class CostAwareGroundingPolicyTest {
    private static final Instant NOW = Instant.parse("2026-08-03T10:00:00Z");
    private static final double FULL_BUDGET = 1.0;

    private final CostAwareGroundingPolicy policy = new CostAwareGroundingPolicy(
            DivergenceDetectorTest.defaultProperties(), TestRelationMetadata.seededWithLegacyDefaults());

    @Test
    void tellsWhenAgentIsConfidentAndHumanIsWrong() {
        DivergenceFinding finding = contradiction(0.9, 0.8, BeliefType.FACT, NOW);

        GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, FULL_BUDGET));

        assertThat(decision.actType()).isEqualTo(GroundingActType.TELL);
        assertThat(decision.netUtility()).isGreaterThan(0.0);
    }

    @Test
    void asksWhenAgentIsUncertain() {
        DivergenceFinding finding = contradiction(0.5, 0.9, BeliefType.FACT, NOW);

        GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, FULL_BUDGET));

        assertThat(decision.actType()).isEqualTo(GroundingActType.ASK);
    }

    @Test
    void staysSilentWhenTheGapIsLowStakesAndStale() {
        Instant twoDaysAgo = NOW.minus(48, ChronoUnit.HOURS);
        DivergenceFinding finding = contradiction(0.55, 0.5, BeliefType.HYPOTHETICAL, twoDaysAgo);

        GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, FULL_BUDGET));

        assertThat(decision.actType()).isEqualTo(GroundingActType.SILENT);
        assertThat(decision.reason()).contains("does not justify");
    }

    @Test
    void staysSilentWhenBudgetIsExhaustedAndGapIsNotCritical() {
        DivergenceFinding finding = contradiction(0.7, 0.7, BeliefType.FACT, NOW);

        GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, 0.0));

        assertThat(decision.actType()).isEqualTo(GroundingActType.SILENT);
        assertThat(decision.reason()).contains("budget exhausted");
    }

    @Test
    void criticalGapOverridesAnExhaustedBudget() {
        DivergenceFinding finding = contradiction(0.95, 0.9, BeliefType.FACT, NOW);

        GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, 0.0));

        assertThat(decision.actType()).isEqualTo(GroundingActType.TELL);
        assertThat(decision.expectedCostOfSilence()).isGreaterThanOrEqualTo(0.75);
    }

    @Test
    void tellsAboutHighConfidenceUngroundedAssumptions() {
        DivergenceFinding finding = ungrounded(0.9);

        GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, FULL_BUDGET));

        assertThat(decision.actType()).isEqualTo(GroundingActType.TELL);
    }

    @Test
    void confirmsModerateConfidenceUngroundedAssumptions() {
        DivergenceFinding finding = ungrounded(0.6);

        GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, FULL_BUDGET));

        assertThat(decision.actType()).isEqualTo(GroundingActType.CONFIRM);
    }

    private static DivergenceFinding contradiction(
            double agentConfidence,
            double humanConfidence,
            BeliefType beliefType,
            Instant lastTouched
    ) {
        Belief agent = beliefOf(BeliefPerspective.AGENT_WORLD, "works_at", "acme", agentConfidence, beliefType, lastTouched);
        Belief human = beliefOf(BeliefPerspective.HUMAN_MODEL, "works_at", "globex", humanConfidence, beliefType, lastTouched);
        return new DivergenceFinding(DivergenceType.CONTRADICTORY, agent, human, "test contradiction");
    }

    private static DivergenceFinding ungrounded(double agentConfidence) {
        Belief agent = beliefOf(BeliefPerspective.AGENT_WORLD, "works_at", "acme", agentConfidence, BeliefType.FACT, NOW);
        return new DivergenceFinding(DivergenceType.UNGROUNDED, agent, null, "test ungrounded");
    }

    private static Belief beliefOf(
            BeliefPerspective perspective,
            String relation,
            String value,
            double confidence,
            BeliefType beliefType,
            Instant validFrom
    ) {
        return Belief.builder()
                .entityId("user-1")
                .relation(relation)
                .value(value)
                .confidence(confidence)
                .status(BeliefStatus.ACTIVE)
                .beliefType(beliefType)
                .perspective(perspective)
                .sourceStatement("test statement about " + relation)
                .validFrom(validFrom)
                .build();
    }
}
