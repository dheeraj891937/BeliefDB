package com.beliefdb.api.dto;

import com.beliefdb.domain.GroundingAct;

public record GroundingExplanationResponse(
        GroundingActResponse act,
        DivergenceResponse divergence,
        BeliefResponse agentBelief,
        BeliefResponse humanBelief
) {
    public static GroundingExplanationResponse from(GroundingAct act) {
        return new GroundingExplanationResponse(
                GroundingActResponse.from(act),
                DivergenceResponse.from(act.getDivergence()),
                BeliefResponse.from(act.getDivergence().getAgentBelief()),
                act.getDivergence().getHumanBelief() == null
                        ? null
                        : BeliefResponse.from(act.getDivergence().getHumanBelief())
        );
    }
}
