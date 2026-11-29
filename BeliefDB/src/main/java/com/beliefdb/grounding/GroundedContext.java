package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.BeliefDivergence;

import java.time.Instant;
import java.util.List;

/**
 * A snapshot of everything a caller needs to ground a decision for one entity:
 * the active beliefs on both sides of the perspective split, plus whatever gaps
 * between them are still open. Composed by {@code GroundingService.groundedContext}
 * from repository calls that already exist individually.
 */
public record GroundedContext(
        String entityId,
        List<Belief> agentWorldBeliefs,
        List<Belief> humanModelBeliefs,
        List<BeliefDivergence> openDivergences,
        List<BeliefConflict> openHumanConflicts,
        Instant generatedAt
) {
}
