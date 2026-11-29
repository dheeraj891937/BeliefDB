package com.beliefdb.domain;

/**
 * The repair move the grounding policy selects for a divergence.
 */
public enum GroundingActType {
    /** Request information from the human because the agent is uncertain. */
    ASK,
    /** Correct or inform the human because the agent is confident. */
    TELL,
    /** Cheaply verify an assumption the agent is acting on. */
    CONFIRM,
    /** Deliberately do nothing; the gap does not justify an interruption. */
    SILENT
}
