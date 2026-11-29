package com.beliefdb.api.dto;

/** Mark a belief as verified by the human, optionally with an explicit calibrated confidence. */
public record GroundBeliefRequest(Double confidence) {
}
