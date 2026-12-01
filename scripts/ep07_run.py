"""Episode 7: run every design for every person, then the answers.

    uv run python -m scripts.ep07_run --run pilot                     # all designs, all people
    uv run python -m scripts.ep07_run --run pilot --designs mem0 built
    uv run python -m scripts.ep07_run --run pilot --answers           # after the designs: the replies

Designs run one after another, and each design's people run side by side. Running the layers together made them
slow each other down: a library's long system prompt fell out of the model's cache when another library took its
slot, and Cognee and Letta timed out waiting (PLAN §6). A design's people share its system prompt, so they keep the
cache warm and fill the model's parallel slots. Each person's output goes to results/ep07/<run>/<design>/<pid>/
(see mem/common.py), with its log in run.log; each design's start and end go to times.json.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from mem.common import RESULTS, load  # noqa: E402

LAYERS = ROOT / "mem" / "layers"
ORDER = ["none", "transcript", "built", "built_v2", "mem0", "cognee", "graphiti", "letta"]


def command(design: str, run: str, pid: str) -> tuple[list[str], Path]:
    if design in ("mem0", "graphiti", "cognee"):
        return ["uv", "run", "--quiet", "python", "adapter.py", run, pid], LAYERS / design
    if design == "letta":
        return [sys.executable, str(LAYERS / "letta" / "adapter.py"), run, pid], ROOT
    return ["uv", "run", "--quiet", "python", "-m", "mem.designs", design, run, pid], ROOT


def env_for(out: Path) -> dict:
    """Telemetry off for every library (nothing leaves the machine, and Mem0's telemetry keeps a vector store in
    ~/.mem0 that two processes can't open at once), and Mem0's own folder per person. REQUEST_TIMEOUT gives Cognee's
    LiteLLM the same 3600 s per call as every other layer (its default is 600 s; amendment 3)."""
    return os.environ | {"MEM0_TELEMETRY": "False", "MEM0_DIR": str(out / "mem0_home"),
                         "GRAPHITI_TELEMETRY_ENABLED": "false", "TELEMETRY_DISABLED": "1", "REQUEST_TIMEOUT": "3600"}


def run_person(design: str, run: str, pid: str) -> None:
    out = RESULTS / run / design / pid
    out.mkdir(parents=True, exist_ok=True)
    cmd, cwd = command(design, run, pid)
    t = time.time()
    with (out / "run.log").open("w") as log:
        code = subprocess.run(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, env=env_for(out)).returncode
    print(f"{time.strftime('%H:%M:%S')} {design} {pid} exit {code} in {time.time() - t:.0f} s", flush=True)


def run_design(design: str, run: str, pids: list[str]) -> None:
    started = time.time()
    with cf.ThreadPoolExecutor(len(pids)) as ex:
        list(ex.map(lambda pid: run_person(design, run, pid), pids))
    (RESULTS / run / design / "times.json").write_text(json.dumps({"start": started, "end": time.time(), "people": pids}))
    print(f"{time.strftime('%H:%M:%S')} {design} finished in {time.time() - started:.0f} s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", choices=["pilot", "full"], required=True)
    ap.add_argument("--designs", nargs="*", default=ORDER)
    ap.add_argument("--people", nargs="*")
    ap.add_argument("--answers", action="store_true")
    a = ap.parse_args()
    if a.answers:
        subprocess.run([sys.executable, "-m", "mem.answer", a.run], cwd=ROOT, check=True)
        return
    pids = a.people or [p["pid"] for p in load(a.run)["people"]]
    designs = [d for d in ORDER if d in a.designs]
    print(f"{time.strftime('%H:%M:%S')} {a.run}: {designs} x {pids}", flush=True)
    for d in designs:
        run_design(d, a.run, pids)


if __name__ == "__main__":
    main()
