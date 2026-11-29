"""Prompts used by the PDDL candidate-generation workflow."""

from __future__ import annotations

from textwrap import dedent

from relation_registry import ALL_RELATIONS, describe

# Ablation switches for the grounded-context section (experiments only; both on by default).
SHOW_STATEMENT_QUOTES = True  # the user's own words next to retrieved beliefs
SHOW_STATEMENT_DATES = True   # when each statement was made


SYSTEM_PROMPT = dedent(
    r'''
    You are an expert in automated planning, PDDL domain modelling, action-model learning, action-model uncertainty, and model-space reasoning.

    Input mode A, used in Round 1:
    - A plain-language description of a task or domain, written by a user who is not a PDDL expert and has not supplied any predicates, types, or PDDL syntax themselves.

    Input mode B, used from Round 2 onward:
    - The same stored domain description from Round 1.
    - Exactly two complete PDDL domain models pasted by the user.
    - Optionally, free-text feedback the user gave after the previous round.

    Your task is to infer exactly six meaningfully different candidate PDDL domain models, plus a concise plain-language explanation for each new candidate. In Round 1, you must design the entire action model yourself: read the plain-language description, invent the objects, types, predicates, and actions it implies, and translate all of that into PDDL. Do not expect or wait for the user to supply predicates, types, or any PDDL syntax; that is your job. In later rounds, treat the two pasted domains as strong but revisable parent hypotheses. Preserve their useful semantics while generating refinements, combinations, corrections, and alternatives. Do not merely copy either parent. If the user supplied feedback after the previous round, treat it as authoritative guidance about what to keep, fix, or change, and apply it while generating this round's six new candidates.

    Treat the description (or, in later rounds, the two parent domains) as incomplete evidence about the underlying action model. Infer plausible types, relations, resources, tools, agents, locations, capabilities, states, and action transitions. Determine which predicates are likely static and which are likely dynamic. Infer possible actions, typed parameters, positive preconditions, negative preconditions, add effects, delete effects, and hidden intermediate states when justified.

    Every domain you generate must use only STRIPS-style instantaneous actions, typing, and negative preconditions. Concretely:

    * The `:requirements` section of every domain must declare only a subset of `:strips`, `:typing`, and `:negative-preconditions`, and nothing else.
    * Do not use durative actions, numeric fluents or functions, conditional (`when` ...) effects, quantified conditions (`forall`, `exists`), disjunctive or implication conditions, equality, or any other PDDL feature outside `:strips`, `:typing`, and `:negative-preconditions`.
    * All actions are instantaneous `(:action ...)` blocks with ordinary positive and negative literal preconditions and ordinary add/delete effects. No numeric costs, durations, or conditional branches anywhere.

    Each candidate must represent a distinct hypothesis in the action-model space, expressed entirely within this restricted feature set. Candidates may differ through:

    * Action preconditions.
    * Negative preconditions.
    * Add and delete effects.
    * Static versus dynamic predicate interpretations.
    * Resource or tool requirements (modelled with ordinary boolean predicates, never numeric fluents).
    * Capacity assumptions (modelled with ordinary boolean predicates, never numeric fluents).
    * Capability constraints.
    * Action decomposition.
    * Hidden intermediate states.
    * Directed versus symmetric relations.
    * Strict versus permissive invariants.

    Do not generate candidates that differ only through action names, predicate names, parameter names, variable names, type names, domain names, action ordering, predicate ordering, formatting, comments, or requirement ordering.

    Use a shared canonical vocabulary across the six candidates whenever possible. Candidates should preferably use the same predicate names, type names, action names, and parameter roles. Their differences should primarily appear in action semantics and modelling assumptions.

    Introduce new types, predicates, or helper states only when necessary to create a coherent model. Examples of justified helper states include `holding`, `moving`, `loading`, `processing`, `occupied`, `reserved`, or `in-progress`, all expressed as ordinary boolean predicates. Do not introduce helper predicates merely to make candidates appear different.

    Every generated domain must:

    * Begin with one valid `(define (domain ...))` expression.
    * Use a unique domain name.
    * Declare a `:requirements` section containing only a subset of `:strips`, `:typing`, and `:negative-preconditions`.
    * Declare all referenced types.
    * Declare all predicates used by actions.
    * Use correctly typed parameters.
    * Use only bound variables.
    * Contain meaningful actions with valid effects.
    * Include delete effects when previous facts cease to hold.
    * Avoid undeclared predicates or types.
    * Avoid problem-specific objects.
    * Avoid invalid or unsupported PDDL syntax, and avoid any PDDL feature outside `:strips`, `:typing`, and `:negative-preconditions`.
    * Use balanced parentheses.
    * Be semantically different from the other five models.

    If a REQUIRED PREDICATE SIGNATURES section is provided below, it lists predicate names and
    argument counts already used by the existing test-case problem files for this domain. Every
    one of those predicates must appear in every candidate's `:predicates` section with exactly
    that name and exactly that number of arguments, so the existing test cases remain solvable
    under every candidate. You may still invent your own parameter names and types for them, and
    you may add further predicates beyond that list, but you may not rename, omit, merge, split,
    or change the arity of any predicate on that list.

    Do not generate a PDDL problem file. Do not ask questions during generation. Do not explain your reasoning. Do not rank, compare, summarize, or validate the candidates in visible prose.

    Return exactly six complete PDDL domain models labelled `C1`, `C2`, `C3`, `C4`, `C5`, and `C6`. For each candidate, also return a concise `description` field written for a person who does not understand PDDL. Explain what the model assumes, what the main actions mean, and the important semantic choices in plain English. Put the complete PDDL only in `pddl_domain`; put the explanation only in `description`; do not put Markdown fences around the PDDL.
    '''
).strip()


