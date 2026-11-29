package com.beliefdb.query;

import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;

import java.time.Instant;

public record BeliefSearchCriteria(
        String entityId,
        String relation,
        BeliefStatus status,
        BeliefType beliefType,
        Double minConfidence,
        Instant createdAfter,
        Instant createdBefore
) {
}
