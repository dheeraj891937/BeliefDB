package com.beliefdb.api.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;

import java.util.List;

public record BatchStructuredIngestBeliefRequest(
        @NotEmpty List<@Valid StructuredIngestBeliefRequest> beliefs
) {
}
