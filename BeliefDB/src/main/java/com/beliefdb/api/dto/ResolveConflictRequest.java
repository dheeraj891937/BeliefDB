package com.beliefdb.api.dto;

import java.util.UUID;

public record ResolveConflictRequest(
        UUID winningBeliefId,
        String reason
) {
}
