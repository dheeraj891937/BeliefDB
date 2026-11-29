package com.beliefdb.service;

import java.util.UUID;

public class GroundingActNotFoundException extends RuntimeException {
    public GroundingActNotFoundException(UUID id) {
        super("Grounding act not found: " + id);
    }
}
