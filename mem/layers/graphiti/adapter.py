"""Episode 7: Graphiti (graphiti-core 0.32.1) as shipped, on the shared local model, with Neo4j.

    cd mem/layers/graphiti && uv run python adapter.py <run> <pid>

Set up as Graphiti's README documents for Ollama (`OpenAIGenericClient` at Ollama's OpenAI-style endpoint,
`OpenAIEmbedder`, `OpenAIRerankerClient`), with Neo4j as in its quickstart. One episode per session
(`EpisodeType.message`, reference time = the session's date, group = the person). Retrieval is the quickstart's
`graphiti.search(query)` with its defaults (hybrid search, 10 edges), printed as the quickstart prints it: the fact,
"valid from" and "valid until". The store is every entity edge (fact, valid_at, invalid_at, expired_at) and every
entity's summary.
"""
from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mem.common import EMBED_DIM, EMBED_MODEL, MODEL, args, arun_person, transcript, url  # noqa: E402

from graphiti_core import Graphiti  # noqa: E402
from graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient  # noqa: E402
from graphiti_core.edges import EntityEdge  # noqa: E402
from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig  # noqa: E402
from graphiti_core.llm_client.config import LLMConfig  # noqa: E402
from graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient  # noqa: E402
from graphiti_core.nodes import EntityNode, EpisodeType  # noqa: E402
from openai import AsyncOpenAI  # noqa: E402

NEO4J = ("bolt://127.0.0.1:7688", "neo4j", "beyonddata")


def day(d) -> str:
    return d.date().isoformat() if d else ""


async def main() -> None:
    run, pid = args()
    group = f"{run}-{pid}"
    base = url("graphiti", "/v1")
    cfg = LLMConfig(api_key="ollama", model=MODEL, small_model=MODEL, base_url=base)
    # the same per-call limit as every other layer (3600 s; the OpenAI client's default is 600 s), amendment 3
    llm = OpenAIGenericClient(config=cfg, client=AsyncOpenAI(api_key="ollama", base_url=base, timeout=3600))
    g = Graphiti(*NEO4J, llm_client=llm,
                 embedder=OpenAIEmbedder(config=OpenAIEmbedderConfig(api_key="ollama", embedding_model=EMBED_MODEL,
                                                                     embedding_dim=EMBED_DIM, base_url=base)),
                 cross_encoder=OpenAIRerankerClient(client=llm, config=cfg))
    await g.build_indices_and_constraints()
    # a fresh partition for this person
    await g.driver.execute_query("MATCH (n) WHERE n.group_id = $g DETACH DELETE n", g=group)

    async def ingest(s):
        when = datetime.fromisoformat(s["date"]).replace(hour=12, tzinfo=timezone.utc)
        r = await g.add_episode(name=f"{pid} session {s['idx']}", episode_body=transcript(s),
                                source=EpisodeType.message, source_description="chat with the assistant",
                                reference_time=when, group_id=group)
        return {"nodes": [n.name for n in r.nodes], "edges": [e.fact for e in r.edges]}

    async def retrieve(q):
        edges = await g.search(q["text"], group_ids=[group])
        lines = []
        for e in edges:
            line = f"- {e.fact}"
            if e.valid_at:
                line += f" (valid from {day(e.valid_at)}"
                line += f" until {day(e.invalid_at)})" if e.invalid_at else ")"
            elif e.invalid_at:
                line += f" (valid until {day(e.invalid_at)})"
            lines.append(line)
        return "\n".join(lines)

    async def dump():
        edges = await EntityEdge.get_by_group_ids(g.driver, [group])
        nodes = await EntityNode.get_by_group_ids(g.driver, [group])
        items = [{"text": e.fact, "kind": "edge", "name": e.name, "valid_at": day(e.valid_at),
                  "invalid_at": day(e.invalid_at), "expired_at": day(e.expired_at)} for e in edges]
        items += [{"text": f"{n.name}: {n.summary}", "kind": "node", "name": n.name} for n in nodes]
        return items

    try:
        await arun_person(run, "graphiti", pid, ingest, retrieve, dump)
    finally:
        await g.close()


if __name__ == "__main__":
    asyncio.run(main())
