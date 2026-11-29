package com.beliefdb.repository;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.Collection;
import java.util.List;
import java.util.UUID;

public interface BeliefRepository extends JpaRepository<Belief, UUID>, JpaSpecificationExecutor<Belief> {
    List<Belief> findByEntityIdAndRelationAndStatus(String entityId, String relation, BeliefStatus status);

    List<Belief> findByEntityIdAndRelationInAndStatus(String entityId, Collection<String> relations, BeliefStatus status);

    List<Belief> findByEntityIdAndPerspectiveAndRelationInAndStatus(
            String entityId,
            BeliefPerspective perspective,
            Collection<String> relations,
            BeliefStatus status
    );

    List<Belief> findByEntityIdAndPerspectiveAndStatus(String entityId, BeliefPerspective perspective, BeliefStatus status);

    List<Belief> findByEntityIdOrderByUpdatedAtDesc(String entityId);

    List<Belief> findByParentBelief_IdOrderByCreatedAtAsc(UUID parentBeliefId);

    long countByStatus(BeliefStatus status);

    long countByEntityIdAndStatus(String entityId, BeliefStatus status);

    @Query("select coalesce(avg(b.confidence), 0.0) from Belief b")
    double averageConfidence();

    @Query("""
            select b
            from Belief b
            where b.entityId = :entityId
              and b.validFrom <= :asOf
              and (b.validTo is null or b.validTo > :asOf)
              and b.status <> :rejectedStatus
            order by b.relation asc, b.validFrom desc
            """)
    List<Belief> findEntityMemoryAsOf(
            @Param("entityId") String entityId,
            @Param("asOf") Instant asOf,
            @Param("rejectedStatus") BeliefStatus rejectedStatus
    );
}
