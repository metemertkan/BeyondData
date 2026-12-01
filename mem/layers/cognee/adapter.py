"""Episode 7: Cognee (cognee 1.6.11) as shipped, on the shared local model.

    cd mem/layers/cognee && uv run python adapter.py <run> <pid>

Set up as Cognee's "Local Ollama Pipeline" guide does (the same environment variables, its embedded stack: the
Ladybug graph, LanceDB, SQLite), with the model and embedder replaced by the shared ones, and one store per person.
`remember()` per session as the guide calls it (`self_improvement=False`); retrieval is the guide's `recall()` with
`SearchType.GRAPH_COMPLETION` and `only_context=True`, which returns what Cognee would put in front of the model
without making the answer call. The store is the knowledge graph: every edge as "source, relation, target", and
every node with its description.

Two deviations, both forced by sharing one model server: `COGNEE_SKIP_CONNECTION_TEST=true`, because Cognee's
30-second connection test fails while the model is busy with other designs (Cognee's own error message suggests
it), and the model's context window is set by the server for every design (PLAN §3), not by Cognee's
`ollama_num_ctx` default of 2,048.
"""
from __future__ import annotations

import asyncio
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mem.common import EMBED_DIM, EMBED_MODEL, MODEL, args, arun_person, out_dir, transcript, url  # noqa: E402

RUN, PID = args()
DB = out_dir(RUN, "cognee", PID) / "db"
shutil.rmtree(DB, ignore_errors=True)
os.environ.update({
    "ENABLE_BACKEND_ACCESS_CONTROL": "false", "CACHING": "false", "COGNEE_SKIP_CONNECTION_TEST": "true",
    "LLM_PROVIDER": "ollama", "LLM_MODEL": MODEL, "LLM_ENDPOINT": url("cognee"), "LLM_API_KEY": "ollama",
    "LLM_TEMPERATURE": "0.0",
    "EMBEDDING_PROVIDER": "ollama", "EMBEDDING_MODEL": EMBED_MODEL, "EMBEDDING_ENDPOINT": url("cognee", "/api/embed"),
    "EMBEDDING_DIMENSIONS": str(EMBED_DIM), "HUGGINGFACE_TOKENIZER": "nomic-ai/nomic-embed-text-v1.5",
})

import cognee  # noqa: E402
from cognee.infrastructure.databases.graph import get_graph_engine  # noqa: E402
from cognee.modules.search.types import SearchType  # noqa: E402


async def main() -> None:
    cognee.config.set_graph_database_provider("ladybug")
    cognee.config.set_vector_db_provider("lancedb")
    cognee.config.data_root_directory(str(DB / "data"))
    cognee.config.system_root_directory(str(DB / "system"))
    await cognee.prune.prune_data()
    await cognee.prune.prune_system(metadata=True)

    async def ingest(s):
        r = await cognee.remember(transcript(s), dataset_name=PID, self_improvement=False)
        return {"result": str(r)[:500]}

    async def retrieve(q):
        r = await cognee.recall(query_text=q["text"], query_type=SearchType.GRAPH_COMPLETION, datasets=[PID],
                                only_context=True)
        parts = []
        for x in r if isinstance(r, list) else [r]:
            parts.append(getattr(x, "text", None) or getattr(x, "context", None) or str(x))
        return "\n".join(parts)

    async def dump():
        engine = await get_graph_engine()
        nodes, edges = await engine.get_graph_data()
        name, kind = {}, {}
        items = []
        for nid, props in nodes:
            nm = props.get("name") or props.get("text") or str(nid)
            name[str(nid)], kind[str(nid)] = nm, props.get("type")
            items.append({"text": f"{nm}: {props.get('description', '')}".strip(), "kind": "node",
                          "type": props.get("type"), "name": nm})
        for src, dst, rel, props in edges:
            s, d = name.get(str(src), str(src)), name.get(str(dst), str(dst))
            items.append({"text": f"{s} {rel} {d}", "kind": "edge", "relation": rel, "src": s, "dst": d,
                          "src_type": kind.get(str(src)), "dst_type": kind.get(str(dst))})
        return items

    await arun_person(RUN, "cognee", PID, ingest, retrieve, dump)


if __name__ == "__main__":
    asyncio.run(main())
