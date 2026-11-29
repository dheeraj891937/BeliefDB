package com.beliefdb.service;

import com.beliefdb.domain.AuditEventType;
import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.BeliefRevision;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.ConflictStatus;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefRepository;
import com.beliefdb.repository.BeliefRevisionRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.UUID;

@Service
public class ConflictResolutionService {
    private final BeliefConflictRepository conflictRepository;
    private final BeliefRepository beliefRepository;
    private final BeliefRevisionRepository revisionRepository;
    private final AuditLogService auditLogService;

    public ConflictResolutionService(
            BeliefConflictRepository conflictRepository,
            BeliefRepository beliefRepository,
            BeliefRevisionRepository revisionRepository,
            AuditLogService auditLogService
    ) {
        this.conflictRepository = conflictRepository;
        this.beliefRepository = beliefRepository;
        this.revisionRepository = revisionRepository;
        this.auditLogService = auditLogService;
    }

    @Transactional
    public ConflictResolutionResult resolve(UUID conflictId, UUID winningBeliefId, String reason) {
        BeliefConflict conflict = conflictRepository.findById(conflictId)
                .orElseThrow(() -> new ConflictNotFoundException(conflictId));
        if (conflict.getStatus() == ConflictStatus.RESOLVED) {
            throw new IllegalArgumentException("Conflict is already resolved: " + conflictId);
        }

        Belief beliefA = conflict.getBeliefA();
        Belief beliefB = conflict.getBeliefB();
        Belief winner = selectWinner(winningBeliefId, beliefA, beliefB);
        Belief loser = winner.getId().equals(beliefA.getId()) ? beliefB : beliefA;

        double previousWinnerConfidence = winner.getConfidence();
        winner.activate();
        if (loser.getStatus() != BeliefStatus.ARCHIVED) {
            loser.archive(Instant.now());
        }

        beliefRepository.save(loser);
        Belief savedWinner = beliefRepository.save(winner);
        conflict.resolve(reason);
        BeliefConflict savedConflict = conflictRepository.save(conflict);
        revisionRepository.save(new BeliefRevision(
                savedWinner,
                loser,
                RevisionAction.RESOLVE_CONFLICT,
                RevisionStrategyType.MANUAL,
                previousWinnerConfidence,
                savedWinner.getConfidence(),
                reason == null || reason.isBlank()
                        ? "Manual conflict resolution selected the winning belief."
                        : reason.trim()
        ));
        auditLogService.record(
                savedWinner,
                AuditEventType.CONFLICT_RESOLVED,
                "Manual conflict resolution selected the winning belief.",
                "{\"conflictId\":\"%s\",\"archivedBeliefId\":\"%s\"}".formatted(conflict.getId(), loser.getId())
        );

        return new ConflictResolutionResult(savedConflict, savedWinner, loser);
    }

    private static Belief selectWinner(UUID winningBeliefId, Belief beliefA, Belief beliefB) {
        if (winningBeliefId == null) {
            return beliefA.getConfidence() >= beliefB.getConfidence() ? beliefA : beliefB;
        }
        if (winningBeliefId.equals(beliefA.getId())) {
            return beliefA;
        }
        if (winningBeliefId.equals(beliefB.getId())) {
            return beliefB;
        }
        throw new IllegalArgumentException("Winning belief must be one side of the conflict.");
    }

    public record ConflictResolutionResult(
            BeliefConflict conflict,
            Belief winner,
            Belief archived
    ) {
    }
}
