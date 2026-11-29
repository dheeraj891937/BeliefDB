package com.beliefdb.service;

import com.beliefdb.domain.AuditEventType;
import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefAuditEvent;
import com.beliefdb.repository.BeliefAuditEventRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Service
public class AuditLogService {
    private final BeliefAuditEventRepository auditEventRepository;

    public AuditLogService(BeliefAuditEventRepository auditEventRepository) {
        this.auditEventRepository = auditEventRepository;
    }

    @Transactional
    public void record(Belief belief, AuditEventType eventType, String summary, String metadataJson) {
        auditEventRepository.save(new BeliefAuditEvent(belief, eventType, "system", summary, metadataJson));
    }

    @Transactional(readOnly = true)
    public List<BeliefAuditEvent> forBelief(UUID beliefId) {
        return auditEventRepository.findByBelief_IdOrderByCreatedAtAsc(beliefId);
    }
}
