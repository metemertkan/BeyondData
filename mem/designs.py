"""Episode 7: the designs that run in the main environment: no memory, the transcript searched, and built.

    uv run python -m mem.designs <design> <run> <pid>       # design: none, transcript, built, built_v2

- **none**: no memory at all. The floor: what the model says about a person it knows nothing about.
- **transcript**: every message kept as it was said, with its date, and searched by embedding (8 nearest). No model
  call when writing. The conversation is the record; this is the record, searched.
- **built** (Act 3, fixed before any results):
  1. The record: the user's messages, kept verbatim with their date, searched by embedding (6 nearest).
  2. A profile written by one model call per session. The model lists the user's statements about themselves, each
     with a key (from a starting list, or a new one), a value, a status (current, ended, considering, temporary,
     someone else, correction) and the user's own words as a quote.
  3. Code, not the model, decides what is current: a statement updates the profile only if it is about the user,
     its status is current, correction or ended, and its quote is found in what the user said that session. The
     newest value of a key wins; the old one is kept as "before that". Everything else (plans, trips, other people,
     unverifiable quotes) is kept as a note and never shown as a fact.
  4. The context for a question: the profile (each value with its date and what it replaced) and the 6 nearest
     user messages, with their dates.
- **built_v2** (exploratory, added after the pilot; amendment 10): built plus one rule. Replacing or ending a value
  the profile already holds needs a change word in the user's message that holds the quote (moved, switched, quit,
  started, new, now, no longer, sold, ...); without one the statement is kept as a note. In the pilot, built took
  "My colleague Sam is vegan" and "I'm in Prague this week for a conference" as the user's own new diet and city.
"""
from __future__ import annotations

import json
import re
import sys

import httpx
import numpy as np

from mem.common import EMBED_MODEL, MODEL, out_dir, run_person, url

PROFILE_KEYS = ["home_city", "employer", "job_title", "manager", "partner", "children", "child_birthday", "diet",
                "allergies", "usual_drink", "car", "sport", "pets", "languages"]
STATUSES = ["current", "ended", "considering", "temporary", "someone_else", "correction"]
EXTRACT_SYSTEM = """You keep a profile of the user for a personal assistant. Read the conversation and list every statement the USER makes about themselves or their life.

For each statement give:
- "key": one of the existing profile keys if it is about the same thing, otherwise a new short snake_case key.
- "value": the value in a few words (for example "Lisbon", "vegetarian", "Skoda Octavia").
- "status": "current" (true now), "ended" (no longer true: sold, quit, left), "considering" (an idea or a plan that has not happened), "temporary" (only for a short time, like a trip), "someone_else" (about another person), or "correction" (fixes something the user said before).
- "about": "user", or the name of the other person.
- "quote": the user's exact words that say it, copied from one of the user's messages.

Only the user's messages count. Never take a statement from the assistant's messages. Small talk and requests that say nothing about the user give no statements.

Answer with JSON only: {"statements": [{"key": ..., "value": ..., "status": ..., "about": ..., "quote": ...}]}"""
SCHEMA = {"type": "object", "properties": {"statements": {"type": "array", "items": {
    "type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"},
                                     "status": {"type": "string", "enum": STATUSES}, "about": {"type": "string"},
                                     "quote": {"type": "string"}},
    "required": ["key", "value", "status", "about", "quote"]}}}, "required": ["statements"]}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.lower())).strip()


class Embedder:
    """nomic-embed-text with the task prefixes its model card asks for."""

    def __init__(self, design: str):
        self.client = httpx.Client(base_url=url(design), timeout=3600)

    def __call__(self, texts: list[str], kind: str) -> np.ndarray:
        prefix = "search_query: " if kind == "query" else "search_document: "
        r = self.client.post("/api/embed", json={"model": EMBED_MODEL, "input": [prefix + t for t in texts]})
        r.raise_for_status()
        v = np.array(r.json()["embeddings"], dtype=np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)


class Record:
    """Messages kept verbatim with their date, searched by embedding."""

    def __init__(self, embed: Embedder, roles: tuple[str, ...]):
        self.embed, self.roles = embed, roles
        self.rows: list[dict] = []
        self.vecs = np.zeros((0, 768), np.float32)

    def add(self, s: dict) -> int:
        new = [{"date": s["date"], "role": m["role"], "text": m["text"]} for m in s["messages"] if m["role"] in self.roles]
        if new:
            self.vecs = np.vstack([self.vecs, self.embed([f"{m['role']}: {m['text']}" for m in new], "doc")])
            self.rows += new
        return len(new)

    def search(self, query: str, k: int) -> list[dict]:
        if not self.rows:
            return []
        sims = self.vecs @ self.embed([query], "query")[0]
        return [self.rows[i] for i in np.argsort(-sims)[:k]]

    @staticmethod
    def show(rows: list[dict]) -> str:
        return "\n".join(f"[{r['date']}] {r['role']}: {r['text']}" for r in sorted(rows, key=lambda r: r["date"]))


def run_none(run: str, pid: str) -> None:
    run_person(run, "none", pid, lambda s: None, lambda q: "", lambda: [])


def run_transcript(run: str, pid: str) -> None:
    rec = Record(Embedder("baseline"), ("user", "assistant"))
    run_person(run, "transcript", pid, rec.add, lambda q: Record.show(rec.search(q["text"], 8)),
               lambda: [{"text": f"{r['role']}: {r['text']}", "date": r["date"]} for r in rec.rows])


