package com.beliefdb.parser;

import com.beliefdb.domain.BeliefType;
import org.springframework.stereotype.Component;

import java.time.Instant;
import java.util.LinkedHashSet;
import java.util.Locale;
import java.util.Optional;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@Component
public class HeuristicBeliefParser implements BeliefParser {
    private static final Pattern MOVE_PATTERN = Pattern.compile("\\b(?:moved|move|moving)\\s+to\\s+([a-zA-Z][a-zA-Z\\s-]{1,80})");
    private static final Pattern LIVE_PATTERN = Pattern.compile("\\b(?:live|living|stay|staying)\\s+in\\s+([a-zA-Z][a-zA-Z\\s-]{1,80})");
    private static final Pattern LEARN_PATTERN = Pattern.compile("\\b(?:learning|learn|studying|study)\\s+([a-zA-Z0-9+#.\\s-]{1,80})");
    private static final Pattern PREFER_PATTERN = Pattern.compile("\\b(?:prefer|favorite|favourite|like|love)\\s+(?:is\\s+)?([a-zA-Z0-9+#.\\s-]{1,80})");
    private static final Pattern FAVORITE_PATTERN = Pattern.compile("\\b([a-zA-Z0-9+#.\\s-]{1,80})\\s+is\\s+my\\s+(?:favorite|favourite)");
    private static final Pattern DISLIKE_PATTERN = Pattern.compile("\\b(?:dislike|hate|don't like|do not like)\\s+([a-zA-Z0-9+#.\\s-]{1,80})");
    private static final Pattern WORK_PATTERN = Pattern.compile("\\b(?:work|working)\\s+(?:at|for)\\s+([a-zA-Z0-9&.\\s-]{1,80})");

    @Override
    public ParsedBelief parse(ParseBeliefCommand command) {
        String statement = normalizeStatement(command.statement());
        String lower = statement.toLowerCase(Locale.ROOT);
        Set<String> cues = extractCues(lower);
        BeliefType type = classify(lower, cues);
        Extraction extraction = extractRelationValue(statement, lower);
        double confidence = scoreConfidence(lower, type, cues, extraction);

        return new ParsedBelief(
                Optional.ofNullable(command.entityId()).filter(s -> !s.isBlank()).orElse("user"),
                Optional.ofNullable(command.entityType()).filter(s -> !s.isBlank()).orElse("USER"),
                null,
                extraction.relation(),
                extraction.value(),
                confidence,
                type,
                "Parsed from natural-language statement using deterministic cue extraction.",
                command.conversationId(),
                statement,
                Instant.now(),
                cues
        );
    }

    private static String normalizeStatement(String statement) {
        if (statement == null || statement.isBlank()) {
            throw new IllegalArgumentException("statement must not be blank");
        }
        return statement.trim();
    }

    private static BeliefType classify(String lower, Set<String> cues) {
        if (cues.contains("hypothetical")) {
            return BeliefType.HYPOTHETICAL;
        }
        if (cues.contains("intention")) {
            return BeliefType.INTENTION;
        }
        if (cues.contains("uncertain")) {
            return BeliefType.UNCERTAIN;
        }
        if (lower.contains("like") || lower.contains("love") || lower.contains("prefer")
                || lower.contains("favorite") || lower.contains("favourite")
                || lower.contains("hate") || lower.contains("dislike")) {
            return BeliefType.OPINION;
        }
        return BeliefType.FACT;
    }

    private static Set<String> extractCues(String lower) {
        Set<String> cues = new LinkedHashSet<>();
        if (containsAny(lower, "actually", "instead", "now", "rather", "correction")) {
            cues.add("correction");
        }
        if (containsAny(lower, "may ", "might ", "could ", "if ", "maybe", "possibly", "next year")) {
            cues.add("hypothetical");
        }
        if (containsAny(lower, "not sure", "unsure", "probably", "perhaps", "i think")) {
            cues.add("uncertain");
        }
        if (containsAny(lower, "plan to", "intend to", "going to", "want to", "will ")) {
            cues.add("intention");
        }
        if (containsAny(lower, "definitely", "certainly", "clearly", "absolutely")) {
            cues.add("certainty");
        }
        return cues;
    }

    private static boolean containsAny(String text, String... needles) {
        for (String needle : needles) {
            if (text.contains(needle)) {
                return true;
            }
        }
        return false;
    }

    private static Extraction extractRelationValue(String statement, String lower) {
        if (matches(DISLIKE_PATTERN, lower).isPresent()) {
            return new Extraction("disliked_topic", cleanValue(matches(DISLIKE_PATTERN, lower).orElseThrow()));
        }
        Optional<String> favorite = matches(FAVORITE_PATTERN, lower);
        if (favorite.isPresent()) {
            return new Extraction("preferred_topic", cleanValue(favorite.orElseThrow()));
        }
        Optional<String> preferred = matches(PREFER_PATTERN, lower);
        if (preferred.isPresent()) {
            return new Extraction("preferred_topic", cleanValue(preferred.orElseThrow()));
        }
        Optional<String> moved = matches(MOVE_PATTERN, lower);
        if (moved.isPresent()) {
            return new Extraction("lives_in", cleanValue(moved.orElseThrow()));
        }
        Optional<String> lives = matches(LIVE_PATTERN, lower);
        if (lives.isPresent()) {
            return new Extraction("lives_in", cleanValue(lives.orElseThrow()));
        }
        Optional<String> learning = matches(LEARN_PATTERN, lower);
        if (learning.isPresent()) {
            return new Extraction("learning_topic", cleanValue(learning.orElseThrow()));
        }
        Optional<String> work = matches(WORK_PATTERN, lower);
        if (work.isPresent()) {
            return new Extraction("works_at", cleanValue(work.orElseThrow()));
        }
        return fallbackExtraction(statement);
    }

    private static Optional<String> matches(Pattern pattern, String statement) {
        Matcher matcher = pattern.matcher(statement);
        if (matcher.find()) {
            return Optional.ofNullable(matcher.group(1));
        }
        return Optional.empty();
    }

    private static Extraction fallbackExtraction(String statement) {
        String value = statement
                .replaceFirst("(?i)^i\\s+(am|have|was|like|want|need|use)\\s+", "")
                .replaceAll("[.!?]+$", "")
                .trim();
        if (value.isBlank()) {
            value = statement;
        }
        return new Extraction("stated_attribute", cleanValue(value));
    }

    private static String cleanValue(String value) {
        return value
                .replaceAll("(?i)\\b(next year|now|actually|instead|rather|currently)\\b", "")
                .replaceAll("[.!?]+$", "")
                .trim();
    }

    private static double scoreConfidence(String lower, BeliefType type, Set<String> cues, Extraction extraction) {
        double score = switch (type) {
            case FACT -> 0.82;
            case OPINION -> 0.84;
            case INTENTION -> 0.72;
            case UNCERTAIN -> 0.55;
            case HYPOTHETICAL -> 0.64;
        };
        if (cues.contains("correction")) {
            score += 0.06;
        }
        if (cues.contains("certainty")) {
            score += 0.10;
        }
        if (lower.contains("not sure") || lower.contains("maybe")) {
            score -= 0.10;
        }
        if ("stated_attribute".equals(extraction.relation())) {
            score -= 0.08;
        }
        return Math.max(0.05, Math.min(0.99, score));
    }

    private record Extraction(String relation, String value) {
    }
}
