package com.beliefdb.service;

import com.beliefdb.domain.AuditEventType;
import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefConflict;
import com.beliefdb.domain.ConflictStatus;
import com.beliefdb.domain.BeliefDivergence;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.DivergenceStatus;
import com.beliefdb.domain.GroundingAct;
import com.beliefdb.domain.GroundingOutcome;
import com.beliefdb.grounding.ContradictionDetector;
import com.beliefdb.grounding.DivergenceFinding;
import com.beliefdb.grounding.GroundedContext;
import com.beliefdb.grounding.GroundingContext;
import com.beliefdb.grounding.GroundingDecision;
import com.beliefdb.grounding.GroundingPolicy;
import com.beliefdb.grounding.GroundingProperties;
import com.beliefdb.grounding.GroundingUtterances;
import com.beliefdb.domain.GroundingActType;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.ParseBeliefCommand;
import com.beliefdb.parser.ParsedBelief;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefDivergenceRepository;
import com.beliefdb.repository.BeliefRepository;
import com.beliefdb.repository.GroundingActRepository;
import com.beliefdb.revision.RevisionResult;
import org.hibernate.Hibernate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/**
 * Orchestrates the grounding loop:
 * scan (detect divergences) -> plan (policy selects acts under budget) -> outcome
 * (human response feeds back into both belief perspectives and closes the loop).
 */
@Service
public class GroundingService {
    private static final EnumSet<DivergenceStatus> ACTIONABLE =
            EnumSet.of(DivergenceStatus.OPEN, DivergenceStatus.REPAIR_PLANNED);

    private final BeliefRepository beliefRepository;
    private final BeliefDivergenceRepository divergenceRepository;
    private final GroundingActRepository actRepository;
    private final BeliefConflictRepository conflictRepository;
    private final ContradictionDetector divergenceDetector;
    private final GroundingPolicy groundingPolicy;
    private final GroundingProperties properties;
    private final BeliefRevisionEngine revisionEngine;
    private final BeliefIngestionService ingestionService;
    private final AuditLogService auditLogService;

    public GroundingService(
            BeliefRepository beliefRepository,
            BeliefDivergenceRepository divergenceRepository,
            GroundingActRepository actRepository,
            BeliefConflictRepository conflictRepository,
            ContradictionDetector divergenceDetector,
            GroundingPolicy groundingPolicy,
            GroundingProperties properties,
            BeliefRevisionEngine revisionEngine,
            BeliefIngestionService ingestionService,
            AuditLogService auditLogService
    ) {
        this.beliefRepository = beliefRepository;
        this.divergenceRepository = divergenceRepository;
        this.actRepository = actRepository;
        this.conflictRepository = conflictRepository;
        this.divergenceDetector = divergenceDetector;
        this.groundingPolicy = groundingPolicy;
        this.properties = properties;
        this.revisionEngine = revisionEngine;
        this.ingestionService = ingestionService;
        this.auditLogService = auditLogService;
    }

    /**
     * Re-derives the divergence set for an entity: persists newly detected gaps and
     * retires stored gaps the detector no longer reports.
     */
    @Transactional
    public List<BeliefDivergence> scan(String entityId) {
        Instant now = Instant.now();
        List<Belief> agentBeliefs = beliefRepository.findByEntityIdAndPerspectiveAndStatus(
                entityId, BeliefPerspective.AGENT_WORLD, BeliefStatus.ACTIVE);
        List<Belief> humanModelBeliefs = beliefRepository.findByEntityIdAndPerspectiveAndStatus(
                entityId, BeliefPerspective.HUMAN_MODEL, BeliefStatus.ACTIVE);

        List<DivergenceFinding> findings = divergenceDetector.detect(agentBeliefs, humanModelBeliefs, now);
        List<BeliefDivergence> stored = divergenceRepository.findByEntityIdAndStatusInOrderByExpectedCostDesc(
                entityId, ACTIONABLE);

        List<BeliefDivergence> current = new ArrayList<>();
        for (DivergenceFinding finding : findings) {
            BeliefDivergence match = stored.stream()
                    .filter(existing -> matches(existing, finding))
                    .findFirst()
                    .orElse(null);
            if (match != null) {
                current.add(match);
                continue;
            }
            GroundingDecision assessment = groundingPolicy.decide(
                    finding, GroundingContext.of(now, properties.maxBudget()));
            BeliefDivergence created = divergenceRepository.save(new BeliefDivergence(
                    entityId,
                    finding.agentBelief().getRelation(),
                    finding.type(),
                    finding.agentBelief(),
                    finding.humanBelief(),
                    assessment.severity(),
                    assessment.expectedCostOfSilence(),
                    finding.reason(),
                    now
            ));
            auditLogService.record(
                    finding.agentBelief(),
                    AuditEventType.DIVERGENCE_DETECTED,
                    "Divergence detected (" + finding.type() + "): " + finding.reason(),
                    "{\"divergenceId\":\"" + created.getId() + "\",\"expectedCost\":" + assessment.expectedCostOfSilence() + "}"
            );
            current.add(created);
        }

        for (BeliefDivergence existing : stored) {
            boolean stillDetected = current.stream().anyMatch(c -> c.getId().equals(existing.getId()));
            if (!stillDetected) {
                existing.markObsolete(now);
                divergenceRepository.save(existing);
            }
        }
        return withBeliefsLoaded(current);
    }

