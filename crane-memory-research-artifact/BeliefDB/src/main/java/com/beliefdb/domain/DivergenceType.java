package com.beliefdb.domain;

/**
 * Classification of a gap between the agent's world model and its model of the human.
 */
public enum DivergenceType {
    /** Agent and human hold contradicting values for the same or related relation. */
    CONTRADICTORY,
    /** Agent holds a task-relevant belief that was never established with the human. */
    UNGROUNDED,
    /** The pair was once grounded, but the agent's belief changed after grounding. */
    STALE_GROUNDING
}
