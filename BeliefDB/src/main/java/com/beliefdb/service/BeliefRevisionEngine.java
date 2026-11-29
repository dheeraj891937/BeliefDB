package com.beliefdb.service;

import com.beliefdb.domain.AuditEventType;
import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefEvidence;
import com.beliefdb.domain.BeliefRevision;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.ConflictStatus;
import com.beliefdb.domain.EvidencePolarity;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.ParsedBelief;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefEvidenceRepository;
import com.beliefdb.repository.BeliefRepository;
import com.beliefdb.repository.BeliefRevisionRepository;
import com.beliefdb.revision.RelationMetadataService;
import com.beliefdb.revision.RevisionContext;
import com.beliefdb.revision.RevisionDecision;
import com.beliefdb.revision.RevisionResult;
import com.beliefdb.revision.RevisionStrategy;
import com.beliefdb.revision.RevisionStrategyFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.Objects;

@Service
public class BeliefRevisionEngine {
    private final BeliefRepository beliefRepository;
    private final BeliefEvidenceRepository evidenceRepository;
    private final BeliefRevisionRepository revisionRepository;
    private final BeliefConflictRepository conflictRepository;
    private final RevisionStrategyFactory strategyFactory;
    private final AuditLogService auditLogService;
    private final RelationMetadataService relationMetadataService;

    public BeliefRevisionEngine(
            BeliefRepository beliefRepository,
            BeliefEvidenceRepository evidenceRepository,
            BeliefRevisionRepository revisionRepository,
            BeliefConflictRepository conflictRepository,
            RevisionStrategyFactory strategyFactory,
            AuditLogService auditLogService,
            RelationMetadataService relationMetadataService
    ) {
        this.beliefRepository = beliefRepository;
        this.evidenceRepository = evidenceRepository;
        this.revisionRepository = revisionRepository;
        this.conflictRepository = conflictRepository;
        this.strategyFactory = strategyFactory;
        this.auditLogService = auditLogService;
        this.relationMetadataService = relationMetadataService;
    }

    @Transactional
    public RevisionResult revise(ParsedBelief parsedBelief, RevisionStrategyType strategyType) {
        return revise(parsedBelief, strategyType, BeliefPerspective.AGENT_WORLD);
    }

    @Transactional
    public RevisionResult revise(ParsedBelief parsedBelief, RevisionStrategyType strategyType, BeliefPerspective perspective) {
        BeliefPerspective resolvedPerspective = perspective == null ? BeliefPerspective.AGENT_WORLD : perspective;
        RevisionStrategy strategy = strategyFactory.get(strategyType);
        String normalizedCandidateSubject = parsedBelief.subject() == null ? null : Belief.normalize(parsedBelief.subject());
        List<Belief> relatedActiveBeliefs = beliefRepository.findByEntityIdAndPerspectiveAndRelationInAndStatus(
                parsedBelief.entityId(),
                resolvedPerspective,
                relationMetadataService.relatedRelations(parsedBelief.relation()),
                BeliefStatus.ACTIVE
        ).stream()
                .filter(existing -> Objects.equals(existing.getNormalizedSubject(), normalizedCandidateSubject))
                .toList();

        for (Belief existing : relatedActiveBeliefs) {
            if (existing.getRelation().equals(parsedBelief.relation()) && existing.sameBeliefValue(parsedBelief.value())) {
                double previousConfidence = existing.getConfidence();
                existing.reinforce(parsedBelief.confidence(), parsedBelief.evidenceSummary());
                Belief saved = beliefRepository.save(existing);
                evidenceRepository.save(supportingEvidence(saved, parsedBelief));
                revisionRepository.save(new BeliefRevision(
                        saved,
                        null,
                        RevisionAction.REINFORCE_EXISTING,
                        strategy.type(),
                        previousConfidence,
                        saved.getConfidence(),
                        "New evidence supports the existing active belief."
                ));
                auditLogService.record(
                        saved,
                        AuditEventType.BELIEF_REINFORCED,
                        "Existing belief reinforced by new supporting evidence.",
                        metadata(parsedBelief)
                );
                return new RevisionResult(saved, RevisionAction.REINFORCE_EXISTING, strategy.type(), "Existing belief reinforced.");
            }
        }

        List<Belief> contradictions = relatedActiveBeliefs.stream()
                .filter(existing -> relationMetadataService.isContradiction(existing, parsedBelief))
                .toList();
        if (contradictions.isEmpty()) {
            Belief created = beliefRepository.save(newBelief(parsedBelief, BeliefStatus.ACTIVE, null, resolvedPerspective));
            evidenceRepository.save(supportingEvidence(created, parsedBelief));
            revisionRepository.save(new BeliefRevision(
                    created,
                    null,
                    RevisionAction.CREATE_NEW,
                    strategy.type(),
                    null,
                    created.getConfidence(),
                    "No active contradictory belief was found."
            ));
            auditLogService.record(
                    created,
                    AuditEventType.BELIEF_CREATED,
                    "New active belief created from conversation evidence.",
                    metadata(parsedBelief)
            );
            return new RevisionResult(created, RevisionAction.CREATE_NEW, strategy.type(), "New belief created.");
        }

        Belief strongestContradiction = contradictions.stream()
                .max(Comparator.comparingDouble(Belief::getConfidence))
                .orElseThrow();
        RevisionDecision decision = strategy.decide(strongestContradiction, parsedBelief, RevisionContext.now());
        return applyDecision(parsedBelief, strongestContradiction, decision, strategy.type(), resolvedPerspective);
    }