    /**
     * Reads the current grounding picture for an entity without re-running detection:
     * active beliefs from both perspectives plus whatever divergences are still open.
     * Callers that want fresh divergences should call {@link #scan(String)} first.
     */
    @Transactional(readOnly = true)
    public GroundedContext groundedContext(String entityId) {
        List<Belief> agentBeliefs = beliefRepository.findByEntityIdAndPerspectiveAndStatus(
                entityId, BeliefPerspective.AGENT_WORLD, BeliefStatus.ACTIVE);
        List<Belief> humanModelBeliefs = beliefRepository.findByEntityIdAndPerspectiveAndStatus(
                entityId, BeliefPerspective.HUMAN_MODEL, BeliefStatus.ACTIVE);
        List<BeliefDivergence> openDivergences = divergenceRepository
                .findByEntityIdAndStatusInOrderByExpectedCostDesc(entityId, ACTIONABLE);
        // Contradictions among the human's own statements (e.g. across sessions) that no
        // explicit correction settled -- candidates for a clarification question.
        List<BeliefConflict> openHumanConflicts = conflictRepository
                .findByStatusAndBeliefA_EntityIdOrderByCreatedAtAsc(ConflictStatus.OPEN, entityId).stream()
                .filter(conflict -> conflict.getBeliefA().getPerspective() == BeliefPerspective.HUMAN_MODEL)
                .toList();
        // Both sides are rendered after this read-only transaction ends.
        openHumanConflicts.forEach(conflict -> {
            Hibernate.initialize(conflict.getBeliefA());
            Hibernate.initialize(conflict.getBeliefB());
        });
        return new GroundedContext(entityId, agentBeliefs, humanModelBeliefs, withBeliefsLoaded(openDivergences),
                openHumanConflicts, Instant.now());
    }

    /**
     * Runs the grounding policy over all actionable divergences under the current
     * interruption budget and records one act (possibly SILENT) per divergence that
     * is not already awaiting a human response.
     */
    @Transactional
    public List<GroundingAct> plan(String entityId) {
        Instant now = Instant.now();
        double remainingBudget = remainingBudget(entityId, now);

        List<BeliefDivergence> divergences = divergenceRepository
                .findByEntityIdAndStatusInOrderByExpectedCostDesc(entityId, ACTIONABLE);

        List<GroundingAct> planned = new ArrayList<>();
        for (BeliefDivergence divergence : divergences) {
            List<GroundingAct> previousActs = actRepository.findByDivergence_IdOrderByCreatedAtAsc(divergence.getId());
            boolean awaiting = previousActs.stream().anyMatch(GroundingAct::isAwaitingOutcome);
            if (awaiting) {
                continue;
            }
            DivergenceFinding finding = new DivergenceFinding(
                    divergence.getDivergenceType(),
                    divergence.getAgentBelief(),
                    divergence.getHumanBelief(),
                    divergence.getReason()
            );
            GroundingDecision decision = groundingPolicy.decide(finding, GroundingContext.of(now, remainingBudget));
            boolean lastActWasSilent = !previousActs.isEmpty()
                    && previousActs.get(previousActs.size() - 1).getActType() == GroundingActType.SILENT;
            if (!decision.isInterruption() && lastActWasSilent) {
                // Still silent for the same gap: don't log a duplicate SILENT act every plan call.
                continue;
            }
            double budgetBefore = remainingBudget;
            if (decision.isInterruption()) {
                remainingBudget = Math.max(0.0, remainingBudget - decision.interruptionCost());
                divergence.markRepairPlanned();
                divergenceRepository.save(divergence);
            }
            GroundingAct act = actRepository.save(new GroundingAct(
                    divergence,
                    decision.actType(),
                    GroundingUtterances.render(decision.actType(), finding),
                    decision.expectedBenefit(),
                    decision.interruptionCost(),
                    decision.netUtility(),
                    budgetBefore,
                    remainingBudget,
                    decision.reason()
            ));
            auditLogService.record(
                    divergence.getAgentBelief(),
                    AuditEventType.GROUNDING_ACT_PLANNED,
                    decision.actType() + " planned for divergence " + divergence.getId() + ": " + decision.reason(),
                    "{\"actId\":\"" + act.getId() + "\",\"netUtility\":" + decision.netUtility() + "}"
            );
            planned.add(act);
        }
        return planned;
    }

