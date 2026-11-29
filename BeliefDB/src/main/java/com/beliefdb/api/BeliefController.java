package com.beliefdb.api;

import com.beliefdb.api.dto.AuditEventResponse;
import com.beliefdb.api.dto.BatchIngestBeliefRequest;
import com.beliefdb.api.dto.BatchIngestBeliefResponse;
import com.beliefdb.api.dto.BatchStructuredIngestBeliefRequest;
import com.beliefdb.api.dto.BeliefResponse;
import com.beliefdb.api.dto.BeliefStatsResponse;
import com.beliefdb.api.dto.ConflictResponse;
import com.beliefdb.api.dto.ExplanationResponse;
import com.beliefdb.api.dto.IngestBeliefRequest;
import com.beliefdb.api.dto.IngestBeliefResponse;
import com.beliefdb.api.dto.ResolveConflictRequest;
import com.beliefdb.api.dto.ResolveConflictResponse;
import com.beliefdb.api.dto.StructuredIngestBeliefRequest;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.ConflictStatus;
import com.beliefdb.explainability.ExplainabilityService;
import com.beliefdb.parser.ParseBeliefCommand;
import com.beliefdb.query.BeliefSearchCriteria;
import com.beliefdb.service.AuditLogService;
import com.beliefdb.service.BeliefIngestionService;
import com.beliefdb.service.BeliefQueryService;
import com.beliefdb.service.BeliefStatsService;
import com.beliefdb.service.ConflictResolutionService;
import jakarta.validation.Valid;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/beliefs")
public class BeliefController {
    private final BeliefIngestionService ingestionService;
    private final BeliefQueryService queryService;
    private final ExplainabilityService explainabilityService;
    private final ConflictResolutionService conflictResolutionService;
    private final BeliefStatsService statsService;
    private final AuditLogService auditLogService;

    public BeliefController(
            BeliefIngestionService ingestionService,
            BeliefQueryService queryService,
            ExplainabilityService explainabilityService,
            ConflictResolutionService conflictResolutionService,
            BeliefStatsService statsService,
            AuditLogService auditLogService
    ) {
        this.ingestionService = ingestionService;
        this.queryService = queryService;
        this.explainabilityService = explainabilityService;
        this.conflictResolutionService = conflictResolutionService;
        this.statsService = statsService;
        this.auditLogService = auditLogService;
    }

    @PostMapping("/ingest")
    @ResponseStatus(HttpStatus.CREATED)
    public IngestBeliefResponse ingest(@Valid @RequestBody IngestBeliefRequest request) {
        return IngestBeliefResponse.from(ingestionService.ingest(
                new ParseBeliefCommand(
                        request.statement(),
                        request.entityId(),
                        request.entityType(),
                        request.conversationId()
                ),
                request.strategy(),
                request.perspectiveOrDefault()
        ));
    }

    @PostMapping("/ingest/batch")
    @ResponseStatus(HttpStatus.CREATED)
    public BatchIngestBeliefResponse ingestBatch(@Valid @RequestBody BatchIngestBeliefRequest request) {
        List<IngestBeliefResponse> results = request.beliefs().stream()
                .map(this::ingest)
                .toList();
        return BatchIngestBeliefResponse.from(request.beliefs().size(), results);
    }

    @PostMapping("/ingest/structured")
    @ResponseStatus(HttpStatus.CREATED)
    public IngestBeliefResponse ingestStructured(@Valid @RequestBody StructuredIngestBeliefRequest request) {
        return IngestBeliefResponse.from(ingestionService.ingestStructured(request));
    }

    @PostMapping("/ingest/structured/batch")
    @ResponseStatus(HttpStatus.CREATED)
    public BatchIngestBeliefResponse ingestStructuredBatch(@Valid @RequestBody BatchStructuredIngestBeliefRequest request) {
        List<IngestBeliefResponse> results = request.beliefs().stream()
                .map(this::ingestStructured)
                .toList();
        return BatchIngestBeliefResponse.from(request.beliefs().size(), results);
    }

    @GetMapping("/{beliefId:[0-9a-fA-F\\-]{36}}")
    public BeliefResponse get(@PathVariable UUID beliefId) {
        return BeliefResponse.from(queryService.get(beliefId));
    }

    @GetMapping
    public Page<BeliefResponse> search(
            @RequestParam(required = false) String entityId,
            @RequestParam(required = false) String relation,
            @RequestParam(required = false) BeliefStatus status,
            @RequestParam(required = false) BeliefType beliefType,
            @RequestParam(required = false) Double minConfidence,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) Instant createdAfter,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) Instant createdBefore,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "25") int size
    ) {
        PageRequest pageRequest = PageRequest.of(Math.max(0, page), Math.min(Math.max(1, size), 100),
                Sort.by(Sort.Direction.DESC, "updatedAt"));
        BeliefSearchCriteria criteria = new BeliefSearchCriteria(
                entityId,
                relation,
                status,
                beliefType,
                minConfidence,
                createdAfter,
                createdBefore
        );
        return queryService.search(criteria, pageRequest).map(BeliefResponse::from);
    }

    @GetMapping("/history/{beliefId}")
    public List<BeliefResponse> history(@PathVariable UUID beliefId) {
        return queryService.history(beliefId).stream().map(BeliefResponse::from).toList();
    }

    @GetMapping("/conflicts")
    public List<ConflictResponse> conflicts(@RequestParam(required = false) ConflictStatus status) {
        return queryService.conflicts(status).stream().map(ConflictResponse::from).toList();
    }

    @PostMapping("/conflicts/{conflictId}/resolve")
    public ResolveConflictResponse resolveConflict(
            @PathVariable UUID conflictId,
            @Valid @RequestBody ResolveConflictRequest request
    ) {
        return ResolveConflictResponse.from(conflictResolutionService.resolve(
                conflictId,
                request.winningBeliefId(),
                request.reason()
        ));
    }

    @GetMapping("/entity/{entityId}")
    public List<BeliefResponse> byEntity(@PathVariable String entityId) {
        return queryService.byEntity(entityId).stream().map(BeliefResponse::from).toList();
    }

    @GetMapping("/entity/{entityId}/as-of")
    public List<BeliefResponse> byEntityAsOf(
            @PathVariable String entityId,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) Instant at
    ) {
        return queryService.byEntityAsOf(entityId, at).stream().map(BeliefResponse::from).toList();
    }

    @GetMapping("/explain/{beliefId}")
    public ExplanationResponse explain(@PathVariable UUID beliefId) {
        return explainabilityService.explain(beliefId);
    }

    @GetMapping("/{beliefId:[0-9a-fA-F\\-]{36}}/audit")
    public List<AuditEventResponse> audit(@PathVariable UUID beliefId) {
        return auditLogService.forBelief(beliefId).stream().map(AuditEventResponse::from).toList();
    }

    @GetMapping("/stats")
    public BeliefStatsResponse stats() {
        return statsService.stats();
    }
}
