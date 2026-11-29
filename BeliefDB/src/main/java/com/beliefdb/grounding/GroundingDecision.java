package com.beliefdb.grounding;

import com.beliefdb.domain.GroundingActType;

/**
 * The policy's verdict for one divergence, with the full economic trace so the
 * decision is auditable: why this act, what it was expected to buy, what it cost.
 */
public record GroundingDecision(
        GroundingActType actType,
        double severity,
        double expectedCostOfSilence,
        double expectedBenefit,
        double interruptionCost,
        double netUtility,
        String reason
) {
    public boolean isInterruption() {
        return actType != GroundingActType.SILENT;
    }
}
