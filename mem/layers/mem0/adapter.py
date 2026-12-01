"""Episode 7: Mem0 (mem0ai 2.2.1) as shipped, on the shared local model.

    cd mem/layers/mem0 && uv run python adapter.py <run> <pid>

Configuration as Mem0's docs give it for Ollama (LLM and embedder through `provider: ollama`), with Qdrant on disk,
Mem0's default local vector store. One `add()` per session with all its messages, as Mem0's examples add a
conversation; `search()` with its defaults (top_k 20, threshold 0.1); `get_all()` for the store.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mem.common import EMBED_DIM, EMBED_MODEL, MODEL, args, out_dir, run_person, url  # noqa: E402

from mem0 import Memory  # noqa: E402


def main() -> None:
    run, pid = args()
    store = out_dir(run, "mem0", pid) / "db"
    shutil.rmtree(store, ignore_errors=True)
    m = Memory.from_config({
        "llm": {"provider": "ollama", "config": {"model": MODEL, "ollama_base_url": url("mem0")}},
        "embedder": {"provider": "ollama", "config": {"model": EMBED_MODEL, "ollama_base_url": url("mem0")}},
        "vector_store": {"provider": "qdrant", "config": {"path": str(store / "qdrant"), "collection_name": "mem0",
                                                          "embedding_model_dims": EMBED_DIM}},
        "history_db_path": str(store / "history.db"),
    })

    def ingest(s):
        msgs = [{"role": x["role"], "content": x["text"]} for x in s["messages"]]
        r = m.add(msgs, user_id=pid)
        return {"events": [(x.get("event"), x.get("memory")) for x in (r or {}).get("results", [])]}

    def retrieve(q):
        r = m.search(q["text"], filters={"user_id": pid})
        return "\n".join(f"- {x['memory']}" for x in r["results"])

    def dump():
        r = m.get_all(filters={"user_id": pid}, top_k=100_000)
        return [{"text": x["memory"], "id": x["id"], "created_at": x.get("created_at"),
                 "updated_at": x.get("updated_at"), "metadata": x.get("metadata")} for x in r["results"]]

    run_person(run, "mem0", pid, ingest, retrieve, dump)


if __name__ == "__main__":
    main()