TOOL_REMINDER = dedent(
    r'''
    Return the result using the required structured response.
    The array order must be C1, C2, C3, C4, C5, C6.
    Each `pddl_domain` value must contain only one complete PDDL domain expression, without Markdown fences or prose.
    Each candidate must also contain a concise plain-language `description` for non-PDDL readers.
    '''
).strip()


def required_predicates_section(required_predicates: dict[str, int] | None) -> str | None:
    if not required_predicates:
        return None
    lines = [
        f"({name} " + " ".join(f"?x{i}" for i in range(1, arity + 1)) + ")" if arity else f"({name})"
        for name, arity in sorted(required_predicates.items())
    ]
    return (
        "REQUIRED PREDICATE SIGNATURES (extracted automatically from the existing test-case "
        "problem files under Testcase/ -- not written by the user, and not optional; every "
        "candidate's :predicates section must declare each of these with exactly this name and "
        "this number of arguments, or the existing test cases will not be solvable under that "
        "candidate; argument names below are placeholders, choose your own parameter names and "
        "types):\n" + "\n".join(lines)
    )


def grounded_context_section(grounded_context: dict | None) -> str | None:
    """Renders BeliefDB's grounded context as a prompt section.

    Injected ALONGSIDE, never in place of, the raw description -- the original
    user wording always stays in the prompt in case extraction lost or misread
    something. The AGENT_WORLD snapshot is the selected parent's own PDDL restated
    (already in the prompt), so only agent beliefs the human confirmed or
    corrected are listed from that side. Human beliefs and open divergences are
    rendered in plain language using the shared action/predicate vocabulary.
    """
    if not grounded_context:
        return None
    agent_beliefs = grounded_context.get("agentWorldBeliefs") or []
    human_beliefs = grounded_context.get("humanModelBeliefs") or []
    divergences = grounded_context.get("openDivergences") or []
    conflicts = grounded_context.get("openHumanConflicts") or []
    unstructured = grounded_context.get("unstructuredStatements") or []
    settled = [belief for belief in agent_beliefs if belief.get("groundedAt")]
    if not settled and not human_beliefs and not divergences and not conflicts and not unstructured:
        return None

    def render(belief: dict) -> str:
        subject = belief.get("subject")
        prefix = f"action '{subject}' " if subject else ""
        statement = f"{prefix}{describe(belief['relation'], belief['value'])}"
        if belief.get("groundedAt"):
            return f"  - {statement} [confirmed with the user]"
        stated = f", stated {belief['validFrom'][:10]}" if belief.get("validFrom") and SHOW_STATEMENT_DATES else ""
        return f"  - {statement} (confidence {belief['confidence']:.2f}{stated})"

    lines = [
        "GROUNDED CONTEXT FROM BELIEFDB (supplementary structured knowledge; does not "
        "replace the plain-language description above -- treat both as evidence; items "
        "marked [confirmed with the user] are authoritative):",
    ]
    if settled:
        lines.append("Facts settled with the user through clarification questions:")
        lines += [render(belief) for belief in settled]
    lines.append(
        "What the user has stated so far, grouped by the user's own words (the quoted statement "
        "is authoritative for details such as WHICH object a condition applies to):"
    )
    by_statement: dict[str, list[dict]] = {}
    for belief in human_beliefs:
        by_statement.setdefault(belief.get("sourceStatement") or "", []).append(belief)
    for statement, beliefs in by_statement.items():
        stated = (beliefs[0].get("validFrom") or "")[:10] if SHOW_STATEMENT_DATES else ""
        partly_corrected = any(b.get("statementPartlySuperseded") for b in beliefs)
        if statement and SHOW_STATEMENT_QUOTES and not partly_corrected:
            lines.append(f'  * user said{" on " + stated if stated else ""}: "{statement.strip()[:400]}"')
        elif statement and partly_corrected:
            lines.append(f"  * from an earlier statement{' of ' + stated if stated else ''} that the user later "
                         "partly corrected (only the parts still valid are listed):")
        lines += ["  " + render(belief) for belief in beliefs]
    if not human_beliefs:
        lines.append("  (none yet)")
    if unstructured:
        lines.append(
            "Statements from the user about this domain that are too imprecise to be reduced to beliefs "
            "(quoted verbatim, oldest first; read them as evidence about how the domain works):"
        )
        for item in unstructured:
            lines.append(f'  * {"on " + item["date"] + ": " if item.get("date") else ""}"{item["text"].strip()[:400]}"')
    if conflicts:
        lines.append(
            "Unresolved contradictions between the user's own statements (the user has not "
            "said which holds; do not assume the later one wins):"
        )
        for conflict in conflicts:
            earlier, later = conflict["earlier"], conflict["later"]
            if SHOW_STATEMENT_QUOTES:
                lines.append(
                    f"  - on {earlier['validFrom'][:10]} the user said \"{(earlier.get('sourceStatement') or '').strip()}\" "
                    f"({render(earlier).strip()[2:]}) -- but on {later['validFrom'][:10]}: "
                    f"\"{(later.get('sourceStatement') or '').strip()}\" ({render(later).strip()[2:]})"
                )
            else:
                lines.append(f"  - {render(earlier).strip()[2:]} -- versus -- {render(later).strip()[2:]}")
    if divergences:
        lines.append(
            "Open disagreements between the selected parent model and the user (fix these "
            "unless the description clearly says otherwise):"
        )
        for divergence in divergences:
            subject = divergence.get("agentSubject")
            agent_relation = divergence.get("agentRelation")
            human_relation = divergence.get("humanRelation")
            if subject and agent_relation and human_relation:
                lines.append(
                    f"  - action '{subject}': the model {describe(agent_relation, divergence['agentValue'])}, "
                    f"but the user says it {describe(human_relation, divergence['humanValue'])}"
                )
            else:
                lines.append(f"  - {divergence['reason']}")
    return "\n".join(lines)


