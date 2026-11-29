package com.beliefdb.domain;

public enum GroundingOutcome {
    /** Human agreed with the agent's belief; the pair becomes common ground. */
    HUMAN_CONFIRMED,
    /** Human corrected the agent; the correction revises both perspectives. */
    HUMAN_CORRECTED,
    /** Human could not resolve the gap; divergence stays open. */
    HUMAN_UNSURE,
    /** No answer; divergence stays open. */
    NO_RESPONSE
}