    /**
     * Feeds the human's response back into the ledger. Confirmations ground the
     * pair; corrections revise both perspectives through the normal revision engine
     * so the full evidence/audit trail applies.
     */
    @Transactional
    public GroundingAct recordOutcome(UUID actId, GroundingOutcome outcome, String statement) {
        return recordOutcome(actId, outcome, statement, null, null, false);
    }

    @Transactional
    public GroundingAct recordOutcome(
            UUID actId, GroundingOutcome outcome, String statement, String correctedRelation, String correctedValue
    ) {
        return recordOutcome(actId, outcome, statement, correctedRelation, correctedValue, false);
    }

    /** Verifies a belief directly (no grounding act): grounded now, with the given confidence if any. */
    @Transactional
    public Belief groundBelief(UUID beliefId, Double confidence) {
        Belief belief = beliefRepository.findById(beliefId).orElseThrow(() -> new BeliefNotFoundException(beliefId));
        Instant now = Instant.now();
        belief.confirm(confidence == null ? belief.getConfidence() : confidence, now);
        Belief saved = beliefRepository.save(belief);
        auditLogService.record(saved, AuditEventType.BELIEF_GROUNDED, "Belief verified by the human.",
                "{\"beliefId\":\"" + beliefId + "\"}");
        return saved;
    }

    /**
     * As {@link #recordOutcome(UUID, GroundingOutcome, String)}, but a HUMAN_CORRECTED
     * outcome may carry an already-structured correction: {@code correctedValue} (and
     * optionally {@code correctedRelation}, defaulting to the agent belief's relation)
     * replaces the free-text statement as the corrected belief.
     */
    @Transactional
    public GroundingAct recordOutcome(
            UUID actId,
            GroundingOutcome outcome,
            String statement,
            String correctedRelation,
            String correctedValue,
            boolean supersede
    ) {
        GroundingAct act = actRepository.findById(actId)
                .orElseThrow(() -> new GroundingActNotFoundException(actId));
        if (!act.isAwaitingOutcome()) {
            throw new IllegalArgumentException("Grounding act " + actId + " is not awaiting an outcome.");
        }
        Instant now = Instant.now();
        act.close(Objects.requireNonNull(outcome, "outcome must be provided"), statement, now);
        actRepository.save(act);

        BeliefDivergence divergence = act.getDivergence();
        switch (outcome) {
            case HUMAN_CONFIRMED -> {
                mirrorAgentBeliefIntoHumanModel(divergence, act, now, supersede);
                divergence.markRepaired(now);
            }
            case HUMAN_CORRECTED -> {
                boolean structured = correctedValue != null && !correctedValue.isBlank();
                if (!structured && (statement == null || statement.isBlank())) {
                    throw new IllegalArgumentException(
                            "A correction outcome requires the human's statement or a structured correctedValue.");
                }
                if (structured) {
                    applyStructuredCorrection(divergence, statement, correctedRelation, correctedValue, now);
                } else {
                    applyHumanCorrection(divergence, statement, now);
                }
                divergence.markRepaired(now);
            }
            case HUMAN_UNSURE, NO_RESPONSE -> divergence.reopen();
        }
        divergenceRepository.save(divergence);
        auditLogService.record(
                divergence.getAgentBelief(),
                AuditEventType.GROUNDING_OUTCOME_RECORDED,
                "Outcome " + outcome + " recorded for grounding act " + actId + ".",
                "{\"divergenceId\":\"" + divergence.getId() + "\",\"status\":\"" + divergence.getStatus() + "\"}"
        );
        return act;
    }

    @Transactional(readOnly = true)
    public List<BeliefDivergence> divergences(String entityId, DivergenceStatus status) {
        List<BeliefDivergence> all = divergenceRepository.findByEntityIdOrderByDetectedAtDesc(entityId);
        return withBeliefsLoaded(status == null ? all
                : all.stream().filter(divergence -> divergence.getStatus() == status).toList());
    }

    /**
     * Divergences are rendered after the transaction ends. Their beliefs are lazy: one that
     * is no longer ACTIVE (e.g. archived when the human resolved a conflict, before the next
     * scan) is not in the persistence context, and touching it later failed with HTTP 500
     * ("Could not initialize proxy - no session"). Load both sides while the session is open.
     */
    private static List<BeliefDivergence> withBeliefsLoaded(List<BeliefDivergence> divergences) {
        divergences.forEach(divergence -> {
            Hibernate.initialize(divergence.getAgentBelief());
            if (divergence.getHumanBelief() != null) {
                Hibernate.initialize(divergence.getHumanBelief());
            }
        });
        return divergences;
    }

    @Transactional(readOnly = true)
    public List<GroundingAct> actsForEntity(String entityId) {
        return actRepository.findByEntityId(entityId);
    }

    @Transactional(readOnly = true)
    public GroundingAct act(UUID actId) {
        return actRepository.findById(actId)
                .orElseThrow(() -> new GroundingActNotFoundException(actId));
    }

    /**
     * Archives every active belief of one perspective for an entity (optionally only
     * the ones never grounded with the human). Returns how many were archived.
     */
    @Transactional
    public int retire(String entityId, BeliefPerspective perspective, boolean ungroundedOnly) {
        Instant now = Instant.now();
        List<Belief> active = beliefRepository.findByEntityIdAndPerspectiveAndStatus(
                entityId, perspective, BeliefStatus.ACTIVE);
        int retired = 0;
        for (Belief belief : active) {
            if (ungroundedOnly && belief.isGrounded()) {
                continue;
            }
            belief.archive(now);
            beliefRepository.save(belief);
            retired++;
        }
        return retired;
    }

    private double remainingBudget(String entityId, Instant now) {
        Instant windowStart = now.minus(Duration.ofMinutes(properties.budgetWindowMinutes()));
        double spent = actRepository.interruptionCostSince(entityId, windowStart, GroundingActType.SILENT);
        return Math.max(0.0, properties.maxBudget() - spent);
    }

    /** Human agreed with the agent: copy the agent's value into the human model and stamp both grounded. */
    private void mirrorAgentBeliefIntoHumanModel(BeliefDivergence divergence, GroundingAct act, Instant now, boolean supersede) {
        Belief agentBelief = divergence.getAgentBelief();
        ParsedBelief mirrored = new ParsedBelief(
                agentBelief.getEntityId(),
                agentBelief.getEntityType(),
                agentBelief.getSubject(),
                agentBelief.getRelation(),
                agentBelief.getValue(),
                Math.max(agentBelief.getConfidence(), 0.90),
                agentBelief.getBeliefType(),
                "Human confirmed via grounding act " + act.getId() + ".",
                agentBelief.getConversationId(),
                act.getUtterance() + " -> confirmed by human",
                now,
                supersede ? Set.of("grounding", "correction") : Set.of("grounding")
        );
        // Legacy: weighted revision can keep the confirmed belief aside as a conflict when it ties with an
        // existing contradicting human belief. With supersede, the explicit human confirmation wins.
        RevisionResult result = revisionEngine.revise(
                mirrored, supersede ? RevisionStrategyType.CORRECTION_GATED : null, BeliefPerspective.HUMAN_MODEL);
        result.belief().markGrounded(now);
        beliefRepository.save(result.belief());
        agentBelief.markGrounded(now);
        beliefRepository.save(agentBelief);
        auditLogService.record(
                agentBelief,
                AuditEventType.BELIEF_GROUNDED,
                "Belief grounded as common ground after human confirmation.",
                "{\"humanModelBeliefId\":\"" + result.belief().getId() + "\"}"
        );
    }

