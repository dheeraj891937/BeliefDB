package com.beliefdb.domain;

public enum GroundingActStatus {
    /** Created and, for non-silent acts, awaiting a human outcome. */
    PLANNED,
    /** Outcome recorded (or silent act closed immediately). */
    CLOSED
}
