package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.ParsedBelief;

public interface RevisionStrategy {
    RevisionStrategyType type();

    RevisionDecision decide(Belief existingBelief, ParsedBelief candidate, RevisionContext context);
}
