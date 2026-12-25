# causal-audit

How much of a multiple-choice benchmark can be answered **without** the reasoning it claims to
test? `causal-audit` runs solvers that see only part of each question, on items they were not
trained on. It needs `numpy` and no language model, and takes seconds to a minute on a laptop.

```bash
pip install ./causal-audit        # from a clone. Not on PyPI yet; "causal-audit" there is another project
causal-audit my_benchmark.jsonl --group story
causal-audit test.csv --train train.csv --question prompt --answer label
```

Each row needs a question, the right answer, and optionally the list of options. `--group` names
the column that ties related questions (same story, same graph). They are held out together, and the
95% intervals resample whole groups. `--fail-above 0.35` returns exit code 1, for use in CI.

| Solver | Sees |
|---|---|
| position only | where the option is |
| options only | size, order and arithmetic of the options |
| options as text | the words of the options |
| last sentence only | the final question, without its context |
| question without numbers | all the words, no quantities |
| bag of words, and a small neural network | everything, without order beyond two words |

With a training split it also looks for the nearest training question of each test question, and
scores two rules: copy its answer, and give the opposite one.

Your own view is a function that returns tokens, and your own rule returns an option:

```python
import causal_audit as ca

def arrows_into_x(item, k):                       # what the solver may see of option k
    return [item["arrows_into_x"], str(k in item["offered"])]

report = ca.audit(items, views={"arrows into X": (arrows_into_x, "table")},
                  rules={"always the first": lambda item: 0})
print(ca.markdown(report))
```

Solvers: `table` (counts of exact combinations), `linear` (logistic model) and `neural` (one hidden
layer), all trained from scratch on the view.

With labels balanced exactly, cross-validated solvers that learn nothing score slightly below chance,
because each held-out item tips the balance of the rest the other way.

**How to read it.** A solver above chance shows that part of the score needs less than the full
question. None above chance does not prove that no shortcut exists: it means that these solvers
did not find one. A view that contains everything, such as the bag of words, may also be doing
legitimate work.

## Results on public benchmarks

`benchmark/external_audit.py` applies it to CLadder, Corr2Cause and CausalFlip. Numbers:
[`benchmark/external_audit_report.json`](../benchmark/external_audit_report.json).
