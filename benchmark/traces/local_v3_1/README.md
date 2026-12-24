# Small open models on v3.1, run on a CPU

Every answer of three small open models to the public v3.1 files, with the raw text and the
hashes that `run_evals.py` writes. No paid API was used.

| Model | File | Source and revision | SHA-256 of the file | Licence |
|---|---|---|---|---|
| Gemma 3 4B it | `gemma-3-4b-it-Q4_K_M.gguf` | `ggml-org/gemma-3-4b-it-GGUF` at `d0976223747697cb51e056d85c532013931fe52e` | `882e8d2db44dc554fb0ea5077cb7e4bc49e7342a1f0da57901c0802ea21a0863` | Gemma |
| Qwen3 4B Instruct 2507 | `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` | `unsloth/Qwen3-4B-Instruct-2507-GGUF` at `a06e946bb6b655725eafa393f4a9745d460374c9` | `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597` | Apache 2.0 |
| Llama 3.2 3B Instruct | `Llama-3.2-3B-Instruct-Q4_K_M.gguf` | `bartowski/Llama-3.2-3B-Instruct-GGUF` at `5ab33fa94d1d04e903623ae72c95d1696f09f9e8` | `6c1a2b41161032677be168d354123594c0e6e67d2b9227c84f296ad037c728ff` | Llama 3.2 |

Weights are quantized to 4 bits, so these scores are not those of the original models. The
server was llama.cpp (`f5e6915c2`), temperature 0, with the chat template of each file.

Every answer has the same limit, 2,048 tokens, and an answer cut there without a stated option
counts as wrong. Up to 16 questions were asked at a time.

- **Direct:** the question as published ("answer with the letter only").
- **Step by step:** the last line asks to reason and to end with `\boxed{}`.
- **Track 5:** the model may run experiments before it answers.

| Model | Direct, English | Direct, Spanish | Step by step, English | Track 5, English |
|---|---|---|---|---|
| Gemma 3 4B | Tracks 1-4 | Tracks 1-4 | Tracks 1-4 | yes |
| Llama 3.2 3B | Tracks 1-4 | Tracks 1-4 | Tracks 1-4 | yes |
| Qwen3 4B | Tracks 1-4 | not run | Track 2 only | not run |

Qwen3 writes long answers, about two hours for 100 questions here, so we left out its other
conditions to save time. We decided that before any of its step-by-step answers existed.

Settings that were not the same in every run:

- Flash attention was off, except in the English direct answers of Llama and in its first 104
  step-by-step answers, where llama.cpp chose the setting.
- Most direct answers of Gemma were asked one at a time, and the rest up to 16 at a time.
- Long runs were stopped and resumed. Finished answers were kept and not asked again.

The answers were read again with the evaluator of this commit after it learned to accept a last
line such as `C) send_signal`. That recovered 23 step-by-step answers of Llama, 11 of them right.
The raw text did not change. These runs are not in the v3.1 leaderboard: one average over the
tracks would mix two that a small model can solve with two that none of them does.

The limit matters. Qwen3 reasons even when it is asked for the letter only: with a first limit
of 64 tokens nearly all its answers were cut, and that run was discarded. A second run was
discarded because two evaluations shared one port and the server held another model. Since then
`run_evals.py` compares the model named in every reply with `--model`.

llama.cpp does not repeat long answers word by word when it serves several questions at a time,
even at temperature 0, so a new run can differ in a few items.

To repeat a run, start the server and then the evaluator:

```bash
llama-server -m gemma-3-4b-it-Q4_K_M.gguf --port 8091 -np 16 -c 49152 --flash-attn off
NEXUS_LOCAL_URL=http://127.0.0.1:8091/v1/chat/completions NEXUS_MAX_OUTPUT_TOKENS=2048 \
  python benchmark/run_evals.py --run --provider local --model gemma-3-4b-it-Q4_K_M \
  --bench benchmark/causal_bench_v3_1_en_500.jsonl --levels 1,2,3,4 --workers 16
```

## Results

Correct answers out of 100 per track. "Adj." counts the 50 items of Track 2 that need an
adjustment, and "Cut" the answers stopped by the limit on Tracks 1 to 4. Chance is 25 (12.5 for
"Adj."). A solver that adjusts for the direct common causes gets 31 on Track 3, one that ignores
colliders 54, and one that reads the graph of Track 2 without adjusting 75.

| Model | Prompt | Language | T1 | T2 | Adj. | T3 | T4 | T5 | Cut |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `gemma-3-4b-it-Q4_K_M` | direct | en | 28 | 28 | 4 | 28 | 36 | 22 | 0 |
| `gemma-3-4b-it-Q4_K_M` | direct | es | 30 | 25 | 0 | 28 | 26 | - | 0 |
| `gemma-3-4b-it-Q4_K_M` | steps | en | 48 | 31 | 7 | 29 | 45 | - | 9 |
| `Llama-3.2-3B-Instruct-Q4_K_M` | direct | en | 24 | 23 | 2 | 27 | 29 | 26 | 0 |
| `Llama-3.2-3B-Instruct-Q4_K_M` | direct | es | 23 | 23 | 5 | 25 | 42 | - | 0 |
| `Llama-3.2-3B-Instruct-Q4_K_M` | steps | en | 21 | 8 | 1 | 18 | 42 | - | 59 |
| `Qwen3-4B-Instruct-2507-Q4_K_M` | direct | en | 89 | 21 | 2 | 15 | 100 | - | 79 |
| `Qwen3-4B-Instruct-2507-Q4_K_M` | steps | en | - | 17 | 0 | - | - | - | 59 |

The 15 of Qwen3 on Track 3 is a floor: 67 of its 100 answers there were cut.

`python benchmark/model_report.py --json benchmark/local_models_report.json` computes the report.
