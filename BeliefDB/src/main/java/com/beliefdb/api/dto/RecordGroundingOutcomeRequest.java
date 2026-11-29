package com.beliefdb.api.dto;

import com.beliefdb.domain.GroundingOutcome;
import jakarta.validation.constraints.NotNull;

/**
 * A human's response to a grounding act. For HUMAN_CORRECTED, a caller that has
 * already structured the correction (e.g. "the human's own side of a paired-relation
 * divergence was right") passes {@code correctedRelation}/{@code correctedValue};
 * otherwise the free-text {@code statement} becomes the corrected value.
 *
 * <p>{@code supersede} (default false = legacy behaviour): when true, a HUMAN_CONFIRMED
 * outcome is written as an explicit correction under the correction-gated strategy, so
 * the confirmed belief replaces a contradicting active human belief instead of being
 * kept aside as a conflict by the weighted strategy.
 */
public record RecordGroundingOutcomeRequest(
        @NotNull GroundingOutcome outcome,
        String statement,
        String correctedRelation,
        String correctedValue,
        Boolean supersede
) {
}
