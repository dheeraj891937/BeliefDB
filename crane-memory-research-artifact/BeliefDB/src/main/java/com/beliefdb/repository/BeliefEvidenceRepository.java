package com.beliefdb.repository;

import com.beliefdb.domain.BeliefEvidence;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface BeliefEvidenceRepository extends JpaRepository<BeliefEvidence, UUID> {
    List<BeliefEvidence> findByBelief_IdOrderByObservedAtAsc(UUID beliefId);
}
