"""Lightweight local checks for generated PDDL domain text.

These checks catch common formatting and packaging errors. They are not a replacement
for a formal parser such as VAL.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, asdict
from typing import Iterable

import config


_DEFINE_DOMAIN_RE = re.compile(
    r"\(\s*define\s*\(\s*domain\s+([^\s()]+)\s*\)", re.IGNORECASE
)
_REQUIREMENTS_RE = re.compile(r"\(\s*:requirements\b(.*?)\)", re.IGNORECASE | re.DOTALL)

# Anything matching one of these means the domain reaches for a PDDL feature
# beyond :strips, :typing, and :negative-preconditions, even if the offending
# requirement flag itself was omitted from (:requirements ...).
_DISALLOWED_FEATURE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\(\s*:durative-action\b", re.IGNORECASE), "uses a (:durative-action ...); only instantaneous (:action ...) is allowed"),
    (re.compile(r"\(\s*:functions\b", re.IGNORECASE), "declares a (:functions ...) section; numeric fluents are not allowed"),
    (re.compile(r"\(\s*when\b", re.IGNORECASE), "uses a conditional (when ...) effect, which is not allowed"),
    (re.compile(r"\bforall\b", re.IGNORECASE), "uses a forall quantifier, which is not allowed"),
    (re.compile(r"\bexists\b", re.IGNORECASE), "uses an exists quantifier, which is not allowed"),
    (re.compile(r"\bimply\b", re.IGNORECASE), "uses an imply condition, which is not allowed"),
    (re.compile(r"\bincrease\b", re.IGNORECASE), "uses a numeric 'increase' effect, which is not allowed"),
    (re.compile(r"\bdecrease\b", re.IGNORECASE), "uses a numeric 'decrease' effect, which is not allowed"),
    (re.compile(r"\bassign\b", re.IGNORECASE), "uses a numeric 'assign' effect, which is not allowed"),
    (re.compile(r"\bscale-up\b", re.IGNORECASE), "uses a numeric 'scale-up' effect, which is not allowed"),
    (re.compile(r"\bscale-down\b", re.IGNORECASE), "uses a numeric 'scale-down' effect, which is not allowed"),
)


@dataclass
class DomainCheck:
    label: str
    domain_name: str | None
    valid: bool
    errors: list[str]
    warnings: list[str]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def strip_markdown_fence(text: str) -> str:
    value = text.strip()
    fenced = re.fullmatch(r"```(?:pddl)?\s*(.*?)\s*```", value, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return value


def remove_comments(text: str) -> str:
    return "\n".join(line.split(";", 1)[0] for line in text.splitlines())


def parentheses_balanced(text: str) -> bool:
    depth = 0
    in_string = False
    escaped = False
    for char in remove_comments(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0 and not in_string


def extract_domain_name(text: str) -> str | None:
    match = _DEFINE_DOMAIN_RE.search(remove_comments(text))
    return match.group(1) if match else None


def top_level_define_count(text: str) -> int:
    return len(re.findall(r"\(\s*define\b", remove_comments(text), flags=re.IGNORECASE))


def _extract_balanced_section(text: str, keyword: str) -> str | None:
    """Return the full "(keyword ...)" section of text, matching parens correctly
    even when it contains nested parenthesized expressions."""
    match = re.search(rf"\(\s*{re.escape(keyword)}\b", text, re.IGNORECASE)
    if not match:
        return None
    start = match.start()
    depth = 0
    for index in range(start, len(text)):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return text[start:index + 1]
    return None


def _parse_sexpr(text: str) -> list:
    """Parse one fully-parenthesized PDDL fragment into nested Python lists of tokens."""
    tokens = re.findall(r"\(|\)|[^\s()]+", text)
    if not tokens or tokens[0] != "(":
        return []
    pos = 0

    def parse() -> list:
        nonlocal pos
        pos += 1  # consume "("
        node: list = []
        while pos < len(tokens) and tokens[pos] != ")":
            if tokens[pos] == "(":
                node.append(parse())
            else:
                node.append(tokens[pos])
                pos += 1
        pos += 1  # consume ")"
        return node

    return parse()


_LOGICAL_KEYWORDS = {"and", "or", "not", "forall", "exists", "when", "imply"}
_SECTION_KEYWORDS = {":init", ":goal", ":objects", ":precondition", ":effect"}


def _collect_atoms(node: object, into: dict[str, int]) -> None:
    """Walk a parsed :init/:goal tree and record each ground predicate's (name, arity)."""
    if not isinstance(node, list) or not node:
        return
    head = node[0]
    if isinstance(head, list):
        for child in node:
            _collect_atoms(child, into)
        return
    lowered = head.lower()
    if lowered in _LOGICAL_KEYWORDS or lowered in _SECTION_KEYWORDS:
        for child in node[1:]:
            _collect_atoms(child, into)
        return
    args = [arg for arg in node[1:] if isinstance(arg, str)]
    if len(args) == len(node) - 1:  # every argument is a flat token, not a nested list
        into.setdefault(lowered, len(args))


