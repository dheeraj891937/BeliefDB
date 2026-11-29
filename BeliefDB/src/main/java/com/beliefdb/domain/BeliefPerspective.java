package com.beliefdb.domain;

/**
 * Whose epistemic state a belief row describes.
 *
 * <p>AGENT_WORLD: what the agent currently believes about the world/task.
 * HUMAN_MODEL: what the agent believes the human collaborator believes.
 * Common ground is derived, not stored: a belief pair is grounded when the
 * HUMAN_MODEL row matches the AGENT_WORLD row and carries a groundedAt timestamp.
 */
public enum BeliefPerspective {
    AGENT_WORLD,
    HUMAN_MODEL
}
