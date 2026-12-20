# Outreach plan — expert critique for NEXUS-1 (English-first)

**Status:** prepared locally. **No email was sent, no DM posted, no endorsement requested.** Sending requires the author's own mail/LinkedIn/X account and explicit final review of each message. No contact email addresses are guessed or scraped here; confirm public professional contacts from each person's institutional page/profile before writing.

## Objective

Get a small number (8–15) of **specific, expert critiques** of the scope/claims/related work and at least one independent evaluation on a fresh private-seed exam. This is not a mass PR campaign; it is a scientific review round. The 2026-12-20 audit already improved the benchmark (v2.1); lead with that, not with hype.

## Who to contact (categories and suggested names)

Use public institutional pages / professional profiles. Prefer researchers and evaluation teams over CEO inboxes. Suggested names are starting points, not endorsements; verify current affiliation.

### A. Causal reasoning in LLMs / causal inference / causal discovery
- **Zhijing Jin** (CLadder / Corr2Cause / causal reasoning in LLMs) — closest benchmark lineage; ask about v2.1 Level 3/4 design and missing comparisons.
- **Elias Bareinboim** (causal inference, transportability, identification) — ask about identifiability/abstention and partial identification bounds.
- **Kun Zhang**, **Jonas Peters**, **Bernhard Schölkopf**, **Peter Spirtes**, **Ilyas Shpitser**, **Frederick Eberhardt** — causal discovery/identifiability perspective; request a short critique of what v3 exact SCMs should test.
- Authors of **CRASS**, **CausalBench**, **CausalQA**-style benchmarks (find current first authors from the papers).

### B. Evaluation integrity / contamination / generalization
- **LiveBench** authors (contamination-resistant evaluation) — ask about fresh-seed / commit-reveal design and pitfalls.
- **ARC Prize / François Chollet** (or ARC evals team) — ask about new-world generation and program-only shortcuts.
- **Stanford CRFM / HELM**, **MLCommons** evaluation working groups — benchmark design and reporting standards.
- **Epoch AI**, **METR**, **UK AI Security Institute**, **Apollo Research** — for independent evaluation, safety/containment track (`m22_reflex`), and red-teaming.

### C. Company researchers (not generic press/CEO inboxes)
- Evaluation / reasoning / safety researchers at DeepMind, OpenAI, Anthropic, Meta FAIR, Cohere, Mistral, AI2, EleutherAI. Prefer authors of recent eval/causal/safety papers with public profiles. One concise email to a named researcher working on evals is better than a generic company address.

### D. Spanish-speaking / local network
- **Diego Fernández Slezak** (UBA/Exactas) — arXiv endorsement request draft is in `ENDORSEMENT_DIEGO_FERNANDEZ_SLEZAK.md`.
- Latin American AI evaluation / causality groups and science communicators (including Alan / IA channels). Ask for critique or a video on the WASM counterfactual demo; do not ask a non-specialist to judge leaderboard validity.

## What to send

Attach or link:
1. `release/outreach/REVIEWER_ONE_PAGER.md` (one page; PDF optional).
2. Preprint PDF (7 pages): `preprint/NEXUS-1_Preprint.pdf`.
3. Repo: https://github.com/rafarfafara/nexus-1 · Demo: https://rafarfafara.github.io/nexus-1/
4. Optional: `benchmark/audit_v21_report.json` and `benchmark/PRUEBA_MAXIMA_V2.md` audit section.

Use `EMAIL_TEMPLATE_EN.md`; keep it under ~220 words; subject specific. No large attachments; no tokens/secrets.

## What to ask (specific, low burden)

1. Is the claim scope/limitations fair (especially v2.1 Level 3/4 and pilot N=170/50)?
2. Which related benchmarks/work should be cited or compared?
3. Would you run one model on the fresh private-seed held-out exam (we can provide the exam without public answers) or give 20 minutes of feedback?

Do **not** ask "is this breakthrough good?" or "please share/endorse"; ask for critique. If they find a shortcut, point to `BOUNTY.md` / issue #18.

## Channel playbook

- **Email** (primary): short, plain text, personal sentence referencing their paper/work, 3 links max. Follow up once after 7–10 days; stop if no reply.
- **X / LinkedIn DM**: 2–3 sentences + 2 links; no attachments. Only after engaging with their public work; avoid copy-paste spam.
- **GitHub issue #18 / Break-the-Bench**: public call for shortcut reports; invite named auditors to try v2.1.
- **Hacker News "Show HN"**: one post with demo + audit transparency; answer technical comments honestly.
- **Workshop CFP**: use `WORKSHOP_COVER_LETTER.md`; verify next-cycle ICML/NeurIPS workshop deadlines and fit.

## Tracking template (copy to a private sheet)

| # | Name | Area/affiliation | Channel | Sent (date) | Follow-up (date) | Reply | Outcome / requested action |
|---:|---|---|---|---|---|---|---|
| 1 | Diego Fernández Slezak | UBA/Exactas, ML | Email (author sends) | pending | pending | pending | arXiv endorsement + critique |
| 2 | Zhijing Jin | Causal LLM benchmarks | Email/X | pending | pending | pending | v2.1 N3/N4 review + citations |
| 3 | Elias Bareinboim | Causal inference | Email | pending | pending | pending | identifiability/abstention review |
| 4 | LiveBench authors | Eval integrity | Email | pending | pending | pending | fresh-seed design critique |
| 5 | ARC evals team | Generalization | Email/contact form | pending | pending | pending | new-world protocol critique |
| 6 | METR / UK AISI / Apollo | Independent evals / safety | Email/contact form | pending | pending | pending | private-seed run / m22_reflex review |
| 7 | Spanish-speaking eval groups | Regional | Email/LinkedIn | pending | pending | pending | critique / collaboration |

## Guardrails

- No fabricated claims, no inflated results; state v2.0 pilot limitations and v2.1 fixes immediately.
- No automated mass mail; no purchased lists; no scraped personal emails.
- Only send from the author's accounts after reviewing the final message. Do not include private keys, tokens or private exam files in emails.
- Credit useful critiques (with consent) in README/paper; shortcuts go to the Break-the-Bench process.