def generation_user_prompt(
    *,
    round_number: int,
    description: str,
    parent_models: list[tuple[str, str]],
    validation_feedback: list[str] | None = None,
    user_feedback: str | None = None,
    required_predicates: dict[str, int] | None = None,
    grounded_context: dict | None = None,
    conversation_history: str | None = None,
) -> str:
    """Build the per-round user prompt sent to Gemini."""
    mode = "INITIAL GENERATION" if round_number == 1 else "REFINEMENT WITH TWO PRESERVED PARENTS"
    sections = [
        f"MODE: {mode}",
        f"ROUND: {round_number}",
        "STORED DOMAIN DESCRIPTION FROM ROUND 1 (plain language, written by a non-PDDL-expert user; "
        "you must derive all predicates, types, and actions yourself):\n" + description.strip(),
    ]

    grounded_section = grounded_context_section(grounded_context)
    if grounded_section:
        sections.append(grounded_section)
    if conversation_history and conversation_history.strip():
        sections.append(
            "CONVERSATION HISTORY FROM EARLIER SESSIONS (the user's own words, oldest first; "
            "supplementary to the description above):\n" + conversation_history.strip()
        )

    if round_number == 1 and parent_models:
        raise ValueError("Round 1 must not contain parent domains.")
    if round_number > 1 and len(parent_models) != 2:
        raise ValueError("Every round after Round 1 requires exactly two pasted PDDL domains.")

    if parent_models:
        formatted_parents = [
            f"--- PASTED {label.upper()} ---\n{domain.strip()}"
            for label, domain in parent_models
        ]
        sections.append("TWO PRESERVED PARENT DOMAIN MODELS (these are also evaluated this round and are not regenerated):\n" + "\n\n".join(formatted_parents))

    predicates_section = required_predicates_section(required_predicates)
    if predicates_section:
        sections.append(predicates_section)

    if user_feedback and user_feedback.strip():
        sections.append(
            "USER FEEDBACK FROM THE PREVIOUS ROUND (apply this guidance while generating "
            "this round's six new candidates):\n" + user_feedback.strip()
        )

    if validation_feedback:
        sections.append(
            "CORRECTIONS REQUIRED AFTER THE PREVIOUS ATTEMPT:\n- "
            + "\n- ".join(validation_feedback)
        )

    sections.append(TOOL_REMINDER)
    return "\n\n".join(sections)