    private RevisionResult applyDecision(
            ParsedBelief parsedBelief,
            Belief existing,
            RevisionDecision decision,
            RevisionStrategyType strategy,
            BeliefPerspective perspective
    ) {
        return switch (decision.action()) {
            case SUPERSEDE_EXISTING -> supersedeExisting(parsedBelief, existing, decision, strategy, perspective);
            case RECORD_CONTRADICTION -> recordContradiction(parsedBelief, existing, decision, strategy, perspective);
            case REJECT_CANDIDATE -> rejectCandidate(parsedBelief, existing, decision, strategy, perspective);
            case CREATE_NEW -> {
                Belief created = beliefRepository.save(newBelief(parsedBelief, BeliefStatus.ACTIVE, null, perspective));
                evidenceRepository.save(supportingEvidence(created, parsedBelief));
                auditLogService.record(
                        created,
                        AuditEventType.BELIEF_CREATED,
                        "New active belief created from revision strategy decision.",
                        metadata(parsedBelief)
                );
                yield new RevisionResult(created, RevisionAction.CREATE_NEW, strategy, decision.reason());
            }
            case REINFORCE_EXISTING -> throw new IllegalStateException("Reinforcement is handled before contradiction resolution.");
            case RESOLVE_CONFLICT -> throw new IllegalStateException("Conflict resolution is handled by ConflictResolutionService, not ingestion.");
        };
    }

    private RevisionResult supersedeExisting(
            ParsedBelief parsedBelief,
            Belief existing,
            RevisionDecision decision,
            RevisionStrategyType strategy,
            BeliefPerspective perspective
    ) {
        // Valid time: the old belief stopped holding when the superseding statement was
        // made (which may be a backdated earlier session), never before it began.
        Instant observedAt = parsedBelief.observedAt();
        Instant archivedAt = observedAt != null && existing.getValidFrom() != null
                && !observedAt.isBefore(existing.getValidFrom()) ? observedAt : Instant.now();
        existing.archive(archivedAt);
        beliefRepository.save(existing);

        Belief replacement = newBelief(parsedBelief, BeliefStatus.ACTIVE, existing, perspective);
        replacement.inheritRevisionFrom(existing);
        Belief savedReplacement = beliefRepository.save(replacement);
        evidenceRepository.save(supportingEvidence(savedReplacement, parsedBelief));
        evidenceRepository.save(new BeliefEvidence(
                existing,
                parsedBelief.conversationId(),
                parsedBelief.sourceStatement(),
                EvidencePolarity.CONTRADICTS,
                -parsedBelief.confidence(),
                parsedBelief.observedAt()
        ));
        conflictRepository.save(new BeliefConflict(
                existing,
                savedReplacement,
                ConflictStatus.RESOLVED,
                "Replacement resolved contradiction: " + decision.reason()
        ));
        revisionRepository.save(new BeliefRevision(
                savedReplacement,
                existing,
                RevisionAction.SUPERSEDE_EXISTING,
                strategy,
                existing.getConfidence(),
                savedReplacement.getConfidence(),
                decision.reason()
        ));
        auditLogService.record(
                savedReplacement,
                AuditEventType.BELIEF_SUPERSEDED,
                "Incoming belief superseded a contradictory active belief.",
                metadata(parsedBelief)
        );
        return new RevisionResult(savedReplacement, RevisionAction.SUPERSEDE_EXISTING, strategy, decision.reason());
    }

