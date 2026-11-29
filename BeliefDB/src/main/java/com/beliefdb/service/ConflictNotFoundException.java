package com.beliefdb.service;

import java.util.UUID;

public class ConflictNotFoundException extends RuntimeException {
    public ConflictNotFoundException(UUID id) {
        super("Belief conflict not found: " + id);
    }
}
