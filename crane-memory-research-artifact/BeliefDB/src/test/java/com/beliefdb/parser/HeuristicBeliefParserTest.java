package com.beliefdb.parser;

import com.beliefdb.domain.BeliefType;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class HeuristicBeliefParserTest {
    private final HeuristicBeliefParser parser = new HeuristicBeliefParser();

    @Test
    void parsesHypotheticalMoveAsTemporalLocationBelief() {
        ParsedBelief belief = parser.parse(new ParseBeliefCommand(
                "I may move to Germany next year.",
                "user-123",
                "USER",
                "conversation-1"
        ));

        assertThat(belief.entityId()).isEqualTo("user-123");
        assertThat(belief.relation()).isEqualTo("lives_in");
        assertThat(belief.value()).isEqualTo("germany");
        assertThat(belief.beliefType()).isEqualTo(BeliefType.HYPOTHETICAL);
        assertThat(belief.confidence()).isBetween(0.50, 0.75);
    }

    @Test
    void parsesCorrectionCueAndFavoritePreference() {
        ParsedBelief belief = parser.parse(new ParseBeliefCommand(
                "Actually Rust is my favorite.",
                "user",
                "USER",
                "conversation-2"
        ));

        assertThat(belief.relation()).isEqualTo("preferred_topic");
        assertThat(belief.value()).isEqualTo("rust");
        assertThat(belief.beliefType()).isEqualTo(BeliefType.OPINION);
        assertThat(belief.hasCue("correction")).isTrue();
        assertThat(belief.confidence()).isGreaterThan(0.85);
    }

    @Test
    void fallsBackToStatedAttributeWhenNoKnownPatternMatches() {
        ParsedBelief belief = parser.parse(new ParseBeliefCommand(
                "I use a split keyboard every day.",
                null,
                null,
                null
        ));

        assertThat(belief.entityId()).isEqualTo("user");
        assertThat(belief.entityType()).isEqualTo("USER");
        assertThat(belief.relation()).isEqualTo("stated_attribute");
        assertThat(belief.value()).contains("split keyboard");
    }
}
