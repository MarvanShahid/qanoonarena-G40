"""M2: scored, structured memory for user-provided case facts."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from .base import Memory, MemoryRead

_MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|November|December"
)
_DATE_RE = re.compile(
    rf"\b(?P<iso>\d{{4}}-\d{{1,2}}-\d{{1,2}})"
    rf"|\b(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<month>{_MONTHS})\s+(?P<year>\d{{4}})\b"
    rf"|\b(?P<month_first>{_MONTHS})\s+(?P<day_first>\d{{1,2}})(?:st|nd|rd|th)?,?\s+(?P<year_first>\d{{4}})\b",
    re.IGNORECASE,
)
_SECTION_RE = re.compile(r"\b(?:section|sec\.?)\s*([0-9]+[A-Za-z]?)\b", re.IGNORECASE)
_DOC_ID_RE = re.compile(r"\b(PPC|CPC|CA|LA|SRA|TPA|AA)-([0-9]+[A-Za-z]?)\b", re.IGNORECASE)
_CORRECTION_RE = re.compile(
    r"\b(?:sorry|actually|correction|i meant|to clarify|that's wrong|that is wrong)\b",
    re.IGNORECASE,
)
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "based", "by", "did", "do", "for", "from",
    "had", "has", "have", "i", "in", "is", "it", "its", "law", "me", "my", "of",
    "on", "or", "our", "please", "section", "that", "the", "this", "to", "was",
    "what", "which", "who", "with", "you",
}
_IMPORTANCE = {"date": 9, "offence": 9, "section": 9, "party": 8}
_RECENCY_DECAY = 0.99
_SLOT_LIMIT = 32


def _date_value(match: re.Match) -> str | None:
    if match.group("iso"):
        raw = match.group("iso")
        formats = ("%Y-%m-%d",)
    elif match.group("day"):
        raw = f"{match.group('day')} {match.group('month')} {match.group('year')}"
        formats = ("%d %B %Y",)
    else:
        raw = f"{match.group('month_first')} {match.group('day_first')} {match.group('year_first')}"
        formats = ("%B %d %Y",)
    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _act_prefix(text: str, start: int, end: int) -> str:
    context = text[max(0, start - 100):min(len(text), end + 100)].lower()
    patterns = (
        (r"\b(?:pakistan penal code|penal code|ppc)\b", "PPC"),
        (r"\b(?:code of civil procedure|civil procedure code|cpc)\b", "CPC"),
        (r"\b(?:contract act|ca)\b", "CA"),
        (r"\b(?:limitation act|la)\b", "LA"),
        (r"\b(?:specific relief act|sra)\b", "SRA"),
        (r"\b(?:transfer of property act|tpa)\b", "TPA"),
        (r"\b(?:arms act|aa)\b", "AA"),
    )
    for pattern, prefix in patterns:
        if re.search(pattern, context):
            return prefix
    return ""


def _correction_span(text: str) -> tuple[int, int] | None:
    """Return the part of a correction that states the replacement value."""
    not_but = re.search(r"\bnot\b(?P<old>.*?)\bbut\b(?P<new>[^.!?]+)", text, re.IGNORECASE)
    if not_but:
        return not_but.start("new"), not_but.end("new")

    marker = _CORRECTION_RE.search(text)
    not_after_marker = re.search(r"\bnot\b", text[marker.end():], re.IGNORECASE) if marker else None
    if marker:
        end = marker.end() + not_after_marker.start() if not_after_marker else len(text)
        return marker.end(), end

    replacement_before_not = re.search(
        r"\b(?:is|was|should be)\b(?P<new>[^.!?]*?),\s*not\b", text, re.IGNORECASE
    )
    if replacement_before_not:
        return replacement_before_not.start("new"), replacement_before_not.end("new")
    return None


def _make_candidate(kind: str, key: str, value: str, turn: int, start: int, end: int) -> dict:
    return {
        "key": key,
        "type": kind,
        "value": value.strip(),
        "turn": turn,
        "importance": _IMPORTANCE[kind],
        "source": "user_stated",
        "score": 0.0,
        "_start": start,
        "_end": end,
    }


def _extract_candidates(text: str, turn: int) -> list[dict]:
    candidates = []

    for match in _DATE_RE.finditer(text):
        value = _date_value(match)
        if value:
            candidates.append(_make_candidate("date", "date:incident", value, turn,
                                               match.start(), match.end()))

    for match in _DOC_ID_RE.finditer(text):
        prefix, section = match.groups()
        value = f"{prefix.upper()}-{section.upper()}"
        candidates.append(_make_candidate("section", f"section:{value}", value, turn,
                                           match.start(), match.end()))

    for match in _SECTION_RE.finditer(text):
        section = match.group(1).upper()
        prefix = _act_prefix(text, match.start(), match.end())
        value = f"{prefix}-{section}" if prefix else f"Section {section}"
        candidates.append(_make_candidate("section", f"section:{value}", value, turn,
                                           match.start(), match.end()))

    offence_patterns = (
        r"\b(?:matter|case|issue|dispute)\s+(?:about|involving|concerning|regarding)\s+([^.;!?]+)",
        r"\b(?:charged|accused)\s+(?:with|of)\s+([^.;!?]+)",
        r"\b(?:offence|offense)\s+(?:is|was|of)\s+([^.;!?]+)",
    )
    for pattern in offence_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            value = re.split(r"\b(?:it happened|this happened|it occurred|on \d)\b",
                             match.group(1), maxsplit=1, flags=re.IGNORECASE)[0].strip(" ,")
            if value:
                candidates.append(_make_candidate("offence", "offence:incident", value, turn,
                                                   match.start(1), match.start(1) + len(value)))

    party_patterns = (
        (r"\b(?:the\s+)?(?:other person involved|suspect|accused|defendant|respondent|"
         r"complainant|plaintiff|victim)\s+(?:is|was|:)\s*([^.;!?]+)", "party"),
        (r"\bmy name is\s+([^.;!?]+)", "user"),
        (r"\bit was my\s+(neighbou?r|brother(?:-in-law)?|sister(?:-in-law)?|friend|"
         r"colleague|landlord|tenant)\b", "suspect"),
    )
    for pattern, default_role in party_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            if default_role == "party":
                role_match = re.search(
                    r"other person involved|suspect|accused|defendant|respondent|"
                    r"complainant|plaintiff|victim",
                    match.group(0), re.IGNORECASE,
                )
                role = role_match.group(0).lower().replace(" ", "_") if role_match else "involved"
                value_match = match.group(1) if len(match.groups()) == 1 else match.group(2)
            else:
                role, value_match = default_role, match.group(1)
            candidates.append(_make_candidate("party", f"party:{role}", value_match,
                                               turn, match.start(), match.end()))

    unique = {}
    for candidate in candidates:
        identity = (candidate["key"], candidate["value"].casefold(), candidate["_start"])
        unique[identity] = candidate
    return list(unique.values())


def _tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", text.lower())
            if word not in _STOP_WORDS and len(word) > 1}


def _score(fact: dict, query: str, now: datetime) -> float:
    fact_tokens = _tokens(fact["value"])
    query_tokens = _tokens(query)
    denominator = (len(fact_tokens) * len(query_tokens)) ** 0.5
    relevance = len(fact_tokens & query_tokens) / denominator if denominator else 0.0
    last_accessed = datetime.fromisoformat(fact["last_accessed_at"])
    elapsed_hours = max(0.0, (now - last_accessed).total_seconds() / 3600)
    recency = _RECENCY_DECAY ** elapsed_hours
    importance = fact["importance"] / 10
    return recency + importance + relevance


class FactMemory(Memory):
    code = "M2"

    def __init__(self):
        self.facts: dict[str, list[dict]] = {}

    def reset(self, session_id):
        self.facts[session_id] = []

    def read(self, session_id, query, budget_tokens, count_tokens) -> MemoryRead:
        facts = self.facts.get(session_id, [])
        now = datetime.now(timezone.utc)
        ranked = sorted(
            facts,
            key=lambda fact: (_score(fact, query, now), fact["turn"], fact["importance"]),
            reverse=True,
        )

        selected, lines = [], []
        for fact in ranked:
            line = f"- {fact['type'].title()} (user-stated, turn {fact['turn']}): {fact['value']}"
            candidate_lines = lines + [line]
            candidate_text = (
                "Case facts (user-stated; current message overrides):\n"
                + "\n".join(candidate_lines)
            )
            tokens = count_tokens(candidate_text)
            if tokens > budget_tokens:
                continue
            lines = candidate_lines
            score = _score(fact, query, now)
            fact["last_accessed_at"] = now.isoformat()
            fact["score"] = round(score, 4)
            item = {key: value for key, value in fact.items() if not key.startswith("_")}
            selected.append(item)

        text = (
            "Case facts (user-stated; current message overrides):\n" + "\n".join(lines)
            if lines else ""
        )
        hint_values = []
        for fact in selected:
            if fact["type"] in ("offence", "section", "date") and fact["value"] not in hint_values:
                hint_values.append(fact["value"])
        return MemoryRead(
            text=text,
            items=selected,
            retrieval_hint=" ".join(hint_values),
        )

    def write(self, session_id, turn, user_msg, answer, state):
        facts = self.facts.setdefault(session_id, [])
        candidates = _extract_candidates(user_msg, turn)
        if not candidates:
            return []

        correction_span = _correction_span(user_msg)
        is_correction = correction_span is not None
        if correction_span:
            start, end = correction_span
            replacements = [
                candidate for candidate in candidates
                if candidate["_start"] >= start and candidate["_end"] <= end
            ]
            if replacements:
                candidates = replacements

        written = []
        now = datetime.now(timezone.utc).isoformat()
        if is_correction:
            corrected_slots = {candidate["key"].split(":", 1)[0] for candidate in candidates}
            old_values = {
                (fact["key"], fact["value"])
                for fact in facts
                if fact["key"].split(":", 1)[0] in corrected_slots
            }
            facts[:] = [
                fact for fact in facts
                if fact["key"].split(":", 1)[0] not in corrected_slots
            ]
        else:
            old_values = set()

        for candidate in candidates:
            candidate.pop("_start", None)
            candidate.pop("_end", None)
            candidate["created_at"] = now
            candidate["last_accessed_at"] = now
            candidate["score"] = round(_score(candidate, user_msg, datetime.fromisoformat(now)), 4)
            existing = next(
                (fact for fact in facts if fact["key"] == candidate["key"]
                 and fact["value"].casefold() == candidate["value"].casefold()),
                None,
            )
            if existing:
                existing.update(candidate)
                action = "reaffirmed"
            else:
                if not is_correction:
                    same_slot = [fact for fact in facts if fact["key"] == candidate["key"]]
                    if same_slot:
                        facts[:] = [fact for fact in facts if fact["key"] != candidate["key"]]
                        old_values.update((fact["key"], fact["value"]) for fact in same_slot)
                facts.append(candidate)
                if (candidate["key"], candidate["value"]) in old_values:
                    action = "reaffirmed"
                else:
                    action = "corrected" if old_values else "stored"
            written.append({**candidate, "action": action})

        if len(facts) > _SLOT_LIMIT:
            facts.sort(key=lambda fact: (fact["importance"], fact["turn"]), reverse=True)
            del facts[_SLOT_LIMIT:]
        return written
