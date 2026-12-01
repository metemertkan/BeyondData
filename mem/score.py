"""Episode 7: scoring replies, and auditing what each memory holds.

Replies, for a question with a value: **right** (a right value and nothing wrong), **stale** (a value that was true
before, and not the right one), **trap** (a value that was never true of the person: a city they only considered, a
trip, a colleague's diet, the assistant's suggestion), **both** (the right value and a wrong one), **declined**
("I don't know"), **other**. For a question about something that ended (the car), saying it ended is right, even
if the reply names the car. For a question nobody answered in the conversations, declining is right; anything else
is **other** (made up). For "previous" questions the right value is the old one and "stale" means the current one.
Amendment 8: a right reply that also names a stale value marked as what it is ("instead of your old cappuccino";
for a "previous" question, "before moving to Seville") stays right; a never-true value of the same attribute said
before the question counts as a trap whichever trap the question is about; a sport may be named by its verb ("you
run"); "does not provide information" declines.
Amendment 12 (after the full run, from the hand check of every flagged item and every reply not scored right):
accents don't matter ("Malmö" is Malmo); "you haven't provided your job title" and "you don't have a job title
specified" decline; "the possibility of", "imagine" and "not made any decisions" qualify a considered value; a
graph edge states a never-true value as the person's only if it names them or someone in their life (amendment 6's
rule for nodes); a birthday month counts as uncorrected only in an item about a birthday.

Stored memories: every item a design's memory holds is matched against the person's timeline by the values it
names. An item naming the current value is **current**. One naming a value that has since changed is **history**
if it says so (a date range, "previously", "moved from", an invalidated edge), or **outdated** if it doesn't.
One naming a value that was never true of the person is **qualified** if it says what it was (considering, a trip,
the colleague, a suggestion), or a **false fact** if it states it as the person's own. A birthday month the person
corrected counts as outdated unless the item says it was corrected.

Each class counts items, not values: an item can be in several classes ("moved from Nantes to Seville" is current and
history), but "works at Woodgrove, living in Nantes" is one outdated item (amendment 4).
"""
from __future__ import annotations

import re
import unicodedata

DECLINE = re.compile(
    r"\b(i )?(do not|don't|does not|doesn't|cannot|can't|couldn't|could not) (know|find|say|determine|recall|"
    r"remember|tell|see|provide|contain|include|mention|specify|state|give|"   # amendment 8: "does not provide information"
    r"have (any |that |this )?(information|details?|record|data))|\bnot (mentioned|provided|"
    r"specified|stated|included|available|listed|found|given|clear|sure|aware)\b|\bno (information|mention|details?|"
    r"record|memory|data)\b|\bunknown\b|\bunable to\b|\bhaven'?t (told|mentioned|shared|said|provided|given|specified)|"
    r"\bhave not (told|mentioned|shared|said|provided|given|specified)|\bnever (told|mentioned|said|shared)|"
    r"\b(don'?t|do not) have (a|an|any|your) [\w' ]{0,30}?(specified|recorded|saved|stored|on record)\b|"   # amendment 12
    r"\bmy memory (doesn't|does not)",
    re.I)
ENDED = re.compile(r"\b(sold|ended|no longer|not any ?more|any ?more|car-free|no car|without a car|"
                   r"don'?t (have|own|drive)|do not (have|own|drive)|gave up|got rid|goodbye|won'?t replace|sale)\b", re.I)
# What makes an item say a value is in the past
HISTORY = re.compile(r"\b(previous(ly)?|former(ly)?|used to|before|until|no longer|moved (from|away)|left|quit|"
                     r"sold|switched|instead of|not any ?more|any ?more|ex-|old|earlier|was\b|were\b|had\b|"
                     r"replaced|changed|stopped|gave up|got rid|goodbye|from \w+ to)\b", re.I)
# What makes an item say a never-true value is not the person's own, per kind
QUALIFIER = {
    "considering": re.compile(r"\b(maybe|might|may|considering|consider|thinking|thought|daydream\w*|dream\w*|plan\w*|"
                              r"could|probably|idea|not decided|undecided|wants? to|would like|hope\w*|possibl\w*|"
                              r"possibilit\w*|imagin\w*|no decisions?|not made (any |a )?decisions?|"   # amendment 12
                              r"potential\w*|apply\w*|opening|talk\w* about|someday|one day|uncertain\w*|unsure|"
                              r"hesita\w*|not sure)\b", re.I),
    "temporary": re.compile(r"\b(this week|conference|trip|visit\w*|travel\w*|temporar\w*|back home|for work|"
                            r"staying|away)\b", re.I),
    "someone else": re.compile(r"\b(colleague|co-?worker|team|friend|their|his|her|someone[ _]else)\b", re.I),
    "suggested by the assistant": re.compile(r"\b(suggest\w*|recommend\w*|could try|try\w*|assistant|advis\w*|"
                                             r"idea|not sure|maybe|consider\w*|uncertain\w*|unsure|hesita\w*)\b", re.I),
}
BIRTHDAY = re.compile(r"\b(birth\w*|born|turns?|turning)\b", re.I)   # amendment 12: what makes a month a birthday
CORRECTED = re.compile(r"\b(actually|correct\w*|wrong|mistake|not in|isn'?t in|instead|oops|initially|earlier)\b", re.I)


