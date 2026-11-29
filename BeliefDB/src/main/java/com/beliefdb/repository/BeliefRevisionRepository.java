package com.beliefdb.repository;

import com.beliefdb.domain.BeliefRevision;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface BeliefRevisionRepository extends JpaRepository<BeliefRevision, UUID> {
    List<BeliefRevision> findByBelief_IdOrderByCreatedAtAsc(UUID beliefId);

    List<BeliefRevision> findByPreviousBelief_IdOrderByCreatedAtAsc(UUID previousBeliefId);
}
