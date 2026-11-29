package com.beliefdb.api.dto;

import com.beliefdb.domain.GroundingOutcome;
import jakarta.validation.constraints.NotNull;

/**
 * A human's response to a grounding act. For HUMAN_CORRECTED, a caller that has
 * already structured the correction (e.g. "the human's own side of a paired-relation
 * divergence was right") passes {@code correctedRelation}/{@code correctedValue};
 * otherwise the free-text {@code statement} becomes the corrected value.
 */
public record RecordGroundingOutcomeRequest(
        @NotNull GroundingOutcome outcome,
        String statement,
        String correctedRelation,
        String correctedValue
) {
}
