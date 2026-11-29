package com.beliefdb.grounding;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.GroundingActType;

/**
 * Deterministic utterance templates for grounding acts. Kept trivial on purpose:
 * the engineering core is the decision, not the phrasing. An LLM renderer can
 * replace this without touching the policy.
 */
public final class GroundingUtterances {
    private GroundingUtterances() {
    }

    public static String render(GroundingActType actType, DivergenceFinding finding) {
        Belief agent = finding.agentBelief();
        Belief human = finding.humanBelief();
        return switch (actType) {
            case ASK -> human == null
                    ? "What is your current understanding of '%s'? I want to make sure we are aligned."
                            .formatted(agent.getRelation())
                    : "I have '%s = %s' but you seem to believe '%s'. Which is correct?"
                            .formatted(agent.getRelation(), agent.getValue(), human.getValue());
            case TELL -> human == null
                    ? "Heads up: I am working with '%s = %s'."
                            .formatted(agent.getRelation(), agent.getValue())
                    : "Note: based on my evidence, '%s' is '%s', not '%s'."
                            .formatted(agent.getRelation(), agent.getValue(), human.getValue());
            case CONFIRM -> "I am assuming '%s = %s'. Say the word if that is wrong."
                    .formatted(agent.getRelation(), agent.getValue());
            case SILENT -> "(no interruption: gap monitored silently)";
        };
    }
}
