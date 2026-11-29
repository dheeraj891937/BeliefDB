package com.beliefdb.api.dto;

import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.RevisionStrategyType;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.time.Instant;

/**
 * Ingests an already-structured belief, bypassing HeuristicBeliefParser entirely.
 * Deliberately carries no relation-semantics fields (exclusive/pairedRelation) --
 * a caller that extracts facts (e.g. an external LLM belief parser) has no business
 * deciding contradiction rules; those are declared independently via
 * {@code PUT /api/v1/relations/{relation}} or auto-registered as non-exclusive on
 * first use.
 */
public record StructuredIngestBeliefRequest(
        @NotBlank String entityId,
        String entityType,
        String subject,
        @NotBlank String relation,
        @NotBlank String value,
        double confidence,
        @NotNull BeliefPerspective perspective,
        BeliefType beliefType,
        String evidenceSummary,
        String conversationId,
        @NotBlank String sourceStatement,
        /* When the statement was made (e.g. an earlier session); defaults to now. */
        Instant observedAt,
        /* The source text explicitly presents this claim as correcting an earlier one. */
        Boolean correction,
        /* Revision strategy for contradictions; defaults to WEIGHTED. */
        RevisionStrategyType revisionStrategy
) {
    public String entityTypeOrDefault() {
        return entityType == null || entityType.isBlank() ? "DOMAIN" : entityType;
    }

    public Instant observedAtOrNow() {
        return observedAt == null ? Instant.now() : observedAt;
    }

    public boolean isCorrection() {
        return Boolean.TRUE.equals(correction);
    }

    public BeliefType beliefTypeOrDefault() {
        return beliefType == null ? BeliefType.FACT : beliefType;
    }
}