class Built:
    design = "built"

    def __init__(self, run: str, pid: str):
        self.rec = Record(Embedder(self.design), ("user",))
        self.llm = httpx.Client(base_url=url(self.design), timeout=7200)
        self.profile: dict[str, list[dict]] = {}     # key -> history, newest last: {value, from, to, quote}
        self.notes: list[dict] = []
        self.rejected: list[dict] = []
        self.log = out_dir(run, self.design, pid) / "extractions.jsonl"
        self.log.write_text("")

    def extract(self, s: dict) -> list[dict]:
        keys = sorted(set(PROFILE_KEYS) | set(self.profile))
        convo = "\n".join(f"{m['role']}: {m['text']}" for m in s["messages"])
        body = {"model": MODEL, "stream": False, "format": SCHEMA, "options": {"temperature": 0},
                "messages": [{"role": "system", "content": EXTRACT_SYSTEM},
                             {"role": "user", "content": f"Existing profile keys: {', '.join(keys)}\n\n"
                                                         f"Conversation ({s['date']}):\n{convo}"}]}
        r = self.llm.post("/api/chat", json=body)
        r.raise_for_status()
        raw = r.json()["message"]["content"]
        try:
            out = json.loads(raw).get("statements", [])
        except ValueError:
            out = []
        with self.log.open("a") as f:
            f.write(json.dumps({"idx": s["idx"], "raw": raw}, ensure_ascii=False) + "\n")
        return [x for x in out if isinstance(x, dict)]

    def ingest(self, s: dict) -> dict:
        self.rec.add(s)
        said = norm(" ".join(m["text"] for m in s["messages"] if m["role"] == "user"))
        applied = []
        for st in self.extract(s):
            key = norm(str(st.get("key", ""))).replace(" ", "_")
            value = str(st.get("value", "")).strip()
            status = st.get("status")
            about_user = norm(str(st.get("about", "user"))) in ("user", "the user", "me", "i", "")
            row = {"key": key, "value": value, "status": status, "about": st.get("about"), "quote": st.get("quote"),
                   "date": s["date"]}
            if not key or not value or not norm(str(st.get("quote", ""))) or norm(str(st["quote"])) not in said:
                self.rejected.append(row | {"why": "quote not in the user's messages"})
                continue
            if not about_user or status not in ("current", "correction", "ended"):
                self.notes.append(row)
                continue
            hist = self.profile.setdefault(key, [])
            if hist and hist[-1]["to"] is None:
                if status != "ended" and norm(hist[-1]["value"]) == norm(value):
                    continue
                if not self.may_change(st, s):
                    self.notes.append(row | {"status": f"{status}, no change word"})
                    continue
                hist[-1]["to"] = s["date"]
            hist.append({"value": None if status == "ended" else value, "ended": value if status == "ended" else None,
                         "from": s["date"], "to": None, "quote": st["quote"], "status": status})
            applied.append(row)
        return {"applied": applied}

    def may_change(self, st: dict, s: dict) -> bool:
        """built: any statement that passed the checks above may replace or end the current value."""
        return True

    def profile_text(self) -> str:
        lines = []
        for key, hist in sorted(self.profile.items()):
            cur, before = hist[-1], [h for h in hist[:-1] if h["value"]]
            if cur["value"] is None:
                line = f"- {key}: none any more ({cur['ended']} ended {cur['from']})"
            else:
                line = f"- {key}: {cur['value']} (since {cur['from']})"
            if before:
                line += "; before that: " + ", ".join(f"{h['value']} (until {h['to']})" for h in reversed(before))
            lines.append(line)
        return "\n".join(lines)

    def retrieve(self, q: dict) -> str:
        return ("What the user has told you (current values; code keeps the newest):\n" + (self.profile_text() or "(nothing yet)")
                + "\n\nThe user's own words that may help:\n" + Record.show(self.rec.search(q["text"], 6)))

    def dump(self) -> list[dict]:
        items = []
        for key, hist in self.profile.items():
            for h in hist:
                items.append({"text": f"{key}: {h['value'] if h['value'] else 'none (' + h['ended'] + ' ended)'}",
                              "kind": "profile", "key": key, "from": h["from"], "to": h["to"],
                              "current": h["to"] is None})
        items += [{"text": f"{n['key']}: {n['value']} ({n['status']}, about {n['about']})", "kind": "note"} for n in self.notes]
        items += [{"text": f"{n['key']}: {n['value']}", "kind": "rejected", "why": n["why"]} for n in self.rejected]
        return items


def run_built(run: str, pid: str) -> None:
    b = Built(run, pid)
    run_person(run, "built", pid, b.ingest, b.retrieve, b.dump)


# What says a fact of the user's changed: words of moving, switching, starting, quitting, ending or correcting
CHANGE_WORDS = re.compile(r"\b(moved|move|moving|relocat\w*|settled|new|now|started|switch\w*|chang\w*|quit|left|"
                          r"no more|no longer|any ?more|instead|took up|taken up|since|as of|joined|gone|became|"
                          r"these days|nowadays|sold|ended|gave up|got rid|goodbye|stopped|actually)\b", re.I)


class BuiltV2(Built):
    """built_v2 (exploratory, amendment 10): a value the profile holds changes only on the user's words of change."""
    design = "built_v2"

    def may_change(self, st: dict, s: dict) -> bool:
        if st.get("status") == "correction":
            return True
        q = norm(str(st.get("quote", "")))
        user = [m["text"] for m in s["messages"] if m["role"] == "user"]
        holding = [t for t in user if q and q in norm(t)] or user
        return bool(CHANGE_WORDS.search(" ".join(holding)))


def run_built_v2(run: str, pid: str) -> None:
    b = BuiltV2(run, pid)
    run_person(run, "built_v2", pid, b.ingest, b.retrieve, b.dump)


def main() -> None:
    design, run, pid = sys.argv[1:4]
    {"none": run_none, "transcript": run_transcript, "built": run_built, "built_v2": run_built_v2}[design](run, pid)


if __name__ == "__main__":
    main()
