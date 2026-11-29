package com.beliefdb.service;

import java.util.UUID;

public class BeliefNotFoundException extends RuntimeException {
    public BeliefNotFoundException(UUID id) {
        super("Belief not found: " + id);
    }
}