def extract_required_predicates(problem_text: str) -> dict[str, int]:
    """Extract predicate-name -> arity from a PDDL problem file's :init and :goal
    sections. This is how the vocabulary a problem file actually needs is
    discovered without asking anyone to write PDDL by hand -- the problem files
    already encode it."""
    cleaned = remove_comments(strip_markdown_fence(problem_text))
    signatures: dict[str, int] = {}
    for keyword in (":init", ":goal"):
        section = _extract_balanced_section(cleaned, keyword)
        if section is None:
            continue
        _collect_atoms(_parse_sexpr(section), signatures)
    return signatures


def extract_required_predicates_from_files(problem_texts: Iterable[str]) -> dict[str, int]:
    """Union the predicate signatures required by every test-case problem file."""
    combined: dict[str, int] = {}
    for text in problem_texts:
        for name, arity in extract_required_predicates(text).items():
            combined.setdefault(name, arity)
    return combined


def extract_required_types_from_files(problem_texts: Iterable[str]) -> list[str]:
    """Object types the test-case problem files declare in (:objects ... - TYPE): the
    domain must declare each, or Fast Downward rejects the problem (KeyError on the
    type) and the candidate scores nothing."""
    types: list[str] = []
    for text in problem_texts:
        section = _extract_balanced_section(remove_comments(strip_markdown_fence(text)), ":objects") or ""
        for name in re.findall(r"-\s*([A-Za-z][\w-]*)", section):
            if name.lower() not in types:
                types.append(name.lower())
    return types


def check_required_types(domain_text: str, required_types: list[str]) -> list[str]:
    if not required_types:
        return []
    cleaned = remove_comments(strip_markdown_fence(domain_text))
    section = _extract_balanced_section(cleaned, ":types") or ""
    declared = {token.lower() for token in re.findall(r"[A-Za-z][\w-]*", section)} - {"types"}
    missing = [t for t in required_types if t not in declared and t != "object"]
    if missing:
        return [f"The (:types ...) section must declare {', '.join(missing)}: the test-case problems "
                "use these object types."]
    return []


def check_required_predicates(domain_text: str, required_predicates: dict[str, int]) -> list[str]:
    """Verify the domain's (:predicates ...) section declares every required
    predicate with a matching name and arity, so the existing test-case problem
    files remain solvable under this domain."""
    if not required_predicates:
        return []
    cleaned = remove_comments(strip_markdown_fence(domain_text))
    section = _extract_balanced_section(cleaned, ":predicates")
    declared: dict[str, int] = {}
    if section is not None:
        tree = _parse_sexpr(section)
        for entry in (tree[1:] if tree else []):
            if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
                continue
            name = entry[0].lower()
            arity = sum(1 for token in entry[1:] if isinstance(token, str) and token.startswith("?"))
            declared[name] = arity

    errors: list[str] = []
    for name, arity in sorted(required_predicates.items()):
        if name not in declared:
            errors.append(
                f"missing required predicate ({name} ...) with {arity} argument(s), needed by "
                "the existing test-case problem files"
            )
        elif declared[name] != arity:
            errors.append(
                f"predicate {name} must take {arity} argument(s) to match the existing "
                f"test-case problem files, but declares {declared[name]}"
            )
    return errors


def check_requirements_restricted(text: str) -> list[str]:
    """Every domain may declare only :strips, :typing, and/or :negative-preconditions,
    and must not use any PDDL construct associated with a broader requirement
    (numeric fluents, durative actions, conditional effects, quantifiers, ...)."""
    cleaned = remove_comments(strip_markdown_fence(text))
    errors: list[str] = []

    match = _REQUIREMENTS_RE.search(cleaned)
    if not match:
        errors.append(
            "The domain has no (:requirements ...) declaration; it must declare "
            f"only a subset of {', '.join(config.ALLOWED_REQUIREMENTS)}."
        )
    else:
        tokens = re.findall(r":[A-Za-z][A-Za-z0-9-]*", match.group(1))
        disallowed = sorted({token.lower() for token in tokens} - set(config.ALLOWED_REQUIREMENTS))
        if disallowed:
            errors.append(
                "The (:requirements ...) section declares "
                + ", ".join(disallowed)
                + f", but only {', '.join(config.ALLOWED_REQUIREMENTS)} are allowed."
            )

    for pattern, message in _DISALLOWED_FEATURE_PATTERNS:
        if pattern.search(cleaned):
            errors.append(f"The domain {message}.")

    return errors


_ACTION_KEYWORDS = {":parameters", ":precondition", ":effect"}


