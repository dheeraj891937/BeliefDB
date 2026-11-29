"""Interactive entry point for iterative PDDL domain generation.

Supports multiple independent domains. Each domain (e.g. "warehouse",
"blocksworld") lives in its own folder under Domains/<name>/ with its own
description, rounds, ground-truth model, test cases, and logs.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from env_utils import load_dotenv

# Load .env before importing modules whose configuration is read at import time.
ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

import accuracy as accuracy_module  # noqa: E402
import belief_v2  # noqa: E402
import beliefdb_client  # noqa: E402
import config  # noqa: E402
from belief_parser import GeminiBeliefParser, align_actions, claims_to_structured_ingest  # noqa: E402
from beliefdb_client import BeliefDbGroundingProvider, BeliefDbUnavailableError  # noqa: E402
from clarification import GroundingDialogue, TerminalResponder  # noqa: E402
from gemini_client import make_client  # noqa: E402
from interfaces import Claim, ClarificationResponder  # noqa: E402
from pddl_validation import extract_required_predicates_from_files  # noqa: E402
from relation_registry import (  # noqa: E402
    DomainVocabulary,
    agent_world_claims,
    declare_relations,
    parse_actions,
    vocabulary_from_domain,
)
from io_utils import ask_yes_no, read_multiline  # noqa: E402
from json_utils import load_json, utc_now  # noqa: E402
from round_generator import generate_and_store_round  # noqa: E402
from storage import (  # noqa: E402
    append_dialogue,
    candidate_file,
    create_or_sync_plan_template,
    create_or_sync_true_model_results,
    initialize_project,
    list_testcase_files,
    load_description,
    load_project,
    load_round_candidates,
    save_project,
)


# Who answers clarification questions. experiment.py swaps in a simulated human.
CLARIFICATION_RESPONDER: ClarificationResponder = TerminalResponder()

_relations_declared = False


def ensure_relations_declared() -> None:
    """Declares the shared relation vocabulary (paired, non-exclusive) once per
    process -- without it BeliefDB treats every relation as unrelated and can
    never detect a divergence."""
    global _relations_declared
    if not _relations_declared:
        declare_relations(beliefdb_client.declare_relation)
        _relations_declared = True


# Human statements made on different days: an explicit correction supersedes the
# earlier belief, any other contradiction stays an open conflict for clarification.
HUMAN_REVISION_STRATEGY = "CORRECTION_GATED"


def ingest_claims(
    paths: config.DomainPaths,
    claims: list[Claim],
    *,
    perspective: str,
    belief_type: str,
    source_statement: str,
    source_label: str,
    observed_at: str | None = None,
    session_id: str | None = None,
    revision_strategy: str | None = None,
) -> None:
    """Ingests already-structured claims into BeliefDB and logs the attempt to
    LOGS/dialogue.json. Raises BeliefDbUnavailableError on failure."""
    structured = claims_to_structured_ingest(
        claims, domain_slug=paths.name, source_statement=source_statement, belief_type=belief_type,
        observed_at=observed_at, session_id=session_id, revision_strategy=revision_strategy,
    )
    result = beliefdb_client.ingest_structured_beliefs(structured, perspective=perspective)
    entry: dict[str, object] = {
        "event": "beliefdb_ingest",
        "timestamp_utc": utc_now(),
        "perspective": perspective,
        "belief_type": belief_type,
        "source": source_label,
        "claim_count": len(claims),
    }
    if perspective == "HUMAN_MODEL":
        # Audit trail of each statement: when/where it was made and what BeliefDB did
        # with every claim (created, reinforced, superseded, conflict, rejected).
        actions = [str((r or {}).get("action") or (r or {}).get("revisionAction") or "") for r in
                   (result or {}).get("results", [])]
        entry.update({
            "session_id": session_id,
            "observed_at": observed_at,
            "statement": source_statement,
            "claims": [
                {"subject": c.subject, "relation": c.relation, "value": c.object,
                 "confidence": c.confidence, "is_correction": c.is_correction,
                 "revision": actions[i] if i < len(actions) else None}
                for i, c in enumerate(claims)
            ],
        })
    append_dialogue(paths, entry)


def _infra_error(project: dict[str, object], message: str) -> None:
    """Failures the program tolerates (it keeps going) but that silently weaken the
    BeliefDB condition -- kept so experiments can reject and retry such runs."""
    _beliefdb_state(project).setdefault("infra_errors", []).append({"at": utc_now(), "error": message})


def _beliefdb_state(project: dict[str, object]) -> dict[str, object]:
    state = project.setdefault("beliefdb", {})
    if not isinstance(state, dict):
        raise RuntimeError("The beliefdb field in project_data.json must be an object.")
    return state


def current_vocabulary(project: dict[str, object]) -> DomainVocabulary | None:
    """Action/predicate names of the most recently selected model, if any round has
    completed with BeliefDB enabled."""
    return DomainVocabulary.from_dict(_beliefdb_state(project).get("vocabulary"))


def known_predicates(paths: config.DomainPaths, project: dict[str, object]) -> tuple[str, ...]:
    """Predicates of the selected model plus those the test-case problem files require
    -- known before any model exists, so statements from earlier sessions can already
    be expressed in them."""
    vocabulary = current_vocabulary(project)
    names = list(vocabulary.predicates) if vocabulary else []
    required = extract_required_predicates_from_files(
        path.read_text(encoding="utf-8") for path in list_testcase_files(paths)
    )
    names += [name for name in required if name not in names]
    return tuple(names)


def human_activities(paths: config.DomainPaths) -> dict[str, list[str]]:
    """The human's activity names so far (subjects of active HUMAN_MODEL beliefs), each
    with what was said about it."""
    context = beliefdb_client.grounded_context(paths.name) or {}
    activities: dict[str, list[str]] = {}
    for belief in context.get("humanModelBeliefs") or []:
        if belief.get("subject"):
            activities.setdefault(belief["subject"], []).append(f"{belief['relation']} {belief['value']}")
    return activities


def collapse_self_contradictions(claims: list[Claim]) -> list[Claim]:
    """A single statement that yields both a claim and its paired negation for the same
    activity and property is distinguishing objects ("a sealed block may not be stacked
    onto another, but others may be stacked onto it"), which predicate-level claims
    cannot express. Keep the restriction, drop the permission; the statement's wording
    (shown to the generator with the belief) carries which object it applies to."""
    from relation_registry import NEGATED_RELATIONS

    positives = {(c.subject, c.relation, c.object) for c in claims if c.relation not in NEGATED_RELATIONS}
    kept = [
        c for c in claims
        if not (c.relation in NEGATED_RELATIONS and (c.subject, NEGATED_RELATIONS[c.relation], c.object) in positives)
    ]
    if len(kept) != len(claims):
        print(f"Collapsed {len(claims) - len(kept)} self-contradicting claim(s) to the restriction.")
    return kept


def _apply_scope_policy(project, text, extracted, parsed, observed_at, session_id):
    """v2: decide, per switch, which extracted claims become beliefs, with which confidence, and whether
    the statement is kept verbatim for the generator. Returns (claims to ingest, record for the log)."""
    state = _beliefdb_state(project)
    scope = parsed.scope
    out_of_scope = belief_v2.enabled("SCOPE") and scope in ("other_system", "unrelated")
    unclear = belief_v2.enabled("SCOPE") and scope == "unclear"
    claims = [] if out_of_scope else list(extracted)
    category = "unclear" if unclear else "in_scope"
    claims = [belief_v2.with_confidence(c, belief_v2.confidence_for(category, c.confidence)) for c in claims]
    belief_v2.register_belief_meta(state, claims, category, session_id)
    status = "out_of_scope" if out_of_scope else ("structured" if claims else "unstructured")
    # A statement about this domain that yielded no usable belief: keep it for the verbatim fallback / a question.
    in_scope_text = scope in ("this_domain", "unclear") if belief_v2.enabled("SCOPE") else parsed.domain_relevant
    if not claims and parsed.domain_relevant and in_scope_text:
        belief_v2.add_unstructured(state, text=text, observed_at=observed_at or utc_now(), session=session_id,
                                   predicates=parsed.mentioned_predicates, hint=parsed.relation_hint)
    return claims, {"scope": scope, "domain_relevant": parsed.domain_relevant, "status": status,
                    "mentioned_predicates": list(parsed.mentioned_predicates), "relation_hint": parsed.relation_hint}


def record_human_statement(
    paths: config.DomainPaths,
    project: dict[str, object],
    parser: GeminiBeliefParser,
    text: str,
    *,
    source_label: str,
    session_id: str = "current",
    observed_at: str | None = None,
) -> list[Claim] | None:
    """Stores one human statement in BeliefDB as HUMAN_MODEL facts, at the time and in
    the session it was made (observed_at backdates statements from earlier sessions).

    Claims reuse the human's existing activity names, so a rule stated days ago and a
    correction stated today land on the same subject and BeliefDB can revise one with
    the other. Returns the extracted claims, or None if nothing was stored. Never
    raises: an unreachable BeliefDB or a failed extraction only skips the statement."""
    if not config.BELIEFDB_ENABLED or not text.strip():
        return None
    try:
        ensure_relations_declared()
        activities = human_activities(paths)
        model = current_vocabulary(project)
        names = sorted(set(activities) | set(model.actions if model else ()))
        vocabulary = DomainVocabulary(actions=tuple(names), predicates=known_predicates(paths, project))
        record: dict[str, object] = {}
        try:
            if belief_v2.parses_scope():
                parsed = parser.parse_statement(text, vocabulary, load_description(paths) or "")
                extracted = collapse_self_contradictions(parsed.claims)
                claims, record = _apply_scope_policy(project, text, extracted, parsed, observed_at, session_id)
            else:
                extracted = claims = collapse_self_contradictions(parser.parse(text, vocabulary))
        except Exception as exc:  # a failed extraction call must not abort the session
            print(f"\nBelief extraction failed ({source_label}), statement not stored: {exc}")
            _infra_error(project, f"statement not stored ({source_label}): {type(exc).__name__}: {exc}")
            return None
        ingest_claims(
            paths, claims, perspective="HUMAN_MODEL", belief_type="FACT", source_statement=text,
            source_label=source_label, observed_at=observed_at, session_id=session_id,
            revision_strategy=HUMAN_REVISION_STRATEGY,
        )
    except BeliefDbUnavailableError as exc:
        print(f"\nBeliefDB unavailable ({source_label}), statement not stored: {exc}")
        _infra_error(project, f"statement not stored ({source_label}): BeliefDB unavailable: {exc}")
        return None
    _beliefdb_state(project).setdefault("statements", []).append({
        "source": source_label, "session_id": session_id, "observed_at": observed_at or utc_now(),
        "text": text, "claim_count": len(claims),
        "claims_extracted": [[c.subject, c.relation, c.object, c.confidence, c.is_correction] for c in extracted],
        "claims_ingested": [[c.subject, c.relation, c.object, c.confidence, c.is_correction] for c in claims],
        **record,
    })
    save_project(paths, project)
    return claims


def selected_model_text(
    paths: config.DomainPaths, round_number: int, accuracy: dict[str, object] | None
) -> tuple[str, str] | None:
    """(label, PDDL text) of the top-ranked model of a round, new candidate or preserved parent."""
    path = selected_model_path(paths, round_number, accuracy)
    if path is None:
        return None
    return accuracy["selection"]["chosen"][0], path.read_text(encoding="utf-8")


def selected_model_path(paths: config.DomainPaths, round_number: int, accuracy: dict[str, object] | None):
    if not accuracy:
        return None
    from storage import parent_file

    label = accuracy["selection"]["chosen"][0]
    if label.startswith("C"):
        path = candidate_file(paths, round_number, label)
    elif label.startswith("P"):
        path = parent_file(paths, round_number, int(label[1:]))
    else:
        return None
    return path if path.exists() else None


def _alignment_for(
    project: dict[str, object], domain_text: str, activities: dict[str, list[str]], *, strict: bool = True
) -> dict[str, str]:
    """Model action -> human activity, cached per (action names, activity names). With strict=False
    a failed alignment call falls back to the model's own names without degrading the run."""
    actions = parse_actions(domain_text)
    if not activities or not actions:
        return {}
    key = "|".join(sorted(a.name for a in actions)) + "#" + "|".join(sorted(activities))
    cache = _beliefdb_state(project).setdefault("alignments", {})
    if key not in cache:
        try:
            cache[key] = align_actions(make_client(), actions, activities)
        except Exception as exc:  # fall back to the model's own names
            print(f"\nAction alignment failed, using the model's own action names: {exc}")
            if strict:
                _infra_error(project, f"action alignment failed: {type(exc).__name__}: {exc}")
            return {}
    return dict(cache[key])


def sync_agent_world(
    paths: config.DomainPaths,
    project: dict[str, object],
    round_number: int,
    accuracy: dict[str, object] | None,
) -> None:
    """Replaces the AGENT_WORLD snapshot with the top-ranked model of this round.

    The beliefs are read straight from the model's PDDL (closed world), not from its
    prose description, and stored as HYPOTHETICAL -- the planner's working guess,
    never a confirmed fact. Model actions are first mapped onto the human's own
    activity names, so beliefs from statements made before this model existed are
    directly comparable. Beliefs the human already confirmed or corrected survive the
    retirement of the old snapshot. Also logs, for every earlier clarification answer,
    whether this model now follows it."""
    if not config.BELIEFDB_ENABLED:
        return
    path = selected_model_path(paths, round_number, accuracy)
    if path is None:
        return
    domain_text = path.read_text(encoding="utf-8")
    vocabulary = vocabulary_from_domain(domain_text)
    if vocabulary.is_empty:
        return
    state = _beliefdb_state(project)
    try:
        ensure_relations_declared()
        alignment = _alignment_for(project, domain_text, human_activities(paths))
        beliefdb_client.retire(paths.name, "AGENT_WORLD", ungrounded_only=True)
        claims = agent_world_claims(domain_text, confidence=config.BELIEFDB_AGENT_CONFIDENCE, alignment=alignment)
        label = accuracy["selection"]["chosen"][0]
        ingest_claims(
            paths, claims, perspective="AGENT_WORLD", belief_type="HYPOTHETICAL",
            source_statement=f"Round {round_number} selected model {label}",
            source_label=f"round{round_number}_selected_model_{label}",
        )
        state["vocabulary"] = vocabulary.to_dict()
        state["selected_model_file"] = str(path)
        state["alignment"] = alignment
        held = {(c.subject, c.relation, c.object) for c in claims}
        for answered in state.get("answered", []):
            follows = (answered["subject"], answered["relation"], answered["value"]) in held
            answered.setdefault("followed_by_round", {})[str(round_number)] = follows
            append_dialogue(paths, {
                "event": "beliefdb_answer_followup", "round": round_number, "timestamp_utc": utc_now(),
                "question_key": answered["key"], "answer_claim": [answered["subject"], answered["relation"],
                                                                  answered["value"]],
                "selected_model": label, "model_follows_answer": follows,
            })
    except BeliefDbUnavailableError as exc:
        print(f"\nBeliefDB unavailable, agent world not updated for Round {round_number}: {exc}")
        _infra_error(project, f"agent world not updated after round {round_number}: {exc}")


def statement_annotations(paths: config.DomainPaths) -> dict[str, object]:
    """From all HUMAN_MODEL beliefs of the entity (any status):
    - supersededStatements: source statements BeliefDB superseded, rejected or archived
      (a later correction, or a conflict the statement lost) -- never quoted;
    - userWording: (subject, relation, value) -> the latest statement in the user's own
      words asserting it. A belief confirmed or corrected through a clarification
      question carries the question's text as its source; the prompt quotes the user's
      own wording instead, which says which object the rule applies to."""
    try:
        beliefs = beliefdb_client._get(f"/api/v1/beliefs/entity/{paths.name}") or []
    except BeliefDbUnavailableError:
        return {"supersededStatements": [], "userWording": {}}
    human = [b for b in beliefs if b.get("perspective") == "HUMAN_MODEL" and b.get("sourceStatement")]
    superseded = sorted({b["sourceStatement"] for b in human
                         if b.get("status") in ("ARCHIVED", "REJECTED", "CONFLICTING")})
    wording: dict[str, tuple[str, str]] = {}
    for b in human:
        if b.get("groundedAt") or not b.get("conversationId"):
            continue  # only statements recorded from the user (they carry a session id)
        key = f"{b.get('subject')}|{b.get('relation')}|{b.get('value')}"
        if key not in wording or (b.get("validFrom") or "") > wording[key][0]:
            wording[key] = (b.get("validFrom") or "", b["sourceStatement"])
    return {"supersededStatements": superseded, "userWording": {k: v[1] for k, v in wording.items()}}


def retrieve_relevant(
    context: dict[str, object], predicates: tuple[str, ...]
) -> tuple[dict[str, object], list[dict[str, object]]]:
    """Retrieval step: which stored human beliefs reach the generation prompt. A belief
    is relevant when its value is a predicate of this domain; anything else (chit-chat,
    facts about other systems) stays in BeliefDB but out of the prompt. Returns the
    filtered context and one logged decision per belief."""
    relevant_values = set(predicates)
    superseded = set(context.get("supersededStatements") or [])
    wording = context.get("userWording") or {}
    decisions: list[dict[str, object]] = []
    kept = []
    for belief in context.get("humanModelBeliefs") or []:
        keep = belief.get("value") in relevant_values
        decisions.append({
            "belief_id": belief.get("id"), "subject": belief.get("subject"), "relation": belief.get("relation"),
            "value": belief.get("value"), "confidence": belief.get("confidence"),
            "session_id": belief.get("conversationId"), "stated_at": belief.get("validFrom"),
            "statement": belief.get("sourceStatement"), "grounded": bool(belief.get("groundedAt")),
            "retrieved": keep, "reason": "value is a domain predicate" if keep else "value is not a domain predicate",
        })
        if keep:
            # A statement part of which was later corrected must not be quoted: its
            # wording would reintroduce the outdated part.
            user_words = wording.get(f"{belief.get('subject')}|{belief.get('relation')}|{belief.get('value')}")
            if belief.get("groundedAt") and user_words:
                belief = {**belief, "sourceStatement": user_words, "clarifiedWithUser": True}
            kept.append({**belief, "statementPartlySuperseded": belief.get("sourceStatement") in superseded})
    conflicts = [
        conflict for conflict in context.get("openHumanConflicts") or []
        if conflict["earlier"].get("value") in relevant_values
    ]
    filtered = {**context, "humanModelBeliefs": kept, "openHumanConflicts": conflicts}
    return filtered, decisions


def migrate_legacy_layout() -> None:
    """One-time migration for projects created before multi-domain support.

    Earlier versions of this program stored a single project directly at the
    repository root (project_data.json, predicates.txt or description.txt,
    PDDL/, PLAN/, Testcase/, LOGS/). If that layout is still present and no
    Domains/ folder has been created yet, move it into Domains/<name>/.
    """
    legacy_project_file = config.ROOT / "project_data.json"
    if config.DOMAINS_DIR.exists() or not legacy_project_file.exists():
        return

    print("\nDetected an older single-domain project at the repository root.")
    print("This version keeps each domain in its own folder under Domains/<name>/.")
    name = ""
    while not name:
        try:
            name = input("Enter a name for this existing project (e.g. warehouse): ").strip()
        except (EOFError, KeyboardInterrupt):
            raise RuntimeError("Migration cancelled; no domain name was entered.")
        if not name:
            print("A domain name is required.")

    paths = config.for_domain(name)
    if paths.root.exists():
        raise RuntimeError(
            f"Domains/{paths.name} already exists; cannot migrate the legacy project into it. "
            "Choose a different name and re-run python main.py."
        )

    paths.root.mkdir(parents=True)
    for item_name in ("project_data.json", "predicates.txt", "description.txt", "PDDL", "PLAN", "Testcase", "LOGS"):
        source = config.ROOT / item_name
        if source.exists():
            shutil.move(str(source), str(paths.root / item_name))

    legacy_predicates = paths.root / "predicates.txt"
    if legacy_predicates.exists() and not paths.description_file.exists():
        legacy_predicates.rename(paths.description_file)

    print(f"Migrated the old project into Domains/{paths.name}/.")
    print("Re-run python main.py to continue working on it.")
    raise SystemExit(0)


def choose_domain() -> config.DomainPaths:
    existing = config.list_domains()
    if existing:
        print("\nExisting domains:")
        for index, name in enumerate(existing, start=1):
            print(f"  {index}. {name}")
        print(f"  {len(existing) + 1}. Create a new domain")
        while True:
            try:
                choice = input(f"Choose a domain [1-{len(existing) + 1}]: ").strip()
            except (EOFError, KeyboardInterrupt):
                raise RuntimeError("No domain was selected.")
            if choice.isdigit():
                value = int(choice)
                if 1 <= value <= len(existing):
                    return config.for_domain(existing[value - 1])
                if value == len(existing) + 1:
                    break
            print("Enter a valid number.")

    name = ""
    while not name:
        try:
            name = input("\nEnter a name for the new domain (e.g. warehouse, blocksworld): ").strip()
        except (EOFError, KeyboardInterrupt):
            raise RuntimeError("No domain name was entered.")
        if not name:
            print("A domain name is required.")
    paths = config.for_domain(name)
    if paths.root.exists():
        print(f"Domain '{paths.name}' already exists; continuing with it.")
    return paths


def ensure_seed_files(paths: config.DomainPaths) -> None:
    paths.ensure_directories()
    if not paths.true_model_file.exists():
        paths.true_model_file.write_text(
            "; Optional: place your true PDDL domain here for manual testing.\n",
            encoding="utf-8",
        )
    create_or_sync_true_model_results(paths)


def load_or_create_project(paths: config.DomainPaths) -> tuple[dict[str, object], str]:
    project = load_project(paths)
    description = load_description(paths)

    if project and description:
        latest = int(project.get("latest_completed_round", 0))
        print(f"Stored domain description loaded from Domains/{paths.name}/{paths.description_file.name}.")
        print(f"Latest completed round: {latest}")
        return project, description

    if project and not description:
        raise RuntimeError(
            f"Domains/{paths.name}/{paths.project_file.name} exists but "
            f"{paths.description_file.name} is missing. Restore description.txt or delete "
            "that project_data.json to start this domain over."
        )

    print(f"\nFirst run for domain '{paths.name}': describe the planning domain in plain language.")
    print("No PDDL knowledge is needed -- just describe the objects, agents, places, and")
    print("actions involved, as you would to a person. The predicates and PDDL syntax")
    print("will be designed automatically from your description.")
    description = read_multiline(
        "Describe the task or domain you want modeled (plain English, no PDDL required):"
    )
    if not description:
        raise RuntimeError("No domain description was entered.")
    project = initialize_project(paths, description)
    print(f"Description saved permanently in Domains/{paths.name}/{paths.description_file.name}.")
    record_human_statement(
        paths, project, GeminiBeliefParser(make_client()), description, source_label="description",
    )
    return project, description


def read_two_parent_domains(round_number: int) -> list[tuple[str, str]]:
    """Fallback for old/incomplete projects where automatic parents are unavailable."""
    print(f"\nRound {round_number} uses the original stored description automatically.")
    print("Paste exactly two PDDL domain models as a manual fallback.")
    first = read_multiline("Paste PDDL parent domain 1:")
    second = read_multiline("Paste PDDL parent domain 2:")
    if not first or not second:
        raise RuntimeError("Both PDDL parent domains are required from Round 2 onward.")
    return [("P1", first), ("P2", second)]


def read_round_feedback(round_number: int) -> str:
    print(f"\nOptional feedback on Round {round_number} (used to guide the next round).")
    print("Leave this empty to skip.")
    return read_multiline(
        "Enter feedback for the next round, or press Enter then END to skip:",
        required=False,
    )


def describe_accuracy(accuracy: dict[str, object] | None) -> None:
    """Print match counts and the exact testcase/plan IDs matched by each model."""
    if not accuracy:
        return

    models = accuracy["candidates"]
    print("\nGround-truth matches:")
    for label, data in sorted(models.items()):
        matched = data.get("matched_plan_ids", [])
        plan_text = ", ".join(matched) if matched else "None"
        print(f"  {label}: {data['match_count']} plan(s) matched ({plan_text})")

    selection = accuracy["selection"]
    chosen = selection["chosen"]
    print(f"Selected parents for the next round: {', '.join(chosen)}")
    print(f"  {selection['reason']}")
    print(f"  Combined coverage: {selection['combined_match_count']} test case(s).")

    # Give the user a convenient way to inspect the exact plans that matched.
    if any(models[label].get("matched_plan_ids") for label in models):
        if ask_yes_no("View the matched plan steps for a model?", default=False):
            labels = [label for label, data in sorted(models.items()) if data.get("matched_plan_ids")]
            print("Available models: " + ", ".join(labels))
            chosen_label = input("Enter model label (or press Enter to skip): ").strip()
            if chosen_label in models:
                for record in models[chosen_label]["testcases"]:
                    if record.get("matches_ground_truth") is True:
                        plan_id = f"P{int(Path(str(record["problem_file"])).stem[1:])}" if Path(str(record["problem_file"])).stem[1:].isdigit() else Path(str(record["problem_file"])).stem.upper()
                        print(f"\n{chosen_label} -> {plan_id}")
                        plan = record.get("candidate_plan", [])
                        if plan:
                            for step_number, action in enumerate(plan, start=1):
                                print(f"  {step_number}. {action}")
                        else:
                            print("  (empty plan)")


def next_round_parents(
    paths: config.DomainPaths, round_number: int, accuracy: dict[str, object] | None
) -> list[tuple[str, str]]:
    """Build two preserved parent models from any selected model in the eight-model population."""
    if not accuracy:
        return []

    chosen = accuracy["selection"]["chosen"]
    if len(chosen) != config.PARENTS_PER_ROUND:
        return []

    from storage import candidate_file, parent_file

    parents: list[tuple[str, str]] = []
    for index, label in enumerate(chosen, start=1):
        if label.startswith("C"):
            path = candidate_file(paths, round_number, label)
        elif label.startswith("P"):
            # P1/P2 are the preserved models of this round.
            path = parent_file(paths, round_number, int(label[1:]))
        else:
            return []
        if not path.exists():
            return []
        parents.append((f"P{index}", path.read_text(encoding="utf-8")))
    return parents


def recover_previous_parents(paths: config.DomainPaths, latest_round: int) -> list[tuple[str, str]]:
    """Recover the two selected parents when resuming an existing project."""
    if latest_round <= 0:
        return []
    accuracy_path = paths.log_dir / f"Round{latest_round}_accuracy.json"
    if not accuracy_path.exists():
        return []
    accuracy = load_json(accuracy_path, {})
    if not isinstance(accuracy, dict):
        return []
    return next_round_parents(paths, latest_round, accuracy)


def ground_before_round(
    paths: config.DomainPaths, round_number: int, project: dict[str, object]
) -> dict[str, object] | None:
    """Runs the grounding layer once before generation: detect divergences, fetch the
    belief picture (including contradictions among the human's own statements), put
    pending clarification questions to the human (bounded per round, and never
    repeated forever), verify the answers reached BeliefDB, then keep only the
    domain-relevant beliefs for the prompt."""
    if not config.BELIEFDB_ENABLED:
        return None
    import time

    started = time.monotonic()
    grounding_provider = BeliefDbGroundingProvider()
    state = _beliefdb_state(project)
    try:
        ensure_relations_declared()
        detected = beliefdb_client.scan(paths.name)
        grounded_context = grounding_provider.get_context(paths.name)
        divergences = grounded_context.get("openDivergences") or []
        conflicts = grounded_context.get("openHumanConflicts") or []
        outcomes = []
        asked: list[dict[str, object]] = []
        vague_items: list[dict[str, object]] = []
        verify_items: list[dict[str, object]] = []
        if belief_v2.enabled("VAGUE"):
            model_file = state.get("selected_model_file")
            if model_file and Path(str(model_file)).exists():
                names = [a.name for a in parse_actions(Path(str(model_file)).read_text(encoding="utf-8"))]
                vague_items = belief_v2.pending_vague(state, names, dict(state.get("alignment") or {}))
        if belief_v2.enabled("VERIFY"):
            verify_items = belief_v2.pending_verify(state, grounded_context, set(known_predicates(paths, project)))
        if divergences or conflicts or vague_items or verify_items:
            parser = GeminiBeliefParser(make_client())
            predicates = known_predicates(paths, project)
            model = current_vocabulary(project)
            vocabulary = DomainVocabulary(
                actions=tuple(sorted(set(human_activities(paths)) | set(model.actions if model else ()))),
                predicates=predicates,
            )

            def keep_unmatched_answer(claims: list[Claim], text: str) -> None:
                ingest_claims(
                    paths, claims, perspective="HUMAN_MODEL", belief_type="FACT", source_statement=text,
                    source_label=f"round{round_number}_clarification", session_id="current",
                    revision_strategy=HUMAN_REVISION_STRATEGY,
                )

            dialogue = GroundingDialogue(
                parser=parser,
                vocabulary=vocabulary,
                responder=CLARIFICATION_RESPONDER,
                max_questions=config.BELIEFDB_MAX_QUESTIONS_PER_ROUND,
                ingest_human_claims=keep_unmatched_answer,
                attempts=state.setdefault("question_attempts", {}),
                effects=belief_v2.Effects(paths, project, ingest_claims),
            )
            outcomes = dialogue.generate(paths.name, divergences, conflicts, vague_items, verify_items)
            asked = dialogue.asked
            if outcomes:
                grounded_context = grounding_provider.get_context(paths.name)
            active = {
                (b.get("subject"), b.get("relation"), b.get("value"))
                for b in grounded_context.get("humanModelBeliefs") or []
            }
            for outcome in outcomes:
                claim = _answered_claim(outcome)
                claims_asserted = list(outcome.claims) or ([claim] if claim else [])
                verified = bool(claims_asserted) and all(c in active for c in claims_asserted)
                append_dialogue(paths, {
                    "event": "beliefdb_clarification",
                    "round": round_number,
                    "timestamp_utc": utc_now(),
                    "kind": outcome.kind,
                    "act_id": outcome.act_id,
                    "question_key": outcome.question_key,
                    "question": outcome.question,
                    "answer": outcome.answer,
                    "outcome": outcome.outcome,
                    "answer_claim": list(claim) if claim else None,
                    "answer_claims": [list(c) for c in claims_asserted],
                    "belief_update_verified": verified,
                    "auto_resolved": outcome.auto_resolved,
                })
                if verified:
                    for c in claims_asserted:
                        state.setdefault("answered", []).append({
                            "key": outcome.question_key, "round_answered": round_number,
                            "subject": c[0], "relation": c[1], "value": c[2],
                        })
            save_project(paths, project)
        grounded_context = {**grounded_context, **statement_annotations(paths)}
        filtered, decisions = retrieve_relevant(grounded_context, known_predicates(paths, project))
        if belief_v2.enabled("HYBRID"):
            filtered = {**filtered, "unstructuredStatements": belief_v2.unstructured_for_prompt(state)}
        append_dialogue(paths, {
            "event": "beliefdb_grounding",
            "round": round_number,
            "timestamp_utc": utc_now(),
            "divergences_detected": len(detected),
            "open_human_conflicts": len(conflicts),
            "questions_asked": len(asked),
            "questions": asked,
            "answers_recorded": sum(1 for o in outcomes if not o.auto_resolved),
            "auto_resolved": sum(1 for o in outcomes if o.auto_resolved),
            "open_divergences_after": len(grounded_context.get("openDivergences") or []),
            "retrieval": decisions,
            "unstructured_shown": len(filtered.get("unstructuredStatements") or []),
            "latency_s": round(time.monotonic() - started, 3),
        })
        return filtered
    except BeliefDbUnavailableError as exc:
        print(f"\nBeliefDB unavailable, generating Round {round_number} without grounded context: {exc}")
        _infra_error(project, f"round {round_number} generated without BeliefDB context: {exc}")
        return None


def _answered_claim(outcome) -> tuple[str, str, str] | None:
    """The (subject, relation, value) a recorded answer asserts, or None if it asserts
    nothing (unsure / no response)."""
    if outcome.outcome in ("HUMAN_CORRECTED", "CONFLICT_RESOLVED") and outcome.corrected_value:
        subject = (outcome.question_key or "|||").split("|")[1]
        return subject, outcome.corrected_relation, outcome.corrected_value
    if outcome.outcome == "HUMAN_CONFIRMED" and outcome.question_key:
        _, subject, relation, value = outcome.question_key.split("|", 3)
        return subject, relation, value
    return None


def _selection_tiebreak(paths: config.DomainPaths, project: dict[str, object]):
    """v2 SELECT: scores candidates tied on the selection problems by agreement with the user's
    active beliefs (see belief_v2.consistency). Never raises; any failure scores nothing."""
    def score(_paths, round_number: int, files: dict[str, Path]) -> dict[str, float]:
        try:
            beliefs = (beliefdb_client.grounded_context(paths.name) or {}).get("humanModelBeliefs") or []
            activities = human_activities(paths)
            scores = {}
            for label, path in files.items():
                text = path.read_text(encoding="utf-8")
                alignment = _alignment_for(project, text, activities, strict=False)
                held = {(c.subject, c.relation, c.object)
                        for c in agent_world_claims(text, confidence=1.0, alignment=alignment)}
                scores[label] = belief_v2.consistency(beliefs, held)
        except Exception as exc:  # the tie-break is optional; fall back to the original ordering
            print(f"\nBelief-consistent selection skipped: {exc}")
            scores = {}
        append_dialogue(paths, {"event": "beliefdb_selection_tiebreak", "round": round_number,
                                "timestamp_utc": utc_now(), "scores": scores})
        return scores
    return score


def run_round(
    paths: config.DomainPaths,
    project: dict[str, object],
    description: str,
    parent_models: list[tuple[str, str]],
    user_feedback: str = "",
    conversation_history: str = "",
) -> tuple[dict[str, object], dict[str, object] | None]:
    latest = int(project.get("latest_completed_round", 0))
    round_number = latest + 1
    candidate_count = len(config.CANDIDATE_LABELS) + (config.PARENTS_PER_ROUND if round_number > 1 else 0)

    print(f"\nGenerating Round {round_number} for domain '{paths.name}' with {config.MODEL_NAME}...")
    client = make_client()
    grounded_context = ground_before_round(paths, round_number, project)
    if config.SELECTION_TIEBREAK_MODE == "newest":
        accuracy_module.SELECTION_TIEBREAK = lambda _p, _r, files: {k: 1.0 if k.startswith("C") else 0.0 for k in files}
    elif config.BELIEFDB_ENABLED and belief_v2.enabled("SELECT"):
        accuracy_module.SELECTION_TIEBREAK = _selection_tiebreak(paths, project)
    else:
        accuracy_module.SELECTION_TIEBREAK = None
    candidates, metadata = generate_and_store_round(
        client=client,
        paths=paths,
        round_number=round_number,
        description=description,
        parent_models=parent_models,
        user_feedback=user_feedback,
        grounded_context=grounded_context,
        conversation_history=conversation_history,
    )
    accuracy = metadata.get("accuracy")

    # Show the plain-language explanation for each newly generated model.
    print("\nPlain-language descriptions of the new candidates:")
    for candidate in candidates:
        print(f"\n{candidate['label']}: {candidate.get('description', '').strip()}")

    sync_agent_world(paths, project, round_number, accuracy)

    plan_path = create_or_sync_plan_template(paths, round_number)
    create_or_sync_true_model_results(paths)

    project["latest_completed_round"] = round_number
    rounds = project.setdefault("rounds", [])
    if not isinstance(rounds, list):
        raise RuntimeError("The rounds field in project_data.json must be a list.")
    rounds.append(
        {
            "round": round_number,
            "completed_at_utc": utc_now(),
            "model": config.MODEL_NAME,
            "input_mode": "description_only" if round_number == 1 else "two_preserved_parents_plus_six_new_candidates",
            "user_feedback": user_feedback or "",
            "candidate_files": [
                candidate_file(paths, round_number, candidate["label"])
                .relative_to(config.ROOT)
                .as_posix()
                for candidate in candidates
            ],
            "plan_file": plan_path.relative_to(config.ROOT).as_posix(),
            "generation_attempt_count": metadata["attempt_count"],
            "accuracy_error": metadata.get("accuracy_error"),
            "selected_parents": accuracy["selection"]["chosen"] if accuracy else None,
        }
    )
    save_project(paths, project)

    print(f"\nRound {round_number} complete for domain '{paths.name}'.")
    print(f"{candidate_count} models in Round {round_number}: {config.PARENTS_PER_ROUND if round_number > 1 else 0} preserved parent(s) + {len(config.CANDIDATE_LABELS)} new candidate(s).")
    print("New candidate files: " + ", ".join(f"{label}.domain.pddl" for label in config.CANDIDATE_LABELS))
    if round_number > 1:
        print("Preserved parent files: Parent1.domain.pddl and Parent2.domain.pddl.")
    print(f"Round index: {plan_path.relative_to(config.ROOT)}")
    if accuracy:
        describe_accuracy(accuracy)
    else:
        print(
            "\nAccuracy could not be computed automatically this round "
            f"({metadata.get('accuracy_error')}). You will be asked to paste two "
            "parent domains by hand for the next round."
        )
    return project, accuracy


def main() -> None:
    try:
        config.ensure_directories()
        migrate_legacy_layout()

        print("\nPDDL candidate round generator")
        print(f"Gemini model: {config.MODEL_NAME}")

        paths = choose_domain()
        print(f"\nWorking on domain '{paths.name}' (Domains/{paths.name}/).")
        ensure_seed_files(paths)

        print(f"Round 1 produces 6 new candidates; later rounds evaluate 2 preserved parents + 6 new candidates (8 models total).")
        print("Every generated domain uses only :strips, :typing, and :negative-preconditions.")
        print(
            "Plan generation and ground-truth matching are computed automatically by the LLM "
            "at the end of each round, and the next round's two parent models are auto-selected "
            "from that result. You can also give free-text feedback after each round."
        )

        project, description = load_or_create_project(paths)
        latest = int(project.get("latest_completed_round", 0))
        pending_parents: list[tuple[str, str]] = recover_previous_parents(paths, latest)
        pending_feedback = ""

        while True:
            latest = int(project.get("latest_completed_round", 0))
            next_round = latest + 1

            if next_round == 1:
                parent_models: list[tuple[str, str]] = []
            elif pending_parents:
                labels = [label for label, _ in pending_parents]
                if not ask_yes_no(
                    f"Continue to Round {next_round} using the auto-selected parents {labels}?",
                    default=True,
                ):
                    print("Stopped. Run python main.py later to resume.")
                    return
                parent_models = pending_parents
            else:
                if not ask_yes_no(f"Continue to Round {next_round} and paste two PDDL domains?", default=True):
                    print("Stopped. Run python main.py later to resume.")
                    return
                parent_models = read_two_parent_domains(next_round)

            project, accuracy = run_round(paths, project, description, parent_models, pending_feedback)
            completed_round = int(project["latest_completed_round"])
            pending_parents = next_round_parents(paths, completed_round, accuracy)
            pending_feedback = read_round_feedback(completed_round)
            record_human_statement(
                paths,
                project,
                GeminiBeliefParser(make_client()),
                pending_feedback,
                source_label=f"round{completed_round}_feedback",
            )
    except Exception as exc:
        print(f"\nOperation failed: {exc}")
        print("Completed rounds and API-attempt logs remain saved.")


if __name__ == "__main__":
    main()