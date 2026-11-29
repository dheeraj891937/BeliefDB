package com.beliefdb.domain;

public enum RevisionAction {
    CREATE_NEW,
    REINFORCE_EXISTING,
    SUPERSEDE_EXISTING,
    RECORD_CONTRADICTION,
    REJECT_CANDIDATE,
    RESOLVE_CONFLICT
}
