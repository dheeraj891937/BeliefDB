package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.DivergenceType;
import com.beliefdb.revision.RelationMetadataService;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

/**
 * Compares the agent's world model with its model of the human and reports gaps.
 *
 * <p>Pure logic over belief lists so it can be exercised without Spring or a database.
 * Three gap classes:
 * <ul>
 *   <li>CONTRADICTORY: both sides hold active, contradicting values.</li>
 *   <li>STALE_GROUNDING: contradiction where the human's belief was grounded before
 *       the agent's belief became valid — reality moved after the last sync.</li>
 *   <li>UNGROUNDED: the agent holds an exclusive-relation belief the human model
 *       knows nothing about, and it was not grounded recently.</li>
 * </ul>
 *
 * <p>Comparisons are subject-scoped: two beliefs about different subjects (e.g.
 * "crane.can_lift" vs "hand.can_lift") never interact even if they share a relation.
 * Beliefs with no subject (the original single-entity use case) are compared as
 * before -- both sides having a null subject counts as a match.
 */
@Component
public class DivergenceDetector implements ContradictionDetector {
    private final GroundingProperties properties;
    private final RelationMetadataService relationMetadataService;

    public DivergenceDetector(GroundingProperties properties, RelationMetadataService relationMetadataService) {
        this.properties = properties;
        this.relationMetadataService = relationMetadataService;
    }

    @Override
    public List<DivergenceFinding> detect(List<Belief> agentBeliefs, List<Belief> humanModelBeliefs, Instant now) {
        List<DivergenceFinding> findings = new ArrayList<>();
        for (Belief agentBelief : agentBeliefs) {
            if (!agentBelief.isActive()) {
                continue;
            }
            boolean relationCoveredByHumanModel = false;
            for (Belief humanBelief : humanModelBeliefs) {
                if (!humanBelief.isActive() || !sameSubject(agentBelief, humanBelief)) {
                    continue;
                }
                if (sharesRelationFamily(agentBelief, humanBelief)) {
                    relationCoveredByHumanModel = true;
                }
                if (relationMetadataService.isContradiction(agentBelief, humanBelief)) {
                    findings.add(contradictionFinding(agentBelief, humanBelief));
                }
            }
            if (!relationCoveredByHumanModel && shouldFlagUngrounded(agentBelief, now)) {
                findings.add(new DivergenceFinding(
                        DivergenceType.UNGROUNDED,
                        agentBelief,
                        null,
                        "Agent holds '%s = %s' but nothing about relation '%s' was ever established with the human."
                                .formatted(agentBelief.getRelation(), agentBelief.getValue(), agentBelief.getRelation())
                ));
            }
        }
        return findings;
    }

    private DivergenceFinding contradictionFinding(Belief agentBelief, Belief humanBelief) {
        boolean groundedBeforeAgentChanged = humanBelief.getGroundedAt() != null
                && agentBelief.getValidFrom() != null
                && humanBelief.getGroundedAt().isBefore(agentBelief.getValidFrom());
        if (groundedBeforeAgentChanged) {
            return new DivergenceFinding(
                    DivergenceType.STALE_GROUNDING,
                    agentBelief,
                    humanBelief,
                    "Human last synced on '%s = %s' but the agent's belief moved to '%s' afterwards."
                            .formatted(humanBelief.getRelation(), humanBelief.getValue(), agentBelief.getValue())
            );
        }
        return new DivergenceFinding(
                DivergenceType.CONTRADICTORY,
                agentBelief,
                humanBelief,
                "Agent believes '%s = %s' while the human appears to believe '%s = %s'."
                        .formatted(
                                agentBelief.getRelation(), agentBelief.getValue(),
                                humanBelief.getRelation(), humanBelief.getValue()
                        )
        );
    }

    private boolean shouldFlagUngrounded(Belief agentBelief, Instant now) {
        if (!relationMetadataService.isExclusiveRelation(agentBelief.getRelation())) {
            return false;
        }
        if (agentBelief.getGroundedAt() == null) {
            return true;
        }
        Duration sinceGrounding = Duration.between(agentBelief.getGroundedAt(), now);
        return sinceGrounding.toMillis() > (long) (properties.groundingFreshnessHours() * 3_600_000L);
    }

    private boolean sharesRelationFamily(Belief agentBelief, Belief humanBelief) {
        return relationMetadataService.relatedRelations(agentBelief.getRelation()).contains(humanBelief.getRelation());
    }

    private static boolean sameSubject(Belief a, Belief b) {
        return Objects.equals(a.getNormalizedSubject(), b.getNormalizedSubject());
    }
}
