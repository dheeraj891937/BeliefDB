package com.beliefdb.api;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.domain.RevisionAction;
import com.beliefdb.domain.RevisionStrategyType;
import com.beliefdb.explainability.ExplainabilityService;
import com.beliefdb.service.AuditLogService;
import com.beliefdb.revision.RevisionResult;
import com.beliefdb.service.BeliefIngestionService;
import com.beliefdb.service.BeliefQueryService;
import com.beliefdb.service.BeliefStatsService;
import com.beliefdb.service.ConflictResolutionService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class BeliefControllerTest {
    private final BeliefIngestionService ingestionService = mock(BeliefIngestionService.class);
    private final BeliefQueryService queryService = mock(BeliefQueryService.class);
    private final ExplainabilityService explainabilityService = mock(ExplainabilityService.class);
    private final ConflictResolutionService conflictResolutionService = mock(ConflictResolutionService.class);
    private final BeliefStatsService statsService = mock(BeliefStatsService.class);
    private final AuditLogService auditLogService = mock(AuditLogService.class);
    private final MockMvc mockMvc = MockMvcBuilders
            .standaloneSetup(new BeliefController(
                    ingestionService,
                    queryService,
                    explainabilityService,
                    conflictResolutionService,
                    statsService,
                    auditLogService
            ))
            .setControllerAdvice(new ApiExceptionHandler())
            .build();
    private final ObjectMapper objectMapper = new ObjectMapper();

    @Test
    void ingestsBeliefStatement() throws Exception {
        Belief belief = Belief.builder()
                .entityId("user-123")
                .entityType("USER")
                .relation("preferred_topic")
                .value("java")
                .confidence(0.84)
                .status(BeliefStatus.ACTIVE)
                .beliefType(BeliefType.OPINION)
                .sourceStatement("I like Java.")
                .build();

        when(ingestionService.ingest(any(), isNull(), any())).thenReturn(new RevisionResult(
                belief,
                RevisionAction.CREATE_NEW,
                RevisionStrategyType.WEIGHTED,
                "New belief created."
        ));

        mockMvc.perform(post("/api/v1/beliefs/ingest")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(new Request("I like Java.", "user-123"))))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.belief.entityId").value("user-123"))
                .andExpect(jsonPath("$.belief.relation").value("preferred_topic"))
                .andExpect(jsonPath("$.action").value("CREATE_NEW"));
    }

    private record Request(String statement, String entityId) {
    }
}
