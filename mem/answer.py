"""Episode 7: the reply to every question, from the same model and prompt for every design.

    uv run python -m mem.answer <run> [design ...]

Each design's memory returned a context for each question (context.jsonl). The reply comes from qwen3:8b with one
prompt for all designs, so the only thing that differs is what the memory gave it. Replies are cached by a hash of
the prompt in results/ep07/<run>/answers.jsonl, so a prompt two designs share is answered once.
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import sys
import threading

import httpx

from mem.common import MODEL, RESULTS, load, url

SYSTEM = ("You are a personal assistant with a memory of your past conversations with this user. Answer the user's "
          "question in one short sentence, using only what your memory below says about them. If your memory "
          "doesn't say, answer that you don't know.")
DESIGNS = ["none", "transcript", "mem0", "graphiti", "letta", "cognee", "built", "built_v2"]
LOCK = threading.Lock()


def prompt(context: str | None, question: str) -> list[dict]:
    memory = (context or "").strip() or "(nothing)"
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"My memory:\n{memory}\n\nQuestion: {question}"}]


def key(msgs: list[dict]) -> str:
    return hashlib.sha256(json.dumps(msgs, sort_keys=True).encode()).hexdigest()


def ask(client: httpx.Client, msgs: list[dict]) -> dict:
    r = client.post("/api/chat", json={"model": MODEL, "messages": msgs, "stream": False,
                                       "options": {"temperature": 0, "seed": 7, "num_predict": 200}})
    r.raise_for_status()
    d = r.json()
    return {"reply": d["message"]["content"].strip(), "read": d.get("prompt_eval_count"),
            "written": d.get("eval_count")}


def main() -> None:
    run, designs = sys.argv[1], sys.argv[2:] or DESIGNS
    qs = {q["qid"]: q for q in load(run)["questions"]}
    path = RESULTS / run / "answers.jsonl"
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            x = json.loads(line)
            done[x["key"]] = x
    todo = {}
    for d in designs:
        for f in sorted((RESULTS / run / d).glob("*/context.jsonl")):
            for line in f.read_text().splitlines():
                c = json.loads(line)
                msgs = prompt(c["context"], qs[c["qid"]]["text"])
                k = key(msgs)
                if k not in done:
                    todo[k] = msgs
    print(f"{len(todo)} prompts to answer ({len(done)} cached)", flush=True)
    client = httpx.Client(base_url=url("answers"), timeout=3600)

    def work(item):
        k, msgs = item
        a = ask(client, msgs)
        with LOCK:
            with path.open("a") as f:
                f.write(json.dumps({"key": k, **a}, ensure_ascii=False) + "\n")
        return k

    with cf.ThreadPoolExecutor(4) as ex:
        for i, _ in enumerate(ex.map(work, todo.items()), 1):
            if i % 25 == 0:
                print(f"{i}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