def check_action_keywords(text: str) -> list[str]:
    """Every keyword inside an (:action ...) must be one Fast Downward accepts; a typo
    such as ':preconditions' passes every other check but makes the planner reject the
    whole domain (translate exit code 31)."""
    errors = []
    cleaned = remove_comments(text)
    for match in re.finditer(r"\(\s*:action\s+([^\s()]+)", cleaned, re.IGNORECASE):
        section = _extract_balanced_section(cleaned[match.start():], ":action") or ""
        for keyword in re.findall(r"(?<![\w-])(:[a-z-]+)", section.lower()):
            if keyword not in _ACTION_KEYWORDS and keyword != ":action":
                errors.append(f"Action {match.group(1)} uses unknown keyword {keyword} "
                              "(only :parameters, :precondition and :effect are allowed).")
                break
    return errors


def check_domain(
    label: str, text: str, required_predicates: dict[str, int] | None = None,
    required_types: list[str] | None = None,
) -> DomainCheck:
    errors: list[str] = []
    warnings: list[str] = []
    cleaned = strip_markdown_fence(text)
    lowered = remove_comments(cleaned).lower()
    domain_name = extract_domain_name(cleaned)

    if not cleaned:
        errors.append("The domain is empty.")
    if top_level_define_count(cleaned) != 1:
        errors.append("The file must contain exactly one (define ...) expression.")
    if domain_name is None:
        errors.append("No valid (define (domain NAME) ...) header was found.")
    if not parentheses_balanced(cleaned):
        errors.append("Parentheses are unbalanced.")
    if re.search(r"\(\s*define\s*\(\s*problem\b", lowered):
        errors.append("A PDDL problem was returned instead of a domain.")
    for problem_only_section in (":objects", ":init", ":goal"):
        if f"({problem_only_section}" in lowered:
            errors.append(f"Problem-only section ({problem_only_section} ...) appears in the domain.")
    if "(:predicates" not in lowered:
        errors.append("The domain has no (:predicates ...) section.")
    if "(:action" not in lowered and "(:durative-action" not in lowered:
        errors.append("The domain contains no action or durative action.")
    errors.extend(check_requirements_restricted(cleaned))
    errors.extend(check_action_keywords(cleaned))
    errors.extend(check_required_types(cleaned, required_types or []))
    if required_predicates:
        errors.extend(check_required_predicates(cleaned, required_predicates))

    return DomainCheck(
        label=label,
        domain_name=domain_name,
        valid=not errors,
        errors=errors,
        warnings=warnings,
    )


def normalized_semantic_signature(text: str) -> str:
    """Normalize comments, whitespace, and the domain name for duplicate detection."""
    no_comments = remove_comments(strip_markdown_fence(text)).lower()
    no_name = _DEFINE_DOMAIN_RE.sub("(define (domain canonical-domain)", no_comments, count=1)
    compact = re.sub(r"\s+", " ", no_name).strip()
    return hashlib.sha256(compact.encode("utf-8")).hexdigest()


def validate_candidate_batch(
    candidates: Iterable[dict[str, str]],
    expected_labels: tuple[str, ...],
    required_predicates: dict[str, int] | None = None,
    required_types: list[str] | None = None,
) -> tuple[list[dict[str, str]], list[DomainCheck], list[str]]:
    """Normalize and validate one candidate-batch API payload."""
    normalized: list[dict[str, str]] = []
    feedback: list[str] = []
    checks: list[DomainCheck] = []

    incoming = list(candidates)
    labels = [str(item.get("label", "")) for item in incoming]
    if labels != list(expected_labels):
        feedback.append(
            f"Candidate labels/order must be exactly {list(expected_labels)}; received {labels}."
        )

    seen_names: dict[str, str] = {}
    signatures: dict[str, list[str]] = {}

    for item in incoming:
        label = str(item.get("label", ""))
        domain = strip_markdown_fence(str(item.get("pddl_domain", "")))
        description = str(item.get("description", "")).strip()
        if not description:
            feedback.append(f"{label}: missing natural-language description.")
        normalized.append({"label": label, "pddl_domain": domain, "description": description})
        check = check_domain(label, domain, required_predicates, required_types)
        checks.append(check)
        for error in check.errors:
            feedback.append(f"{label}: {error}")

        if check.domain_name:
            key = check.domain_name.lower()
            if key in seen_names:
                feedback.append(
                    f"{label} and {seen_names[key]} use the same domain name {check.domain_name!r}; "
                    f"all {len(expected_labels)} domain names must be unique."
                )
            else:
                seen_names[key] = label

        signature = normalized_semantic_signature(domain)
        signatures.setdefault(signature, []).append(label)

    if len(incoming) != len(expected_labels):
        feedback.append(
            f"Exactly {len(expected_labels)} candidates are required; received {len(incoming)}."
        )

    for duplicate_labels in signatures.values():
        if len(duplicate_labels) > 1:
            feedback.append(
                "Candidates " + ", ".join(duplicate_labels) + " are textually identical after "
                "normalizing comments, whitespace, and domain names."
            )

    return normalized, checks, feedback