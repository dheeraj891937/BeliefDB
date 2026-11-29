package com.beliefdb.service;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefDivergence;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.DivergenceStatus;
import com.beliefdb.domain.DivergenceType;
import com.beliefdb.domain.GroundingAct;
import com.beliefdb.domain.GroundingActType;
import com.beliefdb.domain.GroundingOutcome;
import com.beliefdb.grounding.ContradictionDetector;
import com.beliefdb.grounding.GroundingDecision;
import com.beliefdb.grounding.GroundingPolicy;
import com.beliefdb.grounding.GroundingProperties;
import com.beliefdb.parser.ParsedBelief;
import com.beliefdb.repository.BeliefConflictRepository;
import com.beliefdb.repository.BeliefDivergenceRepository;
import com.beliefdb.repository.BeliefRepository;
import com.beliefdb.repository.GroundingActRepository;
import com.beliefdb.revision.RevisionResult;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class GroundingServiceTest {
    private static final Instant NOW = Instant.parse("2026-10-18T10:00:00Z");

    private final BeliefRepository beliefRepository = mock(BeliefRepository.class);
    private final BeliefDivergenceRepository divergenceRepository = mock(BeliefDivergenceRepository.class);
    private final GroundingActRepository actRepository = mock(GroundingActRepository.class);
    private final GroundingPolicy policy = mock(GroundingPolicy.class);
    private final BeliefRevisionEngine revisionEngine = mock(BeliefRevisionEngine.class);
    private final GroundingService service = new GroundingService(
            beliefRepository,
            divergenceRepository,
            actRepository,
            mock(BeliefConflictRepository.class),
            mock(ContradictionDetector.class),
            policy,
            new GroundingProperties(0, 0, 0, 0, 0, 0, 0, 0, 0),
            revisionEngine,
            mock(BeliefIngestionService.class),
            mock(AuditLogService.class)
    );

    @Test
    void structuredCorrectionWritesTheHumanSideIntoBothPerspectives() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "does_not_require", null);
        Belief human = belief(BeliefPerspective.HUMAN_MODEL, "requires", null);
        GroundingAct act = act(divergence(agent, human), GroundingActType.TELL);
        when(actRepository.findById(act.getId())).thenReturn(Optional.of(act));
        when(revisionEngine.revise(any(ParsedBelief.class), isNull(), any(BeliefPerspective.class)))
                .thenAnswer(invocation -> new RevisionResult(
                        belief(invocation.getArgument(2), "requires", null), null, null, "ok"));

        service.recordOutcome(act.getId(), GroundingOutcome.HUMAN_CORRECTED, null, "requires", "clear");

        ArgumentCaptor<ParsedBelief> written = ArgumentCaptor.forClass(ParsedBelief.class);
        ArgumentCaptor<BeliefPerspective> perspectives = ArgumentCaptor.forClass(BeliefPerspective.class);
        verify(revisionEngine, times(2)).revise(written.capture(), isNull(), perspectives.capture());
        assertThat(perspectives.getAllValues())
                .containsExactly(BeliefPerspective.HUMAN_MODEL, BeliefPerspective.AGENT_WORLD);
        ParsedBelief correction = written.getValue();
        assertThat(correction.subject()).isEqualTo("pick-up");
        assertThat(correction.relation()).isEqualTo("requires");
        assertThat(correction.value()).isEqualTo("clear");
        assertThat(correction.hasCue("correction")).isTrue();
        assertThat(act.getDivergence().getStatus()).isEqualTo(DivergenceStatus.REPAIRED);
    }

    @Test
    void correctionNeedsAStatementOrAStructuredValue() {
        GroundingAct act = act(divergence(belief(BeliefPerspective.AGENT_WORLD, "does_not_require", null), null),
                GroundingActType.ASK);
        when(actRepository.findById(act.getId())).thenReturn(Optional.of(act));

        assertThatThrownBy(() -> service.recordOutcome(act.getId(), GroundingOutcome.HUMAN_CORRECTED, " ", null, null))
                .isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    void retireCanSpareBeliefsAlreadyGroundedWithTheHuman() {
        Belief grounded = belief(BeliefPerspective.AGENT_WORLD, "requires", NOW);
        Belief ungrounded = belief(BeliefPerspective.AGENT_WORLD, "adds", null);
        when(beliefRepository.findByEntityIdAndPerspectiveAndStatus(
                "bw", BeliefPerspective.AGENT_WORLD, BeliefStatus.ACTIVE))
                .thenReturn(List.of(grounded, ungrounded));

        int retired = service.retire("bw", BeliefPerspective.AGENT_WORLD, true);

        assertThat(retired).isEqualTo(1);
        assertThat(grounded.getStatus()).isEqualTo(BeliefStatus.ACTIVE);
        assertThat(ungrounded.getStatus()).isEqualTo(BeliefStatus.ARCHIVED);
    }

    @Test
    void planDoesNotLogARepeatedSilentActForTheSameGap() {
        BeliefDivergence divergence = divergence(belief(BeliefPerspective.AGENT_WORLD, "does_not_require", null), null);
        when(divergenceRepository.findByEntityIdAndStatusInOrderByExpectedCostDesc(eq("bw"), any()))
                .thenReturn(List.of(divergence));
        when(actRepository.findByDivergence_IdOrderByCreatedAtAsc(divergence.getId()))
                .thenReturn(List.of(act(divergence, GroundingActType.SILENT)));
        when(actRepository.interruptionCostSince(anyString(), any(), any())).thenReturn(0.0);
        when(policy.decide(any(), any())).thenReturn(
                new GroundingDecision(GroundingActType.SILENT, 0.3, 0.1, 0.0, 0.0, 0.0, "not worth it"));

        assertThat(service.plan("bw")).isEmpty();
        verify(actRepository, never()).save(any());
    }

    @Test
    void confirmationWithSupersedeUsesTheCorrectionGatedStrategyAndCue() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "does_not_forbid", null);
        Belief human = belief(BeliefPerspective.HUMAN_MODEL, "forbids", null);
        GroundingAct act = act(divergence(agent, human), GroundingActType.TELL);
        when(actRepository.findById(act.getId())).thenReturn(Optional.of(act));
        when(revisionEngine.revise(any(ParsedBelief.class), any(), any(BeliefPerspective.class)))
                .thenAnswer(invocation -> new RevisionResult(
                        belief(invocation.getArgument(2), "does_not_forbid", null), null, null, "ok"));

        service.recordOutcome(act.getId(), GroundingOutcome.HUMAN_CONFIRMED, null, null, null, true);

        ArgumentCaptor<ParsedBelief> written = ArgumentCaptor.forClass(ParsedBelief.class);
        verify(revisionEngine).revise(written.capture(),
                eq(com.beliefdb.domain.RevisionStrategyType.CORRECTION_GATED), eq(BeliefPerspective.HUMAN_MODEL));
        assertThat(written.getValue().hasCue("correction")).isTrue();
    }

    @Test
    void confirmationWithoutSupersedeKeepsTheLegacyWeightedBehaviour() {
        Belief agent = belief(BeliefPerspective.AGENT_WORLD, "does_not_forbid", null);
        GroundingAct act = act(divergence(agent, belief(BeliefPerspective.HUMAN_MODEL, "forbids", null)), GroundingActType.TELL);
        when(actRepository.findById(act.getId())).thenReturn(Optional.of(act));
        when(revisionEngine.revise(any(ParsedBelief.class), any(), any(BeliefPerspective.class)))
                .thenAnswer(invocation -> new RevisionResult(
                        belief(invocation.getArgument(2), "does_not_forbid", null), null, null, "ok"));

        service.recordOutcome(act.getId(), GroundingOutcome.HUMAN_CONFIRMED, null);

        ArgumentCaptor<ParsedBelief> written = ArgumentCaptor.forClass(ParsedBelief.class);
        verify(revisionEngine).revise(written.capture(), isNull(), eq(BeliefPerspective.HUMAN_MODEL));
        assertThat(written.getValue().hasCue("correction")).isFalse();
    }

    @Test
    void groundBeliefStampsGroundedAndSetsTheGivenConfidence() {
        Belief belief = belief(BeliefPerspective.HUMAN_MODEL, "forbids", null);
        when(beliefRepository.findById(belief.getId())).thenReturn(Optional.of(belief));
        when(beliefRepository.save(any(Belief.class))).thenAnswer(invocation -> invocation.getArgument(0));

        Belief grounded = service.groundBelief(belief.getId(), 0.97);

        assertThat(grounded.getGroundedAt()).isNotNull();
        assertThat(grounded.getConfidence()).isEqualTo(0.97);
    }

    @Test
    void groundBeliefKeepsTheConfidenceWhenNoneIsGiven() {
        Belief belief = belief(BeliefPerspective.HUMAN_MODEL, "forbids", null);
        when(beliefRepository.findById(belief.getId())).thenReturn(Optional.of(belief));
        when(beliefRepository.save(any(Belief.class))).thenAnswer(invocation -> invocation.getArgument(0));

        assertThat(service.groundBelief(belief.getId(), null).getConfidence()).isEqualTo(0.9);
    }

    @Test
    void groundBeliefOfAnUnknownBeliefIsRejected() {
        UUID unknown = UUID.randomUUID();
        when(beliefRepository.findById(unknown)).thenReturn(Optional.empty());
        assertThatThrownBy(() -> service.groundBelief(unknown, 0.9)).isInstanceOf(BeliefNotFoundException.class);
    }

    private static Belief belief(BeliefPerspective perspective, String relation, Instant groundedAt) {
        return Belief.builder()
                .id(UUID.randomUUID())
                .entityId("bw")
                .subject("pick-up")
                .relation(relation)
                .value("clear")
                .confidence(0.9)
                .status(BeliefStatus.ACTIVE)
                .beliefType(BeliefType.HYPOTHETICAL)
                .perspective(perspective)
                .groundedAt(groundedAt)
                .sourceStatement("test")
                .validFrom(NOW)
                .build();
    }

    private static BeliefDivergence divergence(Belief agent, Belief human) {
        return new BeliefDivergence("bw", agent.getRelation(), DivergenceType.CONTRADICTORY,
                agent, human, 0.3, 0.2, "test divergence", NOW);
    }

    private static GroundingAct act(BeliefDivergence divergence, GroundingActType type) {
        return new GroundingAct(divergence, type, "utterance", 0.2, 0.12, 0.08, 1.0, 0.88, "test");
    }
}
