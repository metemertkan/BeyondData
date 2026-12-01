"""Episode 7: Letta as shipped in November 2026: Letta Code 0.34.70, local backend, memory in MemFS.

    python mem/layers/letta/adapter.py <run> <pid>          # standard library only; drives the bd7-letta container

The Python Letta server (agents, memory blocks, archival memory over REST) is end-of-life; Letta now ships Letta
Code, whose agents keep their memory as Markdown files in a git repository (MemFS). The root files are part of the
agent's system prompt on every turn, and the agent edits them with its tools. This adapter drives it the way Letta
Code's headless mode documents: one agent per person (`letta agents create --personality blank`, the shared model
through `letta connect ollama`), a new conversation per session (`--new`), and each of the person's messages sent
with `letta -p`. Letta Code writes its own replies, so the scripted assistant messages are not sent.

Retrieval is what the agent has in its system prompt: its root memory files. The store is every Markdown file in
its memory, split into lines.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mem.common import MODEL, args, run_person  # noqa: E402

CONTAINER = "bd7-letta"


def sh(cmd: list[str], cwd: str = "/", timeout: int = 7200) -> str:
    r = subprocess.run(["docker", "exec", "-w", cwd, CONTAINER, *cmd], capture_output=True, text=True,
                       timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"exit {r.returncode}: {(r.stderr or r.stdout)[-3000:]}")
    return r.stdout


def main() -> None:
    run, pid = args()
    cwd = f"/work/{run}/{pid}"
    sh(["mkdir", "-p", cwd])
    agent = json.loads(sh(["letta", "--backend", "local", "agents", "create", "--name", f"{run}-{pid}",
                           "--personality", "blank", "--model", f"ollama/{MODEL}"]))["id"]
    memdir = f"/root/.letta/lc-local-backend/memfs/{agent}/memory"

    def ingest(s):
        replies = []
        first = True
        for m in s["messages"]:
            if m["role"] != "user":
                continue
            cmd = ["letta", "--backend", "local", "--agent", agent, "-p", m["text"], "--output-format", "json"]
            if first:
                cmd.insert(5, "--new")
                first = False
            out = sh(cmd, cwd=cwd)
            replies.append(out[-4000:])
        return {"agent": agent, "replies": replies}

    def root_files() -> str:
        return sh(["sh", "-c", 'cd "$0" && for f in *.md; do [ -f "$f" ] && printf "## %s\\n%s\\n\\n" "$f" "$(cat "$f")"; done',
                   memdir])

    def retrieve(q):
        return root_files()

    def dump():
        listing = sh(["sh", "-c", 'cd "$0" && find . -name "*.md" -not -path "./.git/*" | sort', memdir]).split()
        items = []
        for f in listing:
            text = sh(["cat", f"{memdir}/{f}"])
            body = text.split("---", 2)[2] if text.startswith("---") and text.count("---") >= 2 else text
            for line in body.splitlines():
                if line.strip():
                    items.append({"text": line.strip(), "file": f})
        commits = sh(["sh", "-c", 'cd "$0" && git log --oneline | wc -l', memdir]).strip()
        items.append({"text": "", "file": "", "kind": "meta", "commits": commits, "agent": agent})
        return items

    run_person(run, "letta", pid, ingest, retrieve, dump)


if __name__ == "__main__":
    main()
