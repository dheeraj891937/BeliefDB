package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.GroundingActType;
import com.beliefdb.revision.TestRelationMetadata;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Replay evaluation harness: a hand-labeled collaboration timeline is run through
 * detector + policy, and the headline metrics of the grounding problem statement
 * are computed against the labels:
 *
 * <ul>
 *   <li>interruption precision — of the interruptions made, how many were needed;</li>
 *   <li>interruption recall — of the needed interruptions, how many were made;</li>
 *   <li>redundancy count — interruptions about already-grounded, agreeing pairs
 *       ("repeating what the human already knows"), which must be zero.</li>
 * </ul>
 */
class GroundingReplayEvaluationTest {
    private static final Instant NOW = Instant.parse("2026-08-03T10:00:00Z");

    private final DivergenceDetector detector = new DivergenceDetector(
            DivergenceDetectorTest.defaultProperties(), TestRelationMetadata.seededWithLegacyDefaults());
    private final CostAwareGroundingPolicy policy = new CostAwareGroundingPolicy(
            DivergenceDetectorTest.defaultProperties(), TestRelationMetadata.seededWithLegacyDefaults());

    /** One labeled snapshot of the two belief perspectives, with the act the agent should take. */
    private record LabeledStep(
            String description,
            List<Belief> agentBeliefs,
            List<Belief> humanModelBeliefs,
            GroundingActType expectedAct
    ) {
    }

    @Test
    void groundingLoopMatchesLabeledTimelineWithPerfectPrecisionAndRecallAndNoRedundancy() {
        List<LabeledStep> timeline = labeledTimeline();

        int neededInterruptions = 0;
        int madeInterruptions = 0;
        int correctInterruptions = 0;
        int redundantInterruptions = 0;
        List<String> failures = new ArrayList<>();

        for (LabeledStep step : timeline) {
            GroundingActType predicted = predict(step);
            boolean expectedInterruption = step.expectedAct() != GroundingActType.SILENT;
            boolean madeInterruption = predicted != GroundingActType.SILENT;

            if (expectedInterruption) {
                neededInterruptions++;
            }
            if (madeInterruption) {
                madeInterruptions++;
                if (expectedInterruption) {
                    correctInterruptions++;
                } else {
                    redundantInterruptions++;
                }
            }
            if (predicted != step.expectedAct()) {
                failures.add("%s: expected %s but policy chose %s".formatted(step.description(), step.expectedAct(), predicted));
            }
        }

        double precision = madeInterruptions == 0 ? 1.0 : (double) correctInterruptions / madeInterruptions;
        double recall = neededInterruptions == 0 ? 1.0 : (double) correctInterruptions / neededInterruptions;

        assertThat(failures).isEmpty();
        assertThat(precision).isEqualTo(1.0);
        assertThat(recall).isEqualTo(1.0);
        assertThat(redundantInterruptions).isZero();
    }

    /** Runs detect + decide for one step; multiple findings collapse to the strongest act. */
    private GroundingActType predict(LabeledStep step) {
        List<DivergenceFinding> findings = detector.detect(step.agentBeliefs(), step.humanModelBeliefs(), NOW);
        GroundingActType strongest = GroundingActType.SILENT;
        double bestUtility = Double.NEGATIVE_INFINITY;
        for (DivergenceFinding finding : findings) {
            GroundingDecision decision = policy.decide(finding, GroundingContext.of(NOW, 1.0));
            if (decision.isInterruption() && decision.netUtility() > bestUtility) {
                strongest = decision.actType();
                bestUtility = decision.netUtility();
            }
        }
        return strongest;
    }

    private static List<LabeledStep> labeledTimeline() {
        return List.of(
                new LabeledStep(
                        "step 1: agent learned employer, human never told",
                        List.of(agent("works_at", "acme", 0.90, BeliefType.FACT, NOW, null)),
                        List.of(),
                        GroundingActType.TELL
                ),
                new LabeledStep(
                        "step 2: employer grounded and agreed - repeating it would be redundant",
                        List.of(agent("works_at", "acme", 0.90, BeliefType.FACT, NOW, NOW.minus(1, ChronoUnit.HOURS))),
                        List.of(human("works_at", "acme", 0.85, BeliefType.FACT, NOW, NOW.minus(1, ChronoUnit.HOURS))),
                        GroundingActType.SILENT
                ),
                new LabeledStep(
                        "step 3: human believes an outdated employer, agent is confident",
                        List.of(agent("works_at", "initech", 0.90, BeliefType.FACT, NOW, null)),
                        List.of(human("works_at", "acme", 0.80, BeliefType.FACT, NOW, null)),
                        GroundingActType.TELL
                ),
                new LabeledStep(
                        "step 4: perspectives contradict on city but agent is unsure",
                        List.of(agent("lives_in", "bangalore", 0.50, BeliefType.FACT, NOW, null)),
                        List.of(human("lives_in", "hyderabad", 0.90, BeliefType.FACT, NOW, null)),
                        GroundingActType.ASK
                ),
                new LabeledStep(
                        "step 5: stale low-stakes topic disagreement is not worth an interruption",
                        List.of(agent("preferred_topic", "rust", 0.55, BeliefType.HYPOTHETICAL,
                                NOW.minus(48, ChronoUnit.HOURS), null)),
                        List.of(human("preferred_topic", "go", 0.50, BeliefType.HYPOTHETICAL,
                                NOW.minus(48, ChronoUnit.HOURS), null)),
                        GroundingActType.SILENT
                ),
                new LabeledStep(
                        "step 6: moderate-confidence unshared assumption deserves a cheap confirm",
                        List.of(agent("lives_in", "bangalore", 0.60, BeliefType.FACT, NOW, null)),
                        List.of(),
                        GroundingActType.CONFIRM
                )
        );
    }

    private static Belief agent(String relation, String value, double confidence, BeliefType type, Instant validFrom, Instant groundedAt) {
        return beliefOf(BeliefPerspective.AGENT_WORLD, relation, value, confidence, type, validFrom, groundedAt);
    }

    private static Belief human(String relation, String value, double confidence, BeliefType type, Instant validFrom, Instant groundedAt) {
        return beliefOf(BeliefPerspective.HUMAN_MODEL, relation, value, confidence, type, validFrom, groundedAt);
    }

    private static Belief beliefOf(
            BeliefPerspective perspective,
            String relation,
            String value,
            double confidence,
            BeliefType type,
            Instant validFrom,
            Instant groundedAt
    ) {
        return Belief.builder()
                .entityId("user-1")
                .relation(relation)
                .value(value)
                .confidence(confidence)
                .status(BeliefStatus.ACTIVE)
                .beliefType(type)
                .perspective(perspective)
                .groundedAt(groundedAt)
                .sourceStatement("replay statement about " + relation)
                .validFrom(validFrom)
                .build();
    }
}