    /** Human corrected the agent: the statement revises both perspectives (human is authoritative here). */
    private void applyHumanCorrection(BeliefDivergence divergence, String statement, Instant now) {
        Belief agentBelief = divergence.getAgentBelief();
        RevisionResult humanResult;
        RevisionResult agentResult;
        if (agentBelief.getSubject() != null) {
            // Subject-scoped divergence (e.g. from an external structured belief parser):
            // the free-text HeuristicBeliefParser has no notion of subject and would create
            // an unlinked belief, so build the correction directly from the divergence's own
            // subject/relation, treating the human's statement as the new value.
            ParsedBelief corrected = new ParsedBelief(
                    agentBelief.getEntityId(),
                    agentBelief.getEntityType(),
                    agentBelief.getSubject(),
                    agentBelief.getRelation(),
                    statement.trim(),
                    Math.max(agentBelief.getConfidence(), 0.90),
                    agentBelief.getBeliefType(),
                    "Human corrected via grounding act.",
                    agentBelief.getConversationId(),
                    statement,
                    now,
                    Set.of("grounding")
            );
            humanResult = revisionEngine.revise(corrected, null, BeliefPerspective.HUMAN_MODEL);
            agentResult = revisionEngine.revise(corrected, null, BeliefPerspective.AGENT_WORLD);
        } else {
            ParseBeliefCommand command = new ParseBeliefCommand(
                    statement,
                    agentBelief.getEntityId(),
                    agentBelief.getEntityType(),
                    agentBelief.getConversationId()
            );
            humanResult = ingestionService.ingest(command, null, BeliefPerspective.HUMAN_MODEL);
            agentResult = ingestionService.ingest(command, null, BeliefPerspective.AGENT_WORLD);
        }
        humanResult.belief().markGrounded(now);
        agentResult.belief().markGrounded(now);
        beliefRepository.save(humanResult.belief());
        beliefRepository.save(agentResult.belief());
        auditLogService.record(
                agentResult.belief(),
                AuditEventType.BELIEF_GROUNDED,
                "Belief grounded as common ground after human correction.",
                "{\"humanModelBeliefId\":\"" + humanResult.belief().getId() + "\"}"
        );
    }

    /**
     * Human corrected the agent with an already-structured belief (same subject as the
     * divergence; relation defaults to the agent's). Written into both perspectives so
     * the revision engine supersedes whichever side contradicted it.
     */
    private void applyStructuredCorrection(
            BeliefDivergence divergence,
            String statement,
            String correctedRelation,
            String correctedValue,
            Instant now
    ) {
        Belief agentBelief = divergence.getAgentBelief();
        String relation = correctedRelation == null || correctedRelation.isBlank()
                ? agentBelief.getRelation()
                : correctedRelation.trim();
        String source = statement == null || statement.isBlank()
                ? "Human correction: %s %s %s".formatted(agentBelief.getSubject(), relation, correctedValue.trim())
                : statement;
        ParsedBelief corrected = new ParsedBelief(
                agentBelief.getEntityId(),
                agentBelief.getEntityType(),
                agentBelief.getSubject(),
                relation,
                correctedValue.trim(),
                Math.max(agentBelief.getConfidence(), 0.90),
                agentBelief.getBeliefType(),
                "Human corrected via grounding act.",
                agentBelief.getConversationId(),
                source,
                now,
                Set.of("grounding", "correction")
        );
        RevisionResult humanResult = revisionEngine.revise(corrected, null, BeliefPerspective.HUMAN_MODEL);
        RevisionResult agentResult = revisionEngine.revise(corrected, null, BeliefPerspective.AGENT_WORLD);
        humanResult.belief().markGrounded(now);
        agentResult.belief().markGrounded(now);
        beliefRepository.save(humanResult.belief());
        beliefRepository.save(agentResult.belief());
        auditLogService.record(
                agentResult.belief(),
                AuditEventType.BELIEF_GROUNDED,
                "Belief grounded as common ground after structured human correction.",
                "{\"humanModelBeliefId\":\"" + humanResult.belief().getId() + "\"}"
        );
    }

    private static boolean matches(BeliefDivergence existing, DivergenceFinding finding) {
        if (existing.getDivergenceType() != finding.type()) {
            return false;
        }
        if (!existing.getAgentBelief().getId().equals(finding.agentBelief().getId())) {
            return false;
        }
        UUID existingHumanId = existing.getHumanBelief() == null ? null : existing.getHumanBelief().getId();
        UUID findingHumanId = finding.humanBelief() == null ? null : finding.humanBelief().getId();
        return Objects.equals(existingHumanId, findingHumanId);
    }
}
