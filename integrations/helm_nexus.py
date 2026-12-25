"""NEXUS-CausalBench v3.1 for HELM (crfm-helm), Tracks 1 to 4, one track per run.

  helm-run --plugins integrations/helm_nexus.py --run-entries "nexus_causalbench:track=2,model=openai/gpt2" --suite v1 --max-eval-instances 100
"""
import sys
from pathlib import Path

from helm.benchmark.adaptation.adapter_spec import ADAPT_GENERATION, AdapterSpec
from helm.benchmark.metrics.metric import Metric, MetricSpec
from helm.benchmark.metrics.metric_name import MetricName
from helm.benchmark.metrics.statistic import Stat
from helm.benchmark.run_spec import RunSpec, run_spec_function
from helm.benchmark.scenarios.scenario import CORRECT_TAG, TEST_SPLIT, Input, Instance, Output, Reference, Scenario, ScenarioSpec

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nexus_common as nc  # noqa: E402


class NexusScenario(Scenario):
    name = "nexus_causalbench"
    description = "Exact causal questions with matched groups against shortcuts"
    tags = ["causal", "reasoning"]

    def __init__(self, track: int, lang: str = "en"):
        super().__init__()
        self.track, self.lang = int(track), lang

    def get_instances(self, output_path):
        return [Instance(Input(text=r["prompt"]), [Reference(Output(text=c), tags=[CORRECT_TAG] if c == r["answer"] else []) for c in r["choices"]],
                         split=TEST_SPLIT, id=r["id"]) for r in nc.items(self.lang, (self.track,))]


class NexusMetric(Metric):
    def evaluate_generation(self, adapter_spec, request_state, metric_service, eval_cache_path):
        refs, done = request_state.instance.references, request_state.result.completions[0]
        answer = next(r.output.text for r in refs if r.is_correct)
        cut = bool(done.finish_reason) and done.finish_reason.get("reason") == "length"
        return [Stat(MetricName("nexus_accuracy")).add(float(nc.is_right(done.text, [r.output.text for r in refs], answer, cut)))]


@run_spec_function("nexus_causalbench")
def nexus_run_spec(track: int, lang: str = "en") -> RunSpec:
    return RunSpec(
        name="nexus_causalbench:track=%s,lang=%s" % (track, lang),
        scenario_spec=ScenarioSpec(class_name="helm_nexus.NexusScenario", args={"track": int(track), "lang": lang}),
        adapter_spec=AdapterSpec(method=ADAPT_GENERATION, max_train_instances=0, num_outputs=1, max_tokens=2048, temperature=0.0,
                                 input_prefix="", input_suffix="", output_prefix="", stop_sequences=[]),
        metric_specs=[MetricSpec(class_name="helm_nexus.NexusMetric", args={})], groups=["nexus_causalbench"])
