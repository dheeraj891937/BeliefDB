package com.beliefdb.repository;

import com.beliefdb.domain.GroundingAct;
import com.beliefdb.domain.GroundingActType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

public interface GroundingActRepository extends JpaRepository<GroundingAct, UUID> {
    List<GroundingAct> findByDivergence_IdOrderByCreatedAtAsc(UUID divergenceId);

    @Query("""
            select a
            from GroundingAct a
            where a.divergence.entityId = :entityId
            order by a.createdAt desc
            """)
    List<GroundingAct> findByEntityId(@Param("entityId") String entityId);

    @Query("""
            select coalesce(sum(a.interruptionCost), 0.0)
            from GroundingAct a
            where a.divergence.entityId = :entityId
              and a.actType <> :silent
              and a.createdAt >= :since
            """)
    double interruptionCostSince(
            @Param("entityId") String entityId,
            @Param("since") Instant since,
            @Param("silent") GroundingActType silent
    );
}
