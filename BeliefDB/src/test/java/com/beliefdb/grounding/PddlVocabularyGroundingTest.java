package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.DivergenceType;
import com.beliefdb.domain.GroundingActType;
import com.beliefdb.revision.RelationMetadataService;
import com.beliefdb.revision.TestRelationMetadata;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * The PDDLGen integration's vocabulary: subject = action, relation = requires /
 * does_not_require (and the other pairs), value = predicate. Shows why relations must
 * be declared, and what the policy then does with a HYPOTHETICAL agent belief.
 */
class PddlVocabularyGroundingTest {
    private static final Instant NOW = Instant.parse("2026-10-18T10:00:00Z");

    @Test
    void undeclaredRelationsNeverDiverge() {
        DivergenceDetector detector = new DivergenceDetector(
                DivergenceDetectorTest.defaultProperties(), TestRelationMetadata.empty());

        assertThat(detector.detect(
                List.of(belief(BeliefPerspective.AGENT_WORLD, "does_not_require", BeliefType.HYPOTHETICAL)),
                List.of(belief(BeliefPerspective.HUMAN_MODEL, "requires", BeliefType.FACT)),
                NOW)).isEmpty();
    }

    @Test
    void declaredPairContradictsAndThePolicyInterrupts() {
        RelationMetadataService relations = TestRelationMetadata.empty();
        relations.declare("requires", false, "does_not_require");
        relations.declare("does_not_require", false, "requires");
        GroundingProperties properties = DivergenceDetectorTest.defaultProperties();
        DivergenceDetector detector = new DivergenceDetector(properties, relations);

        List<DivergenceFinding> findings = detector.detect(
                List.of(belief(BeliefPerspective.AGENT_WORLD, "does_not_require", BeliefType.HYPOTHETICAL)),
                List.of(belief(BeliefPerspective.HUMAN_MODEL, "requires", BeliefType.FACT)),
                NOW);

        assertThat(findings).hasSize(1);
        assertThat(findings.get(0).type()).isEqualTo(DivergenceType.CONTRADICTORY);

        // With default costs a HYPOTHETICAL agent belief is repaired by TELL, never ASK --
        // which is why the PDDLGen client asks the human about TELL/CONFIRM acts too.
        GroundingDecision decision = new CostAwareGroundingPolicy(properties, relations)
                .decide(findings.get(0), GroundingContext.of(NOW, properties.maxBudget()));
        assertThat(decision.actType()).isEqualTo(GroundingActType.TELL);
    }

    @Test
    void differentActionsNeverInteract() {
        RelationMetadataService relations = TestRelationMetadata.empty();
        relations.declare("requires", false, "does_not_require");
        DivergenceDetector detector = new DivergenceDetector(DivergenceDetectorTest.defaultProperties(), relations);

        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "does_not_require", BeliefType.HYPOTHETICAL);
        Belief human = Belief.builder()
                .entityId("bw").subject("put-down").relation("requires").value("clear").confidence(0.9)
                .status(BeliefStatus.ACTIVE).beliefType(BeliefType.FACT).perspective(BeliefPerspective.HUMAN_MODEL)
                .sourceStatement("test").validFrom(NOW).build();

        assertThat(detector.detect(List.of(agent), List.of(human), NOW)).isEmpty();
    }

    private static Belief belief(BeliefPerspective perspective, String relation, BeliefType type) {
        return Belief.builder()
                .entityId("bw")
                .subject("pick-up")
                .relation(relation)
                .value("clear")
                .confidence(0.9)
                .status(BeliefStatus.ACTIVE)
                .beliefType(type)
                .perspective(perspective)
                .sourceStatement("test")
                .validFrom(NOW)
                .build();
    }
}
