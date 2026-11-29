package com.beliefdb.service;

import com.beliefdb.api.dto.StructuredIngestBeliefRequest;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.parser.BeliefParser;
import com.beliefdb.parser.ParseBeliefCommand;
import com.beliefdb.parser.ParsedBelief;
import com.beliefdb.revision.RelationMetadataService;
import com.beliefdb.revision.RevisionResult;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.Set;

@Service
public class BeliefIngestionService {
    private final BeliefParser beliefParser;
    private final BeliefRevisionEngine revisionEngine;
    private final RelationMetadataService relationMetadataService;

    public BeliefIngestionService(
            BeliefParser beliefParser,
            BeliefRevisionEngine revisionEngine,
            RelationMetadataService relationMetadataService
    ) {
        this.beliefParser = beliefParser;
        this.revisionEngine = revisionEngine;
        this.relationMetadataService = relationMetadataService;
    }

    public RevisionResult ingest(ParseBeliefCommand command, RevisionStrategyType strategyType) {
        return ingest(command, strategyType, BeliefPerspective.AGENT_WORLD);
    }

    public RevisionResult ingest(ParseBeliefCommand command, RevisionStrategyType strategyType, BeliefPerspective perspective) {
        ParsedBelief parsedBelief = beliefParser.parse(command);
        return revisionEngine.revise(parsedBelief, strategyType, perspective);
    }

    /**
     * Ingests a belief whose relation/value/subject are already structured, skipping
     * {@link BeliefParser} entirely -- for callers (e.g. an external LLM-based belief
     * parser) that extract facts themselves and only need BeliefDB's storage and
     * revision behavior. Does not accept relation-semantics flags: an unseen relation
     * auto-registers as non-exclusive; declaring exclusivity/pairing is a separate,
     * explicit act (see {@code RelationMetadataController}).
     */
    public RevisionResult ingestStructured(StructuredIngestBeliefRequest request) {
        relationMetadataService.registerIfAbsent(request.relation(), null, null);
        ParsedBelief parsedBelief = new ParsedBelief(
                request.entityId(),
                request.entityTypeOrDefault(),
                request.subject(),
                request.relation(),
                request.value(),
                request.confidence(),
                request.beliefTypeOrDefault(),
                request.evidenceSummary(),
                request.conversationId(),
                request.sourceStatement(),
                request.observedAtOrNow(),
                request.isCorrection() ? Set.of("structured-ingest", "correction") : Set.of("structured-ingest")
        );
        return revisionEngine.revise(parsedBelief, request.revisionStrategy(), request.perspective());
    }
}
