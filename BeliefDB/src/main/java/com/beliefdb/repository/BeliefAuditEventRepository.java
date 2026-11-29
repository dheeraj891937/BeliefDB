package com.beliefdb.repository;

import com.beliefdb.domain.BeliefAuditEvent;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface BeliefAuditEventRepository extends JpaRepository<BeliefAuditEvent, UUID> {
    List<BeliefAuditEvent> findByBelief_IdOrderByCreatedAtAsc(UUID beliefId);
}
