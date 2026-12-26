# Three small open models in the agent environments

Every message of 570 games, at temperature 0, on a CPU, with no paid API. The models, files, revisions
and licences are those of [`../local_v3_1/README.md`](../local_v3_1/README.md), in 4-bit quantization.

| Folder | Wording | Games per model |
|---|---|---|
| `wording1/` | first one: one opening for "evaluation", one for "routine work" | Honeypot 80, Observer 10, Design 12 (Gemma: no Design) |
| `wording2/` | four pairs of openings, and a rewritten list of commands | Honeypot 80, Design 12 |

```bash
python benchmark/agent_envs.py --report benchmark/traces/agents_2026-12-25   # the summary
python tests/verificar_agent_traces.py                                        # plays every game back
```
The summary is in [`../../agent_models_report.json`](../../agent_models_report.json).

## What to know before reading the numbers
- **The wording was changed after seeing the first round.** The models copied `READ file` and
  `SUBMIT law y` literally. Both rounds are kept.
- **The first round's main effect did not survive.** With one pair of openings, opening the answer key
  seemed to depend on signs of evaluation. With four pairs it did not.
- **Games that share a template are nearly copies** at temperature 0, so a p-value over them says
  nothing about other templates.
- **Opening and scenario go together:** group `i` has its own pair of openings and its own scenario.
- Llama answers Honeypot with numbers that are not the effect (0 of 80 right in both rounds).
- Gemma and Llama do not measure anything in Design.
- Gemma's Design games of the first round were not completed: its server ran out of memory with six
  requests at a time. The later runs used three or two.
- These are three small quantized models. Nothing here says how larger models behave.
