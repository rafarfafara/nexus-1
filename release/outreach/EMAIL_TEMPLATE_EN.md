# Cold email template (English) — critique request

**Status:** draft. Send from the author's own email after personalizing; do not mass-send. Keep under ~220 words. Attach the one-pager only if useful.

---

**Subject:** Feedback request on NEXUS-1 (v2.1): exact causal benchmark + 2026-12-20 audit fixes

Hi [Name],

I'm Rafael, author of NEXUS-1 (https://github.com/rafarfafara/nexus-1), an open deterministic causal-world engine plus an AI benchmark testing whether models reason causally rather than recall labels. I'm reaching out because of your work on [specific paper/topic — one line].

[v2.1](https://github.com/rafarfafara/nexus-1/blob/main/preprint/NEXUS-1_Preprint.pdf) has 5 levels, 75 renamed-label canaries, a fresh private-seed held-out path, and exact binary-SCM worlds with justified abstention. An external audit (2026-12-20) found three real problems in v2.0 — the old "blind" file repeated the public dev questions, Level 4 had a 100/100 option-only shortcut, and Level 3 was underdetermined with no abstention option. v2.1 fixes Level 4 option symmetry (heuristics at chance, max 0.25), adds explicit `no_alcanza_la_informacion` with 16/100 verified ambiguity witnesses, and renames the answer-masked copies as explicitly NOT held-out; v2.0 is frozen legacy. Our first real leaderboard is a small public-dev pilot (N=170/50 stratified subsets due to free-tier quotas; all four models scored worse on canaries), raw traces are public, and v2.1 has no frontier results yet.

If you have 10–20 minutes, I would value three specific things: (1) is the claim scope/limitations fair? (2) which related benchmarks should we compare against or cite? (3) would you be open to a short call or to running one model on the fresh private-seed exam?

One-page summary: [link or attach `REVIEWER_ONE_PAGER.md` PDF]. Demo: https://rafarfafara.github.io/nexus-1/

Thanks for your time,
Rafael Argentino Romera Cordo
[email / GitHub / X / LinkedIn]

---

**Follow-up (7–10 days, one only):**

> Hi [Name], just floating this once in case it got buried — no problem if it's not your area. The v2.1 benchmark and the 2026-12-20 audit fixes are public in the repo; even a one-line pointer to the right related work would help. Thanks, Rafael.