    private RevisionResult recordContradiction(
            ParsedBelief parsedBelief,
            Belief existing,
            RevisionDecision decision,
            RevisionStrategyType strategy,
            BeliefPerspective perspective
    ) {
        Belief candidate = newBelief(parsedBelief, BeliefStatus.CONFLICTING, existing, perspective);
        candidate.inheritRevisionFrom(existing);
        Belief savedCandidate = beliefRepository.save(candidate);
        evidenceRepository.save(supportingEvidence(savedCandidate, parsedBelief));
        evidenceRepository.save(new BeliefEvidence(
                existing,
                parsedBelief.conversationId(),
                parsedBelief.sourceStatement(),
                EvidencePolarity.CONTRADICTS,
                -parsedBelief.confidence(),
                parsedBelief.observedAt()
        ));
        conflictRepository.save(new BeliefConflict(existing, savedCandidate, ConflictStatus.OPEN, decision.reason()));
        revisionRepository.save(new BeliefRevision(
                savedCandidate,
                existing,
                RevisionAction.RECORD_CONTRADICTION,
                strategy,
                existing.getConfidence(),
                savedCandidate.getConfidence(),
                decision.reason()
        ));
        auditLogService.record(
                savedCandidate,
                AuditEventType.CONTRADICTION_RECORDED,
                "Incoming belief was preserved as an unresolved contradiction.",
                metadata(parsedBelief)
        );
        return new RevisionResult(savedCandidate, RevisionAction.RECORD_CONTRADICTION, strategy, decision.reason());
    }

    private RevisionResult rejectCandidate(
            ParsedBelief parsedBelief,
            Belief existing,
            RevisionDecision decision,
            RevisionStrategyType strategy,
            BeliefPerspective perspective
    ) {
        Belief rejected = newBelief(parsedBelief, BeliefStatus.REJECTED, existing, perspective);
        rejected.inheritRevisionFrom(existing);
        Belief savedRejected = beliefRepository.save(rejected);
        evidenceRepository.save(supportingEvidence(savedRejected, parsedBelief));
        evidenceRepository.save(new BeliefEvidence(
                existing,
                parsedBelief.conversationId(),
                parsedBelief.sourceStatement(),
                EvidencePolarity.CONTRADICTS,
                -parsedBelief.confidence(),
                parsedBelief.observedAt()
        ));
        revisionRepository.save(new BeliefRevision(
                savedRejected,
                existing,
                RevisionAction.REJECT_CANDIDATE,
                strategy,
                existing.getConfidence(),
                savedRejected.getConfidence(),
                decision.reason()
        ));
        auditLogService.record(
                savedRejected,
                AuditEventType.CANDIDATE_REJECTED,
                "Incoming candidate was rejected by the revision strategy.",
                metadata(parsedBelief)
        );
        return new RevisionResult(savedRejected, RevisionAction.REJECT_CANDIDATE, strategy, decision.reason());
    }

    private static Belief newBelief(ParsedBelief parsedBelief, BeliefStatus status, Belief parent, BeliefPerspective perspective) {
        return Belief.builder()
                .entityId(parsedBelief.entityId())
                .entityType(parsedBelief.entityType())
                .subject(parsedBelief.subject())
                .relation(parsedBelief.relation())
                .value(parsedBelief.value())
                .confidence(parsedBelief.confidence())
                .status(status)
                .beliefType(parsedBelief.beliefType())
                .perspective(perspective)
                .evidenceSummary(parsedBelief.evidenceSummary())
                .conversationId(parsedBelief.conversationId())
                .sourceStatement(parsedBelief.sourceStatement())
                .parentBelief(parent)
                .validFrom(parsedBelief.observedAt())
                .build();
    }

    private static BeliefEvidence supportingEvidence(Belief belief, ParsedBelief parsedBelief) {
        return new BeliefEvidence(
                belief,
                parsedBelief.conversationId(),
                parsedBelief.sourceStatement(),
                EvidencePolarity.SUPPORTS,
                parsedBelief.confidence(),
                parsedBelief.observedAt()
        );
    }

    private static String metadata(ParsedBelief parsedBelief) {
        return """
                {"conversationId":"%s","subject":"%s","relation":"%s","beliefType":"%s","confidence":%.4f}
                """.formatted(
                escape(parsedBelief.conversationId()),
                escape(parsedBelief.subject()),
                escape(parsedBelief.relation()),
                parsedBelief.beliefType(),
                parsedBelief.confidence()
        ).trim();
    }

    private static String escape(String value) {
        if (value == null) {
            return "";
        }
        return value.replace("\\", "\\\\").replace("\"", "\\\"");
    }
}
