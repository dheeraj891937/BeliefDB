package com.beliefdb.repository;

import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.ConflictStatus;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface BeliefConflictRepository extends JpaRepository<BeliefConflict, UUID> {
    List<BeliefConflict> findByStatusOrderByCreatedAtDesc(ConflictStatus status);

    List<BeliefConflict> findByBeliefA_IdOrBeliefB_IdOrderByCreatedAtDesc(UUID beliefAId, UUID beliefBId);

    long countByStatus(ConflictStatus status);

    List<BeliefConflict> findByStatusAndBeliefA_EntityIdOrderByCreatedAtAsc(ConflictStatus status, String entityId);
}
