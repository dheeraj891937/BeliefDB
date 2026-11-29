package com.beliefdb.revision;

import com.beliefdb.domain.RelationMetadata;
import com.beliefdb.repository.RelationMetadataRepository;

import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

/**
 * Builds a {@link RelationMetadataService} backed by an in-memory (Mockito-stubbed)
 * repository, for unit tests that construct revision/grounding classes directly
 * without a Spring context. {@link #seededWithLegacyDefaults()} mirrors the
 * V4__relation_metadata.sql seed data, so tests written against the old hardcoded
 * RelationSemantics behavior (exclusive lives_in/works_at/preferred_topic) still work
 * unchanged.
 */
public final class TestRelationMetadata {
    private TestRelationMetadata() {
    }

    public static RelationMetadataService seededWithLegacyDefaults() {
        Map<String, RelationMetadata> store = new HashMap<>();
        store.put("lives_in", new RelationMetadata("lives_in", true, null));
        store.put("works_at", new RelationMetadata("works_at", true, null));
        store.put("preferred_topic", new RelationMetadata("preferred_topic", true, "disliked_topic"));
        store.put("disliked_topic", new RelationMetadata("disliked_topic", true, "preferred_topic"));
        store.put("location", new RelationMetadata("location", true, null));
        return backedBy(store);
    }

    public static RelationMetadataService empty() {
        return backedBy(new HashMap<>());
    }

    private static RelationMetadataService backedBy(Map<String, RelationMetadata> store) {
        RelationMetadataRepository repository = mock(RelationMetadataRepository.class);
        when(repository.findById(anyString())).thenAnswer(invocation ->
                Optional.ofNullable(store.get(invocation.getArgument(0, String.class))));
        when(repository.findByPairedRelation(anyString())).thenAnswer(invocation -> {
            String paired = invocation.getArgument(0, String.class);
            return store.values().stream()
                    .filter(metadata -> paired.equals(metadata.getPairedRelation()))
                    .toList();
        });
        when(repository.save(any(RelationMetadata.class))).thenAnswer(invocation -> {
            RelationMetadata metadata = invocation.getArgument(0);
            store.put(metadata.getRelation(), metadata);
            return metadata;
        });
        return new RelationMetadataService(repository);
    }
}