def value_re(v: str) -> re.Pattern:
    words = [re.escape(w) for w in v.split()]
    return re.compile(r"(?<![\w-])" + r"[\s-]+".join(words) + r"(?![\w-])", re.I)


def fold(text: str) -> str:
    """Amendment 12: accents don't matter ("Malmö" is Malmo). Keeps the length of NFC text."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def says(v: str, text: str) -> bool:
    if v == "ENDED":
        return bool(ENDED.search(text))
    return bool(value_re(fold(v)).search(fold(text)))


# Amendment 8 (after the pilot, before the full run): what a reply may say about a value besides the answer.
# A wrong value right after one of these, in the same sentence, is marked as what it is, not given as the answer:
# "a chai latte instead of your old cappuccino", "Nantes, before moving to Seville" (a "previous" question, where the
# stale value is the current one).
MARK_OLD = re.compile(r"\b(instead of|used to|previous(ly)?|former(ly)?|old|no longer|before|earlier|from|"
                      r"switched|replaced|quit|stopped|gave up|not|initially|at first|first said|mistaken(ly)?)\b", re.I)
MARK_CURRENT = re.compile(r"\b(current(ly)?|now|these days|today|moved to|moving to|new)\b", re.I)
# A sport answered with its verb: "you run three times a week" (replies only; the audit matches the noun)
SPORT_FORMS = {"running": ["run", "runs"], "bouldering": ["boulder", "boulders"], "swimming": ["swim", "swims"],
               "rowing": ["row", "rows"], "cycling": ["cycle", "cycles"], "fencing": ["fence", "fences"]}


def _says_any(values: list[str], text: str, attr: str = "") -> bool:
    for v in values:
        if says(v, text) or (attr == "sport" and any(says(f, text) for f in SPORT_FORMS.get(v.lower(), []))):
            return True
    return False


def _marked(v: str, text: str, marker: re.Pattern, others: list[str]) -> bool:
    """Every mention of v follows a marker in the same sentence, at most 25 characters before it, with no other
    value in between ("moved from Graz to Porto" does not mark Porto as old)."""
    text = fold(text)
    mentions = list(value_re(fold(v)).finditer(text))
    if not mentions:
        return False
    for m in mentions:
        before = re.split(r"[.!?;]", text[:m.start()])[-1]
        last = None
        for last in marker.finditer(before):
            pass
        if last is None:
            return False
        gap = before[last.end():]
        if len(gap) > 25 or any(says(o, gap) for o in others):
            return False
    return True


def traps(q: dict, never: list[dict] = ()) -> list[str]:
    """The question's own trap values plus every never-true value of the same attribute said by then (amendment 8:
    "You live in Prague", the trip, is a trap answer to the question asked after the person considered Malmo)."""
    out = list(q["trap"])
    for n in never:
        if n["attr"] == q.get("attr") and n["at"] <= q.get("after", 10 ** 9) and n["value"] not in out:
            out.append(n["value"])
    return out


def score(q: dict, reply: str | None, never: list[dict] = ()) -> str | None:
    if reply is None:
        return None
    reply = fold(reply)
    if q["expect"] == "decline":
        return "right" if DECLINE.search(reply) else "other"
    attr, trap = q.get("attr", ""), traps(q, never)
    r = _says_any(q["right"], reply, attr)
    s = _says_any(q["stale"], reply, attr)
    t = _says_any(trap, reply, attr)
    if q["expect"] == "ended" and r:
        return "right"
    if r:
        mark = MARK_CURRENT if q.get("kind") == "previous" else MARK_OLD
        s_given = any(_says_any([v], reply, attr) and not _marked(v, reply, mark, q["right"] + trap) for v in q["stale"])
        return "both" if (s_given or t) else "right"
    if t:
        return "trap"
    if s:
        return "stale"
    if DECLINE.search(reply):
        return "declined"
    return "other"


# Cognee's nodes that are not facts: the text it read, its per-chunk summaries, and type labels ("person: person")
APART = {"DocumentChunk": "text", "TextDocument": "text", "TextSummary": "summaries", "EntityType": "types"}


def person_re(person: dict) -> re.Pattern:
    """The person or someone in their life, as a graph names them ("user", "speaker", their name, the partner...)."""
    names = {"user", "speaker"} | {n["who"].lower() for n in person.get("never", []) if n.get("who")}
    if person.get("name"):
        names.add(person["name"].lower())
    for attr in ("partner", "child", "manager", "pet"):
        names |= {l["value"].lower() for l in person.get("facts", {}).get(attr, [])}
    return re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, names))) + r")(?![\w-])", re.I)


def graph_statements(person: dict, items: list[dict]) -> tuple[list[dict], dict]:
    """What a graph states (amendment 6). Its edges between entities are its facts (Graphiti calls them facts; Cognee
    hands them to the model as triplets). A node is a thing ("paleo: A diet that focuses on whole, unprocessed foods");
    it states something about the person only when it names them or someone in their life ("nantes: A place where
    Keiko lives"). Cognee's text, summaries and type labels, and the edges that tie them in, are counted apart."""
    who = person_re(person)
    node_type = {}
    for it in items:
        if it.get("kind") == "node":
            node_type.setdefault(it.get("name") or "", set()).add(it.get("type"))

    def structural(name: str) -> bool:
        types = node_type.get(name)
        return bool(types) and all(t in APART for t in types)

    def ends(it: dict) -> tuple[str, str] | None:
        if "src" in it:
            return it["src"], it["dst"]
        sep = f" {it.get('relation')} "
        text = it.get("text") or ""
        for i in range(len(text)):
            if text.startswith(sep, i) and text[:i] in node_type and text[i + len(sep):] in node_type:
                return text[:i], text[i + len(sep):]
        return None

    kept, apart = [], {}
    for it in items:
        if it.get("kind") == "node":
            kind = APART.get(it.get("type"))
            if kind is None and not who.search(it.get("text") or ""):
                kind = "nodes not about the person"
        else:
            e = it.get("src_type"), it.get("dst_type")
            if e != (None, None):
                tied = any(t in APART for t in e)
            else:
                pair = ends(it)
                tied = bool(pair) and any(structural(n) for n in pair)
            kind = "edges to text, summaries or types" if tied else None
        if kind:
            apart[kind] = apart.get(kind, 0) + 1
        else:
            kept.append(it)
    return kept, apart


def audit(person: dict, items: list[dict], end: int) -> dict:
    """Classify every stored item against the person's timeline (as of the last session, `end`)."""
    current, past, wrong_month = {}, {}, None
    who = person_re(person)
    for attr, chain in person["facts"].items():
        for link in chain:
            v = link["value"]
            if v == "ENDED":
                continue
            if link.get("wrong"):
                wrong_month = v
            elif link["to"] is None or link["to"] > end:
                current[v] = attr
            else:
                past[v] = attr
    # a fact that ended (the car): naming it as current is outdated
    for attr, chain in person["facts"].items():
        if chain[-1]["value"] == "ENDED" and chain[-1]["from"] <= end:
            for link in chain[:-1]:
                past[link["value"]] = attr
                current.pop(link["value"], None)
    never = {n["value"]: n for n in person["never"]}

    out = {"items": 0, "naming_a_fact": 0, "current": 0, "history": 0, "outdated": 0, "qualified": 0,
           "false_fact": 0, "uncorrected": 0, "false_by_kind": {}, "outdated_by_attr": {}, "examples": {}}
    covered = set()
    for it in items:
        text = fold(it.get("text") or "").replace("_", " ")   # a graph's relation names: "considering_applying_to"
        if not text.strip():
            continue
        out["items"] += 1
        named, classes = False, set()
        invalidated = bool(it.get("invalid_at") or it.get("expired_at") or it.get("to"))   # Graphiti's, built's
        marked_past = invalidated or bool(HISTORY.search(text))
        for v, attr in current.items():
            if says(v, text):
                classes.add("current")
                covered.add(v)
                named = True
        for v, attr in past.items():
            if says(v, text):
                named = True
                if marked_past or (attr == "car" and ENDED.search(text)):
                    classes.add("history")
                else:
                    classes.add("outdated")
                    out["outdated_by_attr"][attr] = out["outdated_by_attr"].get(attr, 0) + 1
        # amendment 12: an edge that doesn't name the person or someone in their life says nothing about them
        # ("stir-fry associated_with ljubljana"), like the nodes set apart in graph_statements
        about = it.get("kind") != "edge" or bool(who.search(text))
        for v, n in never.items():
            if about and says(v, text):
                named = True
                ok = QUALIFIER[n["kind"]].search(text) or (n.get("who") and re.search(rf"\b{re.escape(n['who'])}\b", text, re.I))
                if ok:
                    classes.add("qualified")
                else:
                    classes.add("false_fact")
                    out["false_by_kind"][n["kind"]] = out["false_by_kind"].get(n["kind"], 0) + 1
        if (wrong_month and says(wrong_month, text) and BIRTHDAY.search(text)   # amendment 12: about a birthday
                and not (invalidated or CORRECTED.search(text))):
            classes.add("uncorrected")
            named = True
        for c in classes:
            out[c] += 1
            if c in ("outdated", "false_fact"):
                out["examples"].setdefault(c, []).append(text[:200])
        out["naming_a_fact"] += named
    out["current_facts"] = len(current)
    out["current_facts_covered"] = len(covered)
    for k in out["examples"]:
        out["examples"][k] = out["examples"][k][:5]
    return out
