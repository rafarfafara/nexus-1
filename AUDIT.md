# External audit

Status: **no external audit has been done**. The audits in this repository were made by its authors
and their tools. This page is for anyone who wants to check the claims without trusting them.

## What to try to refute

| Claim | It is false if you find |
|---|---|
| The answers of v3.1 are right | one item whose marked option is wrong |
| A solver that sees only the local view stays at or below 31% (Track 3) and 50% (Track 2) | such a solver above the limit on ten new exams |
| Private exams do not repeat public questions | one repeated question in Tracks 1 to 4 |
| 16 test labels of Corr2Cause are wrong under every reading | a reading that makes one of them right |
| A solver that never reads the graph gets 96.9% of CLadder's questions with numbers | an arrow or a variable name reaching `by_count` in `benchmark/external_audit.py` |
| The key of a private round was fixed before the submissions | a key that differs and still matches the commitment |

## How
1. Clone the repository at a commit that you choose, and write its hash down.
2. `python scripts/reproduce_paper.py --json my_report.json` runs every check behind the paper (about two minutes on four cores, no network and no key; it needs numpy and Rust's `cargo`).
3. Generate exams with your own seed: `python benchmark/generar_examen_v3_privado.py --secret-seed N --lang en`.
4. Write your own attack. `causal-audit/` is a starting point, and using something else is better.
5. For the external benchmarks, download the data yourself from the sources listed in `benchmark/external_audit.py`.

## Signing the result
Copy `audit/attestation_template.json`, fill it in, and sign it with a key that others can already link to you:
```bash
ssh-keygen -Y sign -n nexus-audit -f ~/.ssh/id_ed25519 attestation.json      # writes attestation.json.sig
```
Publish both files wherever you like and open an issue with the link. Reports that refute a claim are listed first.
An audit counts as independent only if the auditor did not write this code, is not paid by its author, and says so in the file.
