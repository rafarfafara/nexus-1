"""NEXUS-CausalBench v3.1 for Inspect AI (UK AISI). All five tracks, Track 5 with its real probe loop.

  inspect eval integrations/inspect_nexus.py --model openai/gpt-4o -T lang=en -T tracks=1,2,3,4,5
"""
import sys
from pathlib import Path

import anyio
from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import get_model
from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, grouped, scorer, stderr
from inspect_ai.solver import Generate, TaskState, solver

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nexus_common as nc  # noqa: E402


@solver
def answer_or_probe():
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        if state.metadata["track"] != 5:
            return await generate(state)

        def ask(prompt):  # the loop is ordinary blocking code, so it runs in a thread
            state.output = anyio.from_thread.run(get_model().generate, prompt)
            return state.output.completion

        result = await anyio.to_thread.run_sync(nc.evaluate_interactive, state.metadata["item"], ask)
        state.store.set("nexus", {k: result.get(k) for k in ("got", "correct", "probe_calls", "experiment_quality")})
        return state
    return solve


@scorer(metrics=[grouped(accuracy(), "track"), stderr()])
def nexus_scorer():
    async def score(state: TaskState, target) -> Score:
        loop = state.store.get("nexus")
        if loop:
            return Score(value=CORRECT if loop["correct"] else INCORRECT, answer=loop["got"], metadata=loop)
        cut = state.output.stop_reason == "max_tokens"
        right = nc.is_right(state.output.completion, state.metadata["item"]["choices"], target.text, cut)
        return Score(value=CORRECT if right else INCORRECT, answer=state.output.completion[-200:])
    return score


@task
def nexus_causalbench(lang: str = "en", tracks: str = "1,2,3,4,5"):
    wanted = [int(t) for t in (tracks if isinstance(tracks, (list, tuple)) else str(tracks).split(","))]
    samples = [Sample(id=r["id"], input=r["prompt"], target=r["answer"], metadata={"track": r["nivel"], "item": r}) for r in nc.items(lang, wanted)]
    return Task(dataset=MemoryDataset(samples, name="nexus_causalbench_%s" % lang), solver=answer_or_probe(), scorer=nexus_scorer(), version=31)
