package com.beliefdb.repository;

import com.beliefdb.domain.RelationMetadata;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface RelationMetadataRepository extends JpaRepository<RelationMetadata, String> {
    List<RelationMetadata> findByPairedRelation(String pairedRelation);
}