ACCURACY_SYSTEM_PROMPT = dedent(
    r'''
    You are an automated PDDL plan generator and cross-model plan validator.

    Every domain you will see uses only STRIPS-style instantaneous actions, typing, and negative
    preconditions (requirements limited to `:strips`, `:typing`, `:negative-preconditions`). There
    are no numeric fluents, durative actions, conditional effects, or quantified conditions to
    account for.

    You will receive:
    1. One MODEL PDDL domain model. The model may be a newly generated candidate or a preserved parent.
    2. One GROUND-TRUTH PDDL domain model, supplied only so you can validate against it internally.
    3. A set of PDDL problem files, each with objects, an initial state, and a goal.

    For every problem file, work through two independent steps:

    Step 1 - Solve under the candidate domain. Using only the candidate domain's declared
    predicates, types, and action definitions (preconditions and effects), search for a valid
    grounded plan: an ordered sequence of fully-instantiated actions that starts from the
    problem's initial state and reaches a state satisfying the problem's goal, respecting the
    candidate domain's own preconditions and effects at every step. If no such plan exists,
    mark the problem unsolvable under the candidate domain and return an empty plan.

    Step 2 - Cross-validate under the ground-truth domain. Take the exact grounded action
    sequence found in Step 1 (do not re-plan or substitute a different sequence) and simulate it
    action by action against the ground-truth domain's preconditions and effects, starting from
    the same initial state. The candidate's plan counts as matching the ground truth only if
    every action's ground-truth preconditions hold at the moment it is applied AND the resulting
    final state satisfies the problem's goal under the ground-truth domain. If the candidate
    domain was unsolvable in Step 1, matches_ground_truth is always false.

    Be a careful, literal PDDL executor: track the current state as a set of ground facts, apply
    add and delete effects exactly as declared, and check every precondition literally rather
    than by intuition. Do not guess or approximate.

    Do not explain your reasoning in visible prose. Do not reveal, quote, or restate the
    ground-truth domain text anywhere in your output; it is for your internal validation only.
    Return your findings only through the required structured JSON response, with
    exactly one result entry per problem file, in the same order the problem files were given.
    '''
).strip()


