package com.beliefdb.service;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.ConflictStatus;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefRepository;
import com.beliefdb.repository.BeliefRevisionRepository;
import org.junit.jupiter.api.Test;

import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class ConflictResolutionServiceTest {
    private final BeliefConflictRepository conflictRepository = mock(BeliefConflictRepository.class);
    private final BeliefRepository beliefRepository = mock(BeliefRepository.class);
    private final BeliefRevisionRepository revisionRepository = mock(BeliefRevisionRepository.class);
    private final AuditLogService auditLogService = mock(AuditLogService.class);
    private final ConflictResolutionService service = new ConflictResolutionService(
            conflictRepository,
            beliefRepository,
            revisionRepository,
            auditLogService
    );

    @Test
    void resolvesConflictByActivatingWinnerAndArchivingLoser() {
        Belief oldPreference = belief("Java", 0.91, BeliefStatus.ACTIVE);
        Belief newPreference = belief("Rust", 0.88, BeliefStatus.CONFLICTING);
        BeliefConflict conflict = new BeliefConflict(
                oldPreference,
                newPreference,
                ConflictStatus.OPEN,
                "Comparable confidence."
        );

        when(conflictRepository.findById(conflict.getId())).thenReturn(Optional.of(conflict));
        when(beliefRepository.save(any(Belief.class))).thenAnswer(invocation -> invocation.getArgument(0));
        when(conflictRepository.save(any(BeliefConflict.class))).thenAnswer(invocation -> invocation.getArgument(0));

        ConflictResolutionService.ConflictResolutionResult result = service.resolve(
                conflict.getId(),
                newPreference.getId(),
                "The user explicitly corrected their preference."
        );

        assertThat(result.winner().getId()).isEqualTo(newPreference.getId());
        assertThat(result.winner().getStatus()).isEqualTo(BeliefStatus.ACTIVE);
        assertThat(result.archived().getStatus()).isEqualTo(BeliefStatus.ARCHIVED);
        assertThat(result.conflict().getStatus()).isEqualTo(ConflictStatus.RESOLVED);
        verify(revisionRepository).save(org.mockito.ArgumentMatchers.argThat(
                revision -> revision.getAction() == RevisionAction.RESOLVE_CONFLICT
        ));
    }

    @Test
    void rejectsWinnerOutsideConflictPair() {
        Belief beliefA = belief("Java", 0.91, BeliefStatus.ACTIVE);
        Belief beliefB = belief("Rust", 0.88, BeliefStatus.CONFLICTING);
        BeliefConflict conflict = new BeliefConflict(beliefA, beliefB, ConflictStatus.OPEN, "Conflict.");

        when(conflictRepository.findById(conflict.getId())).thenReturn(Optional.of(conflict));

        assertThatThrownBy(() -> service.resolve(conflict.getId(), UUID.randomUUID(), "bad winner"))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("Winning belief");
    }

    private static Belief belief(String value, double confidence, BeliefStatus status) {
        return Belief.builder()
                .entityId("user")
                .entityType("USER")
                .relation("preferred_topic")
                .value(value)
                .confidence(confidence)
                .status(status)
                .beliefType(BeliefType.OPINION)
                .sourceStatement("Preference statement")
                .build();
    }
}
