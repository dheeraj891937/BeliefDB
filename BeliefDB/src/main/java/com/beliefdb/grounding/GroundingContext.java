package com.beliefdb.grounding;

import java.time.Instant;

/**
 * Interaction state the policy decides under: the clock and how much of the
 * human's attention budget remains in the current window.
 */
public record GroundingContext(Instant now, double remainingBudget) {
    public static GroundingContext of(Instant now, double remainingBudget) {
        return new GroundingContext(now, Math.max(0.0, remainingBudget));
    }
}