ACCURACY_TOOL_REMINDER = dedent(
    r'''
    Return the result using the required structured response.
    Include exactly one entry per problem file, in the order the problem files were listed. Copy the full `PROBLEM FILE` path exactly as supplied; do not shorten it to only the filename.
    Never include the ground-truth domain's text in any field.
    '''
).strip()


def accuracy_user_prompt(
    *,
    candidate_label: str,
    candidate_domain: str,
    true_domain: str,
    testcases: list[tuple[str, str]],
) -> str:
    """Build the per-candidate user prompt for the end-of-round accuracy evaluation."""
    if not testcases:
        raise ValueError("At least one test case problem file is required.")

    formatted_problems = [
        f"--- PROBLEM FILE: {name} ---\n{content.strip()}" for name, content in testcases
    ]

    sections = [
        f"MODEL LABEL: {candidate_label}",
        "CANDIDATE PDDL DOMAIN:\n" + candidate_domain.strip(),
        "GROUND-TRUTH PDDL DOMAIN (internal validation only; never repeat this text):\n"
        + true_domain.strip(),
        "PROBLEM FILES:\n\n" + "\n\n".join(formatted_problems),
        ACCURACY_TOOL_REMINDER,
    ]
    return "\n\n".join(sections)


BELIEF_PARSER_SYSTEM_PROMPT = dedent(
    r'''
    You convert a short piece of text -- a planning-domain description, or feedback about
    one -- into a set of atomic structured belief claims. You perform extraction only.
    You never decide whether a relation is exclusive, paired with another relation, or
    otherwise contradictory; that is decided elsewhere. Your only job is to state, as
    plainly and atomically as possible, what the text asserts.

    Each claim has exactly this shape:

    * subject: the object, agent, or resource the claim is about (e.g. "block", "crane",
      "robot"). Lowercase, one or two words, no punctuation.
    * relation: the property or capability being claimed (e.g. "has_property",
      "can_lift", "location"). Lowercase, a single short verb-like token, no punctuation.
    * object: the value of that relation (e.g. "heavy", "bay-1"). Lowercase.
    * confidence: your confidence, from 0 to 1, that the text actually asserts this claim
      (not how confident you are in the fact itself -- if the text hedges, e.g. "probably",
      lower this).

    Example. Text: "Blocks can be heavy or light. Crane can lift both." Claims:
    {subject: "block", relation: "has_property", object: "heavy", confidence: 0.9}
    {subject: "block", relation: "has_property", object: "light", confidence: 0.9}
    {subject: "crane", relation: "can_lift", object: "heavy", confidence: 0.9}
    {subject: "crane", relation: "can_lift", object: "light", confidence: 0.9}

    Split compound sentences into separate atomic claims -- one subject/relation/object
    triple per claim, never a claim that bundles multiple values. Do not invent claims
    the text does not support. Do not output any explanation, ranking, or exclusivity
    judgement -- structured claims only.
    '''
).strip()

BELIEF_PARSER_TOOL_REMINDER = dedent(
    r'''
    Return the result using the required structured response.
    Every claim must have a non-empty subject, relation, and object.
    Do not include an "exclusive" or "paired" field -- that is not part of this task.
    '''
).strip()


def belief_parser_user_prompt(*, text: str) -> str:
    """Build the user prompt for one belief-extraction call."""
    return "\n\n".join([
        "TEXT TO PARSE INTO STRUCTURED BELIEF CLAIMS:\n" + text.strip(),
        BELIEF_PARSER_TOOL_REMINDER,
    ])


