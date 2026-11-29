package com.beliefdb.grounding;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Tunable economics of the grounding policy. Costs and budget share one unit scale
 * where 1.0 roughly equals "the most severe possible unrepaired divergence".
 */
@ConfigurationProperties(prefix = "beliefdb.grounding")
public record GroundingProperties(
        double askCost,
        double tellCost,
        double confirmCost,
        double maxBudget,
        long budgetWindowMinutes,
        double minNetUtility,
        double criticalExpectedCost,
        double relevanceHalfLifeHours,
        double groundingFreshnessHours
) {
    public GroundingProperties {
        if (askCost <= 0) {
            askCost = 0.30;
        }
        if (tellCost <= 0) {
            tellCost = 0.12;
        }
        if (confirmCost <= 0) {
            confirmCost = 0.18;
        }
        if (maxBudget <= 0) {
            maxBudget = 1.0;
        }
        if (budgetWindowMinutes <= 0) {
            budgetWindowMinutes = 30;
        }
        if (criticalExpectedCost <= 0) {
            criticalExpectedCost = 0.75;
        }
        if (relevanceHalfLifeHours <= 0) {
            relevanceHalfLifeHours = 24.0;
        }
        if (groundingFreshnessHours <= 0) {
            groundingFreshnessHours = 72.0;
        }
    }
}
