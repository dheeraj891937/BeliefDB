package com.beliefdb.api;

import com.beliefdb.api.dto.RelationMetadataRequest;
import com.beliefdb.api.dto.RelationMetadataResponse;
import com.beliefdb.revision.RelationMetadataService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Declares a relation's semantics (exclusivity, pairing) independently of any belief
 * ever being ingested about it. This is how "can_lift is non-exclusive" or "location
 * is exclusive" gets decided -- deliberately separate from ingestion, since an
 * extraction step (e.g. an LLM belief parser) should only ever report facts, never
 * decide contradiction rules.
 */
@RestController
@RequestMapping("/api/v1/relations")
public class RelationMetadataController {
    private final RelationMetadataService relationMetadataService;

    public RelationMetadataController(RelationMetadataService relationMetadataService) {
        this.relationMetadataService = relationMetadataService;
    }

    @PutMapping("/{relation}")
    public RelationMetadataResponse declare(
            @PathVariable String relation,
            @Valid @RequestBody RelationMetadataRequest request
    ) {
        return RelationMetadataResponse.from(
                relationMetadataService.declare(relation, request.exclusive(), request.pairedRelation()));
    }
}