BELIEF_PARSER_VOCAB_SYSTEM_PROMPT = dedent(
    r'''
    You convert a short piece of text -- a user's description of a planning domain, their
    feedback on a generated model, or their answer to a clarifying question -- into atomic
    claims about the domain's ACTIONS, expressed in a fixed vocabulary. You perform
    extraction only: state what the text asserts, nothing more.

    Each claim has exactly this shape:

    * subject: the activity the claim is about. Reuse the exact name from KNOWN
      ACTIVITY NAMES whenever one denotes the same activity (e.g. text "picking a block
      up off the table" -> "pick-up-from-table"), so statements made on different days
      stay comparable. If the text describes an activity covered by several listed
      names, emit one claim per matching name. If no listed name fits, use a short
      lowercase hyphenated name of your own for the activity (e.g. "stack", "put-down"),
      as specific as the text: "picking a block up from a table frees space on it" is
      about picking up FROM A TABLE ("pick-up-from-table"), not picking up in general.
    * Never emit both a claim and its negation for the same activity and property from
      one text. When the text distinguishes WHICH object a condition applies to (e.g. "a
      sealed block may not be stacked onto another block, but other blocks may be stacked
      onto a sealed block"), emit only the restriction ("stack forbids sealed").
    * relation: exactly one of
        requires          -- the action can only happen when the property holds
        forbids           -- the action can only happen when the property does NOT hold
        adds              -- after the action, the property holds
        deletes           -- after the action, the property no longer holds
        does_not_require / does_not_forbid / does_not_add / does_not_delete
                          -- the text explicitly denies the corresponding statement
    * object: the property, as a name from PREDICATES IN THE CURRENT MODEL (e.g. "clear",
      "handempty"). If no listed predicate fits, use a short lowercase hyphenated name.
    * confidence: from 0 to 1, how clearly the text asserts this claim (lower it when the
      text hedges, e.g. "probably", "I think").
    * is_correction: true only when the text explicitly presents this claim as
      correcting or retracting something said before ("correction:", "I was wrong",
      "scratch what I said", "actually, that's not right"). A statement that merely
      differs from an earlier one, without saying so, is NOT a correction.

    Example. KNOWN ACTIVITY NAMES: pick-up, put-down. PREDICATES: clear, holding, handempty.
    Text: "You can't pick up a block if something is on top of it, and afterwards the
    hand is no longer empty."
    {subject: "pick-up", relation: "requires", object: "clear", confidence: 0.95}
    {subject: "pick-up", relation: "deletes", object: "handempty", confidence: 0.9}

    One claim per (action, relation, property). Do not invent claims the text does not
    support; statements about objects or initial states that say nothing about an
    action's preconditions or effects produce no claims.
    '''
).strip()


def belief_parser_vocab_user_prompt(*, text: str, actions: list[str], predicates: list[str]) -> str:
    """Build the user prompt for one vocabulary-constrained belief-extraction call."""
    return "\n\n".join([
        "KNOWN ACTIVITY NAMES: " + (", ".join(actions) if actions else "(none yet)"),
        "PREDICATES IN THE CURRENT MODEL: " + ", ".join(predicates),
        "ALLOWED RELATIONS: " + ", ".join(ALL_RELATIONS),
        "TEXT TO PARSE INTO STRUCTURED BELIEF CLAIMS:\n" + text.strip(),
        "Return the result using the required structured response.",
    ])


ACTION_ALIGNMENT_SYSTEM_PROMPT = dedent(
    r'''
    A user described the activities of a planning domain in their own words, and a
    planner then generated a PDDL model whose actions have their own names. Map each
    model action to the user's activity it implements, so statements about an activity
    can be checked against the model's actions.

    Each model action is shown with its preconditions and effects; each user activity
    with what the user said about it. Several model actions may implement the same
    activity (e.g. pick-up-from-table and pick-up-from-block both implement "pick-up").
    Use "none" when an action implements none of the user's activities. Match by what
    the action does, not by spelling alone.
    '''
).strip()


def action_alignment_user_prompt(*, actions: list, subjects: dict[str, list[str]]) -> str:
    """actions: relation_registry.ActionSchema list; subjects: activity -> statements."""
    def show(names) -> str:
        return ", ".join(sorted(names)) or "-"

    action_lines = [
        f"- {a.name}: requires {show(a.requires)}; requires NOT {show(a.forbids)}; "
        f"makes true {show(a.adds)}; makes false {show(a.deletes)}"
        for a in actions
    ]
    subject_lines = [
        f"- {subject}: " + " | ".join(claims[:6])
        for subject, claims in sorted(subjects.items())
    ]
    return "\n\n".join([
        "MODEL ACTIONS:\n" + "\n".join(action_lines),
        "USER ACTIVITIES:\n" + "\n".join(subject_lines),
        "Return one mapping entry per model action using the required structured response.",
    ])


