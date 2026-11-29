package com.beliefdb.service;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.ConflictStatus;
import com.beliefdb.query.BeliefSearchCriteria;
import com.beliefdb.query.BeliefSpecifications;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefRepository;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

@Service
public class BeliefQueryService {
    private final BeliefRepository beliefRepository;
    private final BeliefConflictRepository conflictRepository;

    public BeliefQueryService(BeliefRepository beliefRepository, BeliefConflictRepository conflictRepository) {
        this.beliefRepository = beliefRepository;
        this.conflictRepository = conflictRepository;
    }

    @Transactional(readOnly = true)
    public Page<Belief> search(BeliefSearchCriteria criteria, Pageable pageable) {
        return beliefRepository.findAll(BeliefSpecifications.matching(criteria), pageable);
    }

    @Transactional(readOnly = true)
    public Belief get(UUID id) {
        return beliefRepository.findById(id)
                .orElseThrow(() -> new BeliefNotFoundException(id));
    }

    @Transactional(readOnly = true)
    public List<Belief> byEntity(String entityId) {
        return beliefRepository.findByEntityIdOrderByUpdatedAtDesc(entityId);
    }

    @Transactional(readOnly = true)
    public List<Belief> byEntityAsOf(String entityId, Instant asOf) {
        return beliefRepository.findEntityMemoryAsOf(entityId, asOf, BeliefStatus.REJECTED);
    }

    @Transactional(readOnly = true)
    public List<Belief> history(UUID beliefId) {
        Belief requested = get(beliefId);
        Belief root = requested;
        Set<UUID> visited = new HashSet<>();
        while (root.getParentBelief() != null && visited.add(root.getId())) {
            root = root.getParentBelief();
        }
        List<Belief> history = new ArrayList<>();
        appendHistory(root, history, new HashSet<>());
        return history;
    }

    @Transactional(readOnly = true)
    public List<BeliefConflict> conflicts(ConflictStatus status) {
        return conflictRepository.findByStatusOrderByCreatedAtDesc(status == null ? ConflictStatus.OPEN : status);
    }

    private void appendHistory(Belief belief, List<Belief> history, Set<UUID> visited) {
        if (!visited.add(belief.getId())) {
            return;
        }
        history.add(belief);
        List<Belief> children = beliefRepository.findByParentBelief_IdOrderByCreatedAtAsc(belief.getId());
        for (Belief child : children) {
            appendHistory(child, history, visited);
        }
    }
}
