package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.RelationMetadata;
import com.beliefdb.parser.ParsedBelief;
import com.beliefdb.repository.RelationMetadataRepository;
import org.springframework.stereotype.Service;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Data-driven replacement for the old hardcoded {@code RelationSemantics}. Relation
 * exclusivity and pairing are rows in {@code relation_metadata}, not a compiled-in
 * list, so a caller (e.g. an external belief parser) can introduce brand-new relation
 * names at runtime without a redeploy. An undeclared relation defaults to
 * non-exclusive/unpaired -- ingesting a claim about it never blocks or fails, it
 * simply does not participate in contradiction detection until its semantics are
 * declared (via {@link #declare} or auto-registration on first ingest).
 *
 * <p>Contradiction and "same family" checks are subject-aware: two beliefs about
 * different subjects (e.g. "crane.can_lift" vs "hand.can_lift") never interact, even
 * if they share a relation. Beliefs with no subject (the original single-entity use
 * case) are treated as sharing the implicit null subject, exactly as before this
 * class existed.
 */
@Service
public class RelationMetadataService {
    private final RelationMetadataRepository repository;

    public RelationMetadataService(RelationMetadataRepository repository) {
        this.repository = repository;
    }

    public List<String> relatedRelations(String relation) {
        Set<String> related = new LinkedHashSet<>();
        related.add(relation);
        repository.findById(relation).ifPresent(metadata -> {
            if (metadata.getPairedRelation() != null) {
                related.add(metadata.getPairedRelation());
            }
        });
        repository.findByPairedRelation(relation).forEach(metadata -> related.add(metadata.getRelation()));
        return List.copyOf(related);
    }

    public boolean isContradiction(Belief existing, ParsedBelief candidate) {
        return isContradiction(
                existing.getNormalizedSubject(),
                existing.getRelation(),
                existing.getNormalizedValue(),
                candidate.subject() == null ? null : Belief.normalize(candidate.subject()),
                candidate.relation(),
                Belief.normalize(candidate.value())
        );
    }

    public boolean isContradiction(Belief a, Belief b) {
        return isContradiction(
                a.getNormalizedSubject(), a.getRelation(), a.getNormalizedValue(),
                b.getNormalizedSubject(), b.getRelation(), b.getNormalizedValue()
        );
    }

    public boolean isExclusiveRelation(String relation) {
        return repository.findById(relation).map(RelationMetadata::isExclusive).orElse(false);
    }

    /** Idempotent: only creates a row (as non-exclusive/unpaired) if the relation has never been seen. */
    public RelationMetadata registerIfAbsent(String relation, Boolean exclusive, String pairedRelation) {
        return repository.findById(relation).orElseGet(() -> repository.save(
                new RelationMetadata(relation, Boolean.TRUE.equals(exclusive), pairedRelation)));
    }

    /** Explicit upsert -- how a relation's semantics are declared independently of any ingested belief. */
    public RelationMetadata declare(String relation, boolean exclusive, String pairedRelation) {
        return repository.findById(relation)
                .map(existing -> {
                    existing.update(exclusive, pairedRelation);
                    return repository.save(existing);
                })
                .orElseGet(() -> repository.save(new RelationMetadata(relation, exclusive, pairedRelation)));
    }

    private boolean isContradiction(
            String subjectA, String relationA, String normalizedValueA,
            String subjectB, String relationB, String normalizedValueB
    ) {
        if (!Objects.equals(subjectA, subjectB)) {
            return false;
        }
        boolean sameRelation = relationA.equals(relationB);
        if (sameRelation && isExclusiveRelation(relationA)) {
            return !normalizedValueA.equals(normalizedValueB);
        }
        boolean paired = isPaired(relationA, relationB);
        return paired && normalizedValueA.equals(normalizedValueB);
    }

    private boolean isPaired(String relationA, String relationB) {
        return repository.findById(relationA)
                .map(metadata -> relationB.equals(metadata.getPairedRelation()))
                .orElse(false)
                || repository.findById(relationB)
                .map(metadata -> relationA.equals(metadata.getPairedRelation()))
                .orElse(false);
    }
}