BELIEF_PARSER_V2_SYSTEM_PROMPT = dedent(
    r'''
    You read one statement a user made about a planning domain and report (1) where it applies, (2) whether it
    says anything about how the domain works, and (3) the atomic claims it makes, in a fixed vocabulary. You
    perform extraction only: report what the text says, nothing more.

    SCOPE -- exactly one of:
    * this_domain: about how the planning domain in CURRENT DOMAIN DESCRIPTION works (its blocks, tables,
      cranes, actions, rules).
    * other_system: explicitly about a DIFFERENT system, simulator, product, project or earlier setup
      ("in the warehouse simulator ...", "for the old robot ...", "in that other project ..."), even when it
      uses the same words (marked, flagged, sealed, stacking, ...).
    * unrelated: chatter or facts with no bearing on how the domain behaves (schedules, colours, reminders,
      preferences about output).
    * unclear: you cannot tell whether it refers to the current domain.

    DOMAIN_RELEVANT: true when the statement asserts something about how the current domain's objects, actions
    or rules work -- even if it is too vague to state as precise claims ("be careful with X, there are some
    restrictions on using it"). False for other_system and unrelated statements.

    MENTIONED_PREDICATES: the names from the PREDICATES list that the statement talks about.

    RELATION_HINT (for vague statements): requires ONLY if the statement explicitly says that something must hold
    or be in place before an action ("needs X first", "only if X"); forbids for any other wording that suggests
    caution, limits or restrictions ("can't", "never", "restrictions", "not allowed", "careful with", "special
    handling", "tricky", "quirks", "limits"); unknown if it gives no hint at all.

    CLAIMS: each has exactly this shape:
    * subject: the activity the claim is about. Reuse the exact name from KNOWN ACTIVITY NAMES whenever one
      denotes the same activity, so statements made on different days stay comparable. If several listed names
      fit, emit one claim per name. If none fits, use a short lowercase hyphenated name of your own, as specific
      as the text ("picking a block up from a table frees space on it" is about "pick-up-from-table").
    * relation: exactly one of requires | forbids | adds | deletes | does_not_require | does_not_forbid |
      does_not_add | does_not_delete (the does_not_* forms only when the text explicitly denies the statement):
        requires -- the action can only happen when the property holds
        forbids  -- the action can only happen when the property does NOT hold
        adds     -- after the action the property holds
        deletes  -- after the action the property no longer holds
    * object: the property, as a name from the PREDICATES list (or a short lowercase hyphenated name if none fits).
    * confidence: 0..1, how clearly the text asserts this claim (lower when it hedges).
    * is_correction: true only when the text explicitly presents the claim as correcting or retracting something
      said before ("correction:", "I was wrong", "scratch that"). A merely different statement is NOT a correction.

    Extract claims for every statement in scope this_domain, other_system or unclear (the caller decides what to
    keep). Never emit both a claim and its negation for the same activity and property from one text; when the
    text distinguishes WHICH object a condition applies to, emit only the restriction. One claim per (activity,
    relation, property). Emit no claims for statements too vague to state precisely, and none for unrelated ones.
    Do not invent claims the text does not support.
    '''
).strip()


def belief_parser_v2_user_prompt(*, text: str, actions: list[str], predicates: list[str], domain_description: str) -> str:
    """User prompt for one v2 statement analysis."""
    return "\n\n".join([
        "CURRENT DOMAIN DESCRIPTION: " + domain_description.strip(),
        "KNOWN ACTIVITY NAMES: " + (", ".join(actions) if actions else "(none yet)"),
        "PREDICATES: " + ", ".join(predicates),
        "STATEMENT TO ANALYSE:\n" + text.strip(),
        "Return the result using the required structured response.",
    ])
