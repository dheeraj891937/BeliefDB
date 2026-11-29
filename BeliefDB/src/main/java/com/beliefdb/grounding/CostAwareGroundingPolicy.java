package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.GroundingActType;
import com.beliefdb.revision.RelationMetadataService;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;

/**
 * Value-of-information grounding policy.
 *
 * <p>Core rule: repair a belief gap only when the expected cost of leaving it
 * unrepaired exceeds the interaction cost of repairing it, and pick the cheapest
 * act whose evidential situation fits:
 *
 * <pre>
 * expectedCostOfSilence = P(gap is real) * severity * taskRelevance
 * benefit(TELL)    = ECS * agentConfidence          (telling only helps if the agent is right)
 * benefit(ASK)     = ECS * (0.4 + 0.6 * uncertainty) (asking helps most when the agent is unsure)
 * benefit(CONFIRM) = ECS * (0.5 + 0.5 * agentConfidence)
 * pick argmax( benefit(a) - cost(a) ); SILENT if no act clears the threshold
 * </pre>
 *
 * <p>An interruption budget (token bucket over a sliding window) caps how often the
 * human may be interrupted; only gaps above a critical expected cost may override
 * an exhausted budget.
 */
@Component
public class CostAwareGroundingPolicy implements GroundingPolicy {
    private final GroundingProperties properties;
    private final RelationMetadataService relationMetadataService;

    public CostAwareGroundingPolicy(GroundingProperties properties, RelationMetadataService relationMetadataService) {
        this.properties = properties;
        this.relationMetadataService = relationMetadataService;
    }

    @Override
    public GroundingDecision decide(DivergenceFinding finding, GroundingContext context) {
        Belief agent = finding.agentBelief();
        Belief human = finding.humanBelief();

        double severity = severity(agent);
        double relevance = taskRelevance(agent, human, context.now());
        double pGap = gapProbability(finding);
        double expectedCostOfSilence = clamp01(pGap * severity * relevance);
        double uncertainty = 1.0 - Math.abs(2.0 * agent.getConfidence() - 1.0);

        GroundingActType bestAct = GroundingActType.SILENT;
        double bestBenefit = 0.0;
        double bestCost = 0.0;
        double bestNet = Double.NEGATIVE_INFINITY;

        for (GroundingActType candidate : candidateActs(finding)) {
            double benefit = switch (candidate) {
                case TELL -> expectedCostOfSilence * agent.getConfidence();
                case ASK -> expectedCostOfSilence * (0.4 + 0.6 * uncertainty);
                case CONFIRM -> expectedCostOfSilence * (0.5 + 0.5 * agent.getConfidence());
                case SILENT -> 0.0;
            };
            double cost = actCost(candidate);
            double net = benefit - cost;
            if (net > bestNet) {
                bestAct = candidate;
                bestBenefit = benefit;
                bestCost = cost;
                bestNet = net;
            }
        }

        if (bestNet <= properties.minNetUtility()) {
            return silent(severity, expectedCostOfSilence,
                    "Expected benefit (%.3f) does not justify interrupting the human (cheapest viable act costs %.3f)."
                            .formatted(bestBenefit, bestCost));
        }

        if (bestCost > context.remainingBudget() && expectedCostOfSilence < properties.criticalExpectedCost()) {
            return silent(severity, expectedCostOfSilence,
                    "Interaction budget exhausted (%.3f remaining, act costs %.3f) and the gap is not critical (ECS %.3f < %.3f)."
                            .formatted(context.remainingBudget(), bestCost, expectedCostOfSilence, properties.criticalExpectedCost()));
        }

        return new GroundingDecision(
                bestAct,
                severity,
                expectedCostOfSilence,
                bestBenefit,
                bestCost,
                bestNet,
                "%s selected: expected cost of silence %.3f, benefit %.3f, interruption cost %.3f, net utility %.3f."
                        .formatted(bestAct, expectedCostOfSilence, bestBenefit, bestCost, bestNet)
        );
    }

    /**
     * CONTRADICTORY and STALE_GROUNDING gaps are repaired by correcting (TELL) or
     * resolving uncertainty (ASK). UNGROUNDED assumptions are surfaced by informing
     * (TELL) or cheaply verifying (CONFIRM).
     */
    private static GroundingActType[] candidateActs(DivergenceFinding finding) {
        return switch (finding.type()) {
            case CONTRADICTORY, STALE_GROUNDING -> new GroundingActType[]{GroundingActType.TELL, GroundingActType.ASK};
            case UNGROUNDED -> new GroundingActType[]{GroundingActType.TELL, GroundingActType.CONFIRM};
        };
    }

    /**
     * P(the gap is real). For contradictions both sides must actually hold their
     * belief, so confidences multiply. For ungrounded assumptions the human side is
     * unknown; 0.6 is the prior that the human does not already know.
     */
    private static double gapProbability(DivergenceFinding finding) {
        double agentConfidence = finding.agentBelief().getConfidence();
        return switch (finding.type()) {
            case CONTRADICTORY -> agentConfidence * finding.humanBelief().getConfidence();
            case STALE_GROUNDING -> agentConfidence * Math.max(0.5, finding.humanBelief().getConfidence());
            case UNGROUNDED -> agentConfidence * 0.6;
        };
    }

    /**
     * How much damage an unrepaired gap of this kind can do: facts outrank opinions
     * and hypotheticals; exclusive relations (single-valued truths) get a bump.
     */
    private double severity(Belief agentBelief) {
        double base = switch (agentBelief.getBeliefType()) {
            case FACT -> 1.0;
            case INTENTION -> 0.80;
            case OPINION -> 0.60;
            case UNCERTAIN -> 0.45;
            case HYPOTHETICAL -> 0.30;
        };
        if (relationMetadataService.isExclusiveRelation(agentBelief.getRelation())) {
            base = Math.min(1.0, base * 1.15);
        }
        return base;
    }

    /**
     * Gaps on recently touched beliefs matter; gaps on dormant ones decay with a
     * configurable half-life, floored so nothing becomes fully invisible.
     */
    private double taskRelevance(Belief agentBelief, Belief humanBelief, Instant now) {
        Instant lastTouched = latest(
                agentBelief.getUpdatedAt() != null ? agentBelief.getUpdatedAt() : agentBelief.getValidFrom(),
                humanBelief == null ? null
                        : (humanBelief.getUpdatedAt() != null ? humanBelief.getUpdatedAt() : humanBelief.getValidFrom())
        );
        if (lastTouched == null || now == null || !lastTouched.isBefore(now)) {
            return 1.0;
        }
        double ageHours = Duration.between(lastTouched, now).toMillis() / 3_600_000.0;
        double relevance = Math.pow(2.0, -ageHours / properties.relevanceHalfLifeHours());
        return Math.max(0.15, relevance);
    }

    private double actCost(GroundingActType actType) {
        return switch (actType) {
            case ASK -> properties.askCost();
            case TELL -> properties.tellCost();
            case CONFIRM -> properties.confirmCost();
            case SILENT -> 0.0;
        };
    }

    private static GroundingDecision silent(double severity, double expectedCostOfSilence, String reason) {
        return new GroundingDecision(GroundingActType.SILENT, severity, expectedCostOfSilence, 0.0, 0.0, 0.0, reason);
    }

    private static Instant latest(Instant a, Instant b) {
        if (a == null) {
            return b;
        }
        if (b == null) {
            return a;
        }
        return a.isAfter(b) ? a : b;
    }

    private static double clamp01(double value) {
        return Math.max(0.0, Math.min(1.0, value));
    }
}
