package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;

public record RevisionResult(
        Belief belief,
        RevisionAction action,
        RevisionStrategyType strategy,
        String message
) {
}
