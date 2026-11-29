package com.beliefdb.api.dto;

public record RelationMetadataRequest(
        boolean exclusive,
        String pairedRelation
) {
}
