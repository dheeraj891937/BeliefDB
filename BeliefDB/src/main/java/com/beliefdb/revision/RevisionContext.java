package com.beliefdb.revision;

import java.time.Instant;

public record RevisionContext(Instant observedAt) {
    public static RevisionContext now() {
        return new RevisionContext(Instant.now());
    }
}
