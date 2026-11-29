package com.beliefdb.parser;

public record ParseBeliefCommand(
        String statement,
        String entityId,
        String entityType,
        String conversationId
) {
}
