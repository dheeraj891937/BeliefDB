package com.beliefdb.api.dto;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.BeliefEvidence;
import com.beliefdb.domain.BeliefRevision;

import java.util.List;
import java.util.UUID;

public record ExplanationResponse(
        UUID beliefId,
        String answer,
        BeliefResponse belief,
        BeliefResponse previousBelief,
        double confidence,
        List<EvidenceResponse> evidence,
        List<RevisionResponse> revisions,
        List<ConflictResponse> conflicts
) {
    public static ExplanationResponse from(
            Belief belief,
            List<BeliefEvidence> evidence,
            List<BeliefRevision> revisions,
            List<BeliefConflict> conflicts
    ) {
        Belief previous = belief.getParentBelief();
        return new ExplanationResponse(
                belief.getId(),
                buildAnswer(belief, evidence, revisions, conflicts),
                BeliefResponse.from(belief),
                previous == null ? null : BeliefResponse.from(previous),
                belief.getConfidence(),
                evidence.stream().map(EvidenceResponse::from).toList(),
                revisions.stream().map(RevisionResponse::from).toList(),
                conflicts.stream().map(ConflictResponse::from).toList()
        );
    }

    private static String buildAnswer(
            Belief belief,
            List<BeliefEvidence> evidence,
            List<BeliefRevision> revisions,
            List<BeliefConflict> conflicts
    ) {
        String reason = revisions.isEmpty()
                ? "It was directly asserted and no later revision has been recorded."
                : revisions.get(revisions.size() - 1).getReason();
        return "BeliefDB believes entity '%s' has relation '%s' with value '%s' at confidence %.2f. %s Evidence count: %d. Conflict count: %d."
                .formatted(
                        belief.getEntityId(),
                        belief.getRelation(),
                        belief.getValue(),
                        belief.getConfidence(),
                        reason,
                        evidence.size(),
                        conflicts.size()
                );
    }
}
