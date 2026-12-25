# Integrations

NEXUS-CausalBench v3.1 in three evaluation frameworks. All use the answer reader of this repository
(`benchmark/run_evals.py`), so a model gets the same score in each. They run from a clone. None has
been accepted by its framework yet: the files are ready to propose.

| Framework | File | Tracks | Tested with |
|---|---|---|---|
| [Inspect AI](https://inspect.aisi.org.uk) | `inspect_nexus.py` | 1 to 5, with the probe loop | inspect-ai 0.3.298 |
| [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | `lm_eval_nexus/nexus_causalbench.yaml` | 1 to 4 | lm-eval 0.4.13 |
| [HELM](https://github.com/stanford-crfm/helm) | `helm_nexus.py` | 1 to 4, one per run | crfm-helm 0.5.16 |

```bash
inspect eval integrations/inspect_nexus.py --model openai/MODEL --reasoning-effort high -T lang=en

lm_eval --include_path integrations/lm_eval_nexus --tasks nexus_causalbench --model hf \
        --model_args pretrained=MODEL --apply_chat_template

PYTHONPATH=integrations helm-run --plugins integrations/helm_nexus.py --suite v1 --max-eval-instances 100 \
        --run-entries "nexus_causalbench:track=2,model=MODEL"
```

How they were tested: a local server that answers half of the questions right gives 50.0% in
Inspect AI (each of the five tracks) and in lm-eval (each of the four). HELM was run with its own `simple/model1`,
and its metric gives 100 of 100 right answers and 0 of 100 wrong ones.
