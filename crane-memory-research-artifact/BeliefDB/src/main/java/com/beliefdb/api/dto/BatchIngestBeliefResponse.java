package com.beliefdb.api.dto;

import java.util.List;

public record BatchIngestBeliefResponse(
        int requested,
        int succeeded,
        List<IngestBeliefResponse> results
) {
    public static BatchIngestBeliefResponse from(int requested, List<IngestBeliefResponse> results) {
        return new BatchIngestBeliefResponse(requested, results.size(), results);
    }
}
