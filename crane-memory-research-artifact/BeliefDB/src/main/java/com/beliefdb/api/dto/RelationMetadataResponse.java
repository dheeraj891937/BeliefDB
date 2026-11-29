package com.beliefdb.api.dto;

import com.beliefdb.domain.RelationMetadata;

public record RelationMetadataResponse(
        String relation,
        boolean exclusive,
        String pairedRelation
) {
    public static RelationMetadataResponse from(RelationMetadata metadata) {
        return new RelationMetadataResponse(metadata.getRelation(), metadata.isExclusive(), metadata.getPairedRelation());
    }
}
