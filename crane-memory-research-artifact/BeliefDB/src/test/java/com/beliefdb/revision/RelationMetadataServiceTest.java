package com.beliefdb.revision;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefType;
import com.beliefdb.parser.ParsedBelief;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;

class RelationMetadataServiceTest {
    @Test
    void detectsExclusiveRelationContradiction() {
        RelationMetadataService service = TestRelationMetadata.seededWithLegacyDefaults();
        Belief oldLocation = Belief.builder()
                .entityId("user")
                .entityType("USER")
                .relation("lives_in")
                .value("Hyderabad")
                .confidence(0.90)
                .beliefType(BeliefType.FACT)
                .sourceStatement("I live in Hyderabad.")
                .build();

        ParsedBelief newLocation = parsedBelief(null, "lives_in", "Bangalore");

        assertThat(service.isContradiction(oldLocation, newLocation)).isTrue();
    }

    @Test
    void undeclaredRelationDefaultsToNonExclusiveAndNeverContradicts() {
        RelationMetadataService service = TestRelationMetadata.empty();
        Belief existing = Belief.builder()
                .entityId("blocksworld")
                .subject("crane")
                .relation("can_lift")
                .value("heavy")
                .confidence(0.80)
                .beliefType(BeliefType.FACT)
                .sourceStatement("Crane can lift heavy blocks.")
                .build();

        ParsedBelief candidate = parsedBelief("crane", "can_lift", "light");

        assertThat(service.isExclusiveRelation("can_lift")).isFalse();
        assertThat(service.isContradiction(existing, candidate)).isFalse();
    }

    @Test
    void sameRelationOnDifferentSubjectsNeverContradictsEvenIfExclusive() {
        RelationMetadataService service = TestRelationMetadata.seededWithLegacyDefaults();
        service.declare("location", true, null);

        Belief craneLocation = Belief.builder()
                .entityId("blocksworld")
                .subject("crane")
                .relation("location")
                .value("bay-1")
                .confidence(0.80)
                .beliefType(BeliefType.FACT)
                .sourceStatement("The crane is in bay 1.")
                .build();

        ParsedBelief handLocation = parsedBelief("hand", "location", "bay-2");

        assertThat(service.isContradiction(craneLocation, handLocation)).isFalse();
    }

    @Test
    void sameSubjectSameExclusiveRelationDifferentValueContradicts() {
        RelationMetadataService service = TestRelationMetadata.seededWithLegacyDefaults();
        service.declare("location", true, null);

        Belief craneLocation = Belief.builder()
                .entityId("blocksworld")
                .subject("crane")
                .relation("location")
                .value("bay-1")
                .confidence(0.80)
                .beliefType(BeliefType.FACT)
                .sourceStatement("The crane is in bay 1.")
                .build();

        ParsedBelief movedCrane = parsedBelief("crane", "location", "bay-2");

        assertThat(service.isContradiction(craneLocation, movedCrane)).isTrue();
    }

    @Test
    void declareUpdatesExistingRelationInPlace() {
        RelationMetadataService service = TestRelationMetadata.empty();
        service.declare("can_lift", false, null);
        assertThat(service.isExclusiveRelation("can_lift")).isFalse();

        service.declare("can_lift", true, null);
        assertThat(service.isExclusiveRelation("can_lift")).isTrue();
    }

    @Test
    void registerIfAbsentNeverOverwritesAnAlreadyDeclaredRelation() {
        RelationMetadataService service = TestRelationMetadata.empty();
        service.declare("location", true, null);

        service.registerIfAbsent("location", null, null);

        assertThat(service.isExclusiveRelation("location")).isTrue();
    }

    private static ParsedBelief parsedBelief(String subject, String relation, String value) {
        return new ParsedBelief(
                "blocksworld",
                "DOMAIN",
                subject,
                relation,
                value,
                0.85,
                BeliefType.FACT,
                "test",
                "conversation",
                "test statement",
                Instant.now(),
                Set.of()
        );
    }
}
