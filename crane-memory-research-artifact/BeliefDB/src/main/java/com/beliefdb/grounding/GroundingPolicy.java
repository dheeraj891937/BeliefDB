package com.beliefdb.grounding;

/**
 * Strategy interface for grounding-act selection. The shipped implementation is a
 * deterministic cost/benefit rule; research-derived policies (learned, Bayesian,
 * calibrated) plug in here without touching detection, persistence, or the API.
 */
public interface GroundingPolicy {
    GroundingDecision decide(DivergenceFinding finding, GroundingContext context);
}
