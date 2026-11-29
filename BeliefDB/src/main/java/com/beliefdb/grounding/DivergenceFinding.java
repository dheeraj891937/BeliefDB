package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.DivergenceType;

/**
 * A detected (not yet persisted) gap between an AGENT_WORLD belief and the
 * corresponding HUMAN_MODEL belief. {@code humanBelief} is null for UNGROUNDED gaps.
 */
public record DivergenceFinding(
        DivergenceType type,
        Belief agentBelief,
        Belief humanBelief,
        String reason
) {
}
