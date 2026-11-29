package com.beliefdb.service;

import com.beliefdb.api.dto.BeliefStatsResponse;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.ConflictStatus;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class BeliefStatsService {
    private final BeliefRepository beliefRepository;
    private final BeliefConflictRepository conflictRepository;

    public BeliefStatsService(BeliefRepository beliefRepository, BeliefConflictRepository conflictRepository) {
        this.beliefRepository = beliefRepository;
        this.conflictRepository = conflictRepository;
    }

    @Transactional(readOnly = true)
    public BeliefStatsResponse stats() {
        long active = beliefRepository.countByStatus(BeliefStatus.ACTIVE);
        long archived = beliefRepository.countByStatus(BeliefStatus.ARCHIVED);
        long conflicting = beliefRepository.countByStatus(BeliefStatus.CONFLICTING);
        long rejected = beliefRepository.countByStatus(BeliefStatus.REJECTED);
        long openConflicts = conflictRepository.countByStatus(ConflictStatus.OPEN);
        return new BeliefStatsResponse(
                beliefRepository.count(),
                active,
                archived,
                conflicting,
                rejected,
                openConflicts,
                beliefRepository.averageConfidence()
        );
    }
}
