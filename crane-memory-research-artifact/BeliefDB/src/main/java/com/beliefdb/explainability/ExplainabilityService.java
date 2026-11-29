package com.beliefdb.explainability;

import com.beliefdb.api.dto.ExplanationResponse;
import com.beliefdb.domain.Belief;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefEvidenceRepository;
import com.beliefdb.repository.BeliefRevisionRepository;
import com.beliefdb.service.BeliefQueryService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Service
public class ExplainabilityService {
    private final BeliefQueryService beliefQueryService;
    private final BeliefEvidenceRepository evidenceRepository;
    private final BeliefRevisionRepository revisionRepository;
    private final BeliefConflictRepository conflictRepository;

    public ExplainabilityService(
            BeliefQueryService beliefQueryService,
            BeliefEvidenceRepository evidenceRepository,
            BeliefRevisionRepository revisionRepository,
            BeliefConflictRepository conflictRepository
    ) {
        this.beliefQueryService = beliefQueryService;
        this.evidenceRepository = evidenceRepository;
        this.revisionRepository = revisionRepository;
        this.conflictRepository = conflictRepository;
    }

    @Transactional(readOnly = true)
    public ExplanationResponse explain(UUID beliefId) {
        Belief belief = beliefQueryService.get(beliefId);
        return ExplanationResponse.from(
                belief,
                evidenceRepository.findByBelief_IdOrderByObservedAtAsc(beliefId),
                revisionRepository.findByBelief_IdOrderByCreatedAtAsc(beliefId),
                conflictRepository.findByBeliefA_IdOrBeliefB_IdOrderByCreatedAtDesc(beliefId, beliefId)
        );
    }
}
