package com.beliefdb.api;

import com.beliefdb.api.dto.BeliefResponse;
import com.beliefdb.api.dto.DivergenceResponse;
import com.beliefdb.api.dto.GroundBeliefRequest;
import com.beliefdb.api.dto.GroundedContextResponse;
import com.beliefdb.api.dto.GroundingActResponse;
import com.beliefdb.api.dto.GroundingExplanationResponse;
import com.beliefdb.api.dto.RecordGroundingOutcomeRequest;
import com.beliefdb.domain.BeliefPerspective;
import com.beliefdb.domain.DivergenceStatus;
import com.beliefdb.service.GroundingService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Grounding loop API: scan for divergences between the agent's world model and its
 * model of the human, plan cost-aware repair acts, and feed human outcomes back.
 */
@RestController
@RequestMapping("/api/v1/grounding")
public class GroundingController {
    private final GroundingService groundingService;

    public GroundingController(GroundingService groundingService) {
        this.groundingService = groundingService;
    }

    @PostMapping("/scan/{entityId}")
    public List<DivergenceResponse> scan(@PathVariable String entityId) {
        return groundingService.scan(entityId).stream().map(DivergenceResponse::from).toList();
    }

    @GetMapping("/context/{entityId}")
    public GroundedContextResponse context(@PathVariable String entityId) {
        return GroundedContextResponse.from(groundingService.groundedContext(entityId));
    }

    @GetMapping("/divergences")
    public List<DivergenceResponse> divergences(
            @RequestParam String entityId,
            @RequestParam(required = false) DivergenceStatus status
    ) {
        return groundingService.divergences(entityId, status).stream().map(DivergenceResponse::from).toList();
    }

    @PostMapping("/plan/{entityId}")
    @ResponseStatus(HttpStatus.CREATED)
    public List<GroundingActResponse> plan(@PathVariable String entityId) {
        return groundingService.plan(entityId).stream().map(GroundingActResponse::from).toList();
    }

    @GetMapping("/acts")
    public List<GroundingActResponse> acts(@RequestParam String entityId) {
        return groundingService.actsForEntity(entityId).stream().map(GroundingActResponse::from).toList();
    }

    @PostMapping("/acts/{actId}/outcome")
    public GroundingActResponse recordOutcome(
            @PathVariable UUID actId,
            @Valid @RequestBody RecordGroundingOutcomeRequest request
    ) {
        return GroundingActResponse.from(groundingService.recordOutcome(
                actId, request.outcome(), request.statement(), request.correctedRelation(), request.correctedValue(),
                Boolean.TRUE.equals(request.supersede())));
    }

    /**
     * The human verified a belief outside any grounding act (e.g. a yes/no check of an
     * ungrounded belief the agent already agrees with): stamp it grounded and set its confidence.
     */
    @PostMapping("/beliefs/{beliefId}/ground")
    public BeliefResponse groundBelief(@PathVariable UUID beliefId, @RequestBody GroundBeliefRequest request) {
        return BeliefResponse.from(groundingService.groundBelief(beliefId, request.confidence()));
    }

    /**
     * Archives an entity's active beliefs in one perspective -- e.g. before ingesting
     * a fresh AGENT_WORLD snapshot of a newly selected model, so beliefs about actions
     * the new model no longer has do not linger. {@code ungroundedOnly} keeps beliefs
     * the human has already confirmed or corrected.
     */
    @PostMapping("/retire/{entityId}")
    public Map<String, Integer> retire(
            @PathVariable String entityId,
            @RequestParam BeliefPerspective perspective,
            @RequestParam(defaultValue = "false") boolean ungroundedOnly
    ) {
        return Map.of("retired", groundingService.retire(entityId, perspective, ungroundedOnly));
    }

    @GetMapping("/acts/{actId}/explain")
    public GroundingExplanationResponse explain(@PathVariable UUID actId) {
        return GroundingExplanationResponse.from(groundingService.act(actId));
    }
}
