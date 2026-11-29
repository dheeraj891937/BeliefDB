package com.beliefdb.revision;

import com.beliefdb.domain.RevisionStrategyType;
import org.springframework.stereotype.Component;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

@Component
public class RevisionStrategyFactory {
    private final Map<RevisionStrategyType, RevisionStrategy> strategies;

    public RevisionStrategyFactory(List<RevisionStrategy> strategies) {
        this.strategies = new EnumMap<>(RevisionStrategyType.class);
        for (RevisionStrategy strategy : strategies) {
            this.strategies.put(strategy.type(), strategy);
        }
    }

    public RevisionStrategy get(RevisionStrategyType type) {
        RevisionStrategyType selected = type == null ? RevisionStrategyType.WEIGHTED : type;
        if (selected == RevisionStrategyType.MANUAL) {
            throw new IllegalArgumentException("MANUAL is reserved for explicit conflict resolution, not ingestion.");
        }
        RevisionStrategy strategy = strategies.get(selected);
        if (strategy == null) {
            throw new IllegalArgumentException("No revision strategy registered for " + selected);
        }
        return strategy;
    }
}
