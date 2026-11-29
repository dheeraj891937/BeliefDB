package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;

import java.time.Instant;
import java.util.List;

/**
 * Compares two perspectives' belief sets and reports gaps between them. Extracted
 * as an interface so the grounding policy/orchestration can depend on "something
 * that finds divergences" rather than the concrete detection strategy -- a future
 * version can swap in a smarter/learned detector without touching
 * {@code GroundingService}.
 */
public interface ContradictionDetector {
    List<DivergenceFinding> detect(List<Belief> agentBeliefs, List<Belief> humanModelBeliefs, Instant now);
}
