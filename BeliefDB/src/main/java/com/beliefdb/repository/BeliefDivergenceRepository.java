package com.beliefdb.repository;

import com.beliefdb.domain.BeliefDivergence;
import com.beliefdb.domain.DivergenceStatus;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Collection;
import java.util.List;
import java.util.UUID;

public interface BeliefDivergenceRepository extends JpaRepository<BeliefDivergence, UUID> {
    List<BeliefDivergence> findByEntityIdAndStatusInOrderByExpectedCostDesc(
            String entityId,
            Collection<DivergenceStatus> statuses
    );

    List<BeliefDivergence> findByEntityIdOrderByDetectedAtDesc(String entityId);

    List<BeliefDivergence> findByStatusOrderByDetectedAtDesc(DivergenceStatus status);

    long countByEntityIdAndStatus(String entityId, DivergenceStatus status);
}
