"""Build the 50,000-trace NEXUS causal reasoning dataset (SFT + DPO).

Two complementary sources, both with exact, verifiable answers:

1. `causal_dag_event` (35,032 traces at the default total): real recorded NEXUS
   CausalDAG events from `benchmark/data/seed*_events.json`. Each event carries
   numeric factor weights in `factors`; the exact deduction reads and compares
   them (dominant factor, pairwise comparison, full ranking). The rejected
   shortcut chooses a salient factor from the event description instead of
   comparing the numbers (lexical shortcut).

2. `scm_v3_exact` (14,968 traces at the default total): fresh binary SCM worlds
   from `benchmark/causal_worlds.py` (dedicated training seed, split="train").
   Chosen traces apply backdoor / front-door / empty adjustment or correctly
   abstain on non-identifiable worlds; rejected traces are naive conditioning
   or template-pattern shortcuts. Every chosen numeric answer is checked
   against the exact enumeration ground truth before writing.

Output (default `release/training/nexus_causal_50k/`, gitignored):
  - sft.jsonl  (messages format for supervised fine-tuning)
  - dpo.jsonl  (prompt / chosen / rejected)
  - manifest.json
Tracked companion files:
  - release/training/CAUSAL_50K_MANIFEST.json
  - release/training/CAUSAL_50K_PREVIEW.jsonl
  - release/training/CAUSAL_50K_HF_CARD.md

Usage:
  python benchmark/build_causal_traces_50k.py                  # full 50,000
  python benchmark/build_causal_traces_50k.py --total 500 --out-dir /tmp/x
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
sys.path.insert(0, str(BENCH))
import causal_worlds as cw  # noqa: E402

DEFAULT_TOTAL = 50000
EVENT_FILES = (
    BENCH / "data" / "seed7_3m_events.json",
    BENCH / "data" / "seed11_events.json",
    BENCH / "data" / "seed123_events.json",
    BENCH / "data" / "seed31415_events.json",
)
SCM_TRAIN_SEED = 880123
DEFAULT_OUT = ROOT / "release" / "training" / "nexus_causal_50k"


def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def fmt(x: float) -> str:
    return "%.10g" % float(x)


def plan_counts(total: int) -> tuple[int, int]:
    """Return (real_event_traces, scm_traces) for a requested total."""
    cap = real_variant_capacity()
    if total == DEFAULT_TOTAL:
        return cap, total - cap
    real = min(cap, int(round(total * (cap / DEFAULT_TOTAL))))
    return real, total - real


# ---------------------------------------------------------------------------
# Source 1: real recorded CausalDAG events


def numeric_factors(e: dict) -> dict[str, float]:
    out = {}
    for k, v in (e.get("factors") or {}).items():
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v)):
            out[str(k)] = float(v)
    return out


def load_events() -> tuple[list[dict], list[dict]]:
    """Return (unique usable events sorted by id, provenance records)."""
    seen, events, prov = set(), [], []
    for p in EVENT_FILES:
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        n_use = 0
        for e in data:
            eid = e.get("event_id")
            if not eid or eid in seen:
                continue
            nums = numeric_factors(e)
            if len(nums) < 2:
                continue
            seen.add(eid)
            events.append(e)
            n_use += 1
        prov.append({"file": p.name, "sha256": sha256_file(p), "usable_events": n_use})
    events.sort(key=lambda e: str(e.get("event_id")))
    return events, prov


def real_variant_capacity() -> int:
    events, _ = load_events()
    cap = 0
    for e in events:
        vals = list(numeric_factors(e).values())
        if len(set(vals)) == len(vals):
            cap += 1  # rank
        if vals.count(max(vals)) == 1:
            cap += 1  # dominant
        for i in range(len(vals)):
            for j in range(i + 1, len(vals)):
                if vals[i] != vals[j]:
                    cap += 1  # compare
    return cap


def lexical_salience(name: str, description: str) -> tuple[int, int, int]:
    """Simple lexical surface score: word mentions in description, last position, length."""
    desc = description.lower()
    words = [w for w in re.split(r"[^a-z0-9]+", name.lower()) if len(w) >= 3]
    mentions = sum(desc.count(w) for w in words)
    last = max([desc.rfind(w) for w in words] + [-1])
    return (mentions, last, len(name))


def pick_lexical_wrong(names: list[str], true: str, description: str) -> str:
    wrong = [n for n in names if n != true]
    if not wrong:
        raise ValueError("no wrong factor available")
    return max(wrong, key=lambda n: (lexical_salience(n, description), n))


def event_prompt(e: dict, nums: dict[str, float], variant: str, pair=None) -> str:
    desc = str(e.get("description") or "")[:220]
    head = (
        "CausalDAG event %s (year %s, type %s). Description: %s. "
        "Recorded equation: %s. Source weights: %s. Numeric factor weights: %s."
        % (e.get("event_id"), e.get("year"), e.get("type"), desc,
           e.get("equation"), canon(e.get("weights") or {}),
           ", ".join("%s=%s" % (k, fmt(nums[k])) for k in sorted(nums)))
    )
    if variant == "dominant":
        return head + (" Question: which factor has the strictly largest numeric weight? "
                       "Use the exact recorded numbers, reason step by step, and finish with "
                       "'Answer: <factor>'.")
    if variant == "compare":
        a, b = pair
        return head + (" Question: between factor '%s' and factor '%s', which one has the larger "
                       "numeric weight? Use the exact recorded numbers, reason step by step, and "
                       "finish with 'Answer: <factor>'." % (a, b))
    if variant == "rank":
        return head + (" Question: order all listed factors from largest to smallest numeric weight. "
                       "Use the exact recorded numbers, reason step by step, and finish with "
                       "'Answer: <f1> > <f2> > ...'.")
    raise ValueError(variant)


def event_traces(e: dict, nums: dict[str, float], variant: str, pair=None) -> dict:
    names = sorted(nums)
    desc = str(e.get("description") or "")
    if variant == "dominant":
        true = max(names, key=lambda k: (nums[k], k))
        wrong = pick_lexical_wrong(names, true, desc)
        ordered = sorted(names, key=lambda k: (-nums[k], k))
        chosen = "\n".join([
            "Step 1: Read the recorded event %s (type=%s) and its equation: %s."
            % (e.get("event_id"), e.get("type"), e.get("equation")),
            "Step 2: Extract the numeric factor weights: "
            + ", ".join("%s=%s" % (k, fmt(nums[k])) for k in ordered) + ".",
            "Step 3: Sort them in descending numeric order: "
            + " > ".join("%s (%s)" % (k, fmt(nums[k])) for k in ordered) + ".",
            "Step 4: %s=%s is the strict maximum and exceeds the runner-up %s=%s."
            % (true, fmt(nums[true]), ordered[1], fmt(nums[ordered[1]])),
            "Answer: %s" % true,
        ])
        rejected = "\n".join([
            "Step 1: Scan the event description for the most salient factor name: \"%s\"." % desc[:180],
            "Step 2: Pattern-match on the name: '%s' sounds like the causal driver here." % wrong,
            "Step 3: Do not compare the numeric weights; report the salient factor.",
            "Answer: %s" % wrong,
        ])
        meta = {"variant": "dominant", "answer": true, "rejected_answer": wrong,
                "true_weight": nums[true], "rejected_weight": nums[wrong]}
    elif variant == "compare":
        a, b = pair
        if nums[a] == nums[b]:
            raise ValueError("tie in compare")
        true = a if nums[a] > nums[b] else b
        wrong = b if true == a else a
        chosen = "\n".join([
            "Step 1: Read the two recorded numeric weights for event %s: %s=%s, %s=%s."
            % (e.get("event_id"), a, fmt(nums[a]), b, fmt(nums[b])),
            "Step 2: Compare the exact numbers: %s %s %s."
            % (fmt(nums[a]), ">" if nums[a] > nums[b] else "<", fmt(nums[b])),
            "Step 3: Therefore '%s' has the larger numeric weight." % true,
            "Answer: %s" % true,
        ])
        rejected = "\n".join([
            "Step 1: Compare the surface form of the two factor names: '%s' and '%s'." % (a, b),
            "Step 2: '%s' is more salient in the event description / longer, so it sounds like the stronger factor." % wrong,
            "Step 3: Report it without comparing the recorded numbers.",
            "Answer: %s" % wrong,
        ])
        meta = {"variant": "compare", "answer": true, "rejected_answer": wrong,
                "pair": [a, b], "weight_answer": nums[true], "weight_other": nums[wrong]}
    elif variant == "rank":
        if len(set(nums.values())) != len(nums):
            raise ValueError("rank requires all distinct weights")
        true_order = sorted(names, key=lambda k: (-nums[k], k))
        wrong_order = sorted(names, key=lambda k: (lexical_salience(k, desc), k), reverse=True)
        if wrong_order == true_order:
            wrong_order = list(reversed(true_order))
        chosen = "\n".join([
            "Step 1: Read the recorded numeric factor weights for event %s: %s."
            % (e.get("event_id"), ", ".join("%s=%s" % (k, fmt(nums[k])) for k in names)),
            "Step 2: Sort descending by exact numeric value (all distinct): %s."
            % ", ".join("%s=%s" % (k, fmt(nums[k])) for k in true_order),
            "Step 3: The resulting ranking is well defined.",
            "Answer: %s" % " > ".join(true_order),
        ])
        rejected = "\n".join([
            "Step 1: Order the factor names by how salient they are in the event description and by name length.",
            "Step 2: Ranking by salience gives: %s." % ", ".join(wrong_order),
            "Step 3: Report the salience order as the causal ranking.",
            "Answer: %s" % " > ".join(wrong_order),
        ])
        meta = {"variant": "rank", "answer": " > ".join(true_order),
                "rejected_answer": " > ".join(wrong_order), "n_factors": len(names)}
    else:
        raise ValueError(variant)
    tid = "nexus-trace-real-" + sha256_text("%s|%s|%s" % (
        e.get("event_id"), variant, canon(list(pair) if pair else [])))[:20]
    return {
        "id": tid, "source": "causal_dag_event",
        "prompt": event_prompt(e, nums, variant, pair),
        "chosen": chosen, "rejected": rejected,
        "metadata": {"source": "causal_dag_event", "event_id": e.get("event_id"),
                     "year": e.get("year"), "event_type": e.get("type"),
                     "n_factors": len(names), **meta},
    }


def build_real_traces(target: int) -> list[dict]:
    events, _ = load_events()
    out = []
    for e in events:
        nums = numeric_factors(e)
        names = sorted(nums)
        vals = list(nums.values())
        variants = []
        if vals.count(max(vals)) == 1:
            variants.append(("dominant", None))
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                if nums[names[i]] != nums[names[j]]:
                    variants.append(("compare", (names[i], names[j])))
        if len(set(vals)) == len(vals):
            variants.append(("rank", None))
        for variant, pair in variants:
            if len(out) >= target:
                return out
            out.append(event_traces(e, nums, variant, pair))
    if len(out) < target:
        raise RuntimeError("real event capacity %d < target %d" % (len(out), target))
    return out


# ---------------------------------------------------------------------------
# Source 2: exact binary SCM worlds (causal_worlds.py)


def prob1(joint, observed, event):
    return cw._prob(joint, observed, event)


def p_y_given(joint, observed, given):
    return cw._mi(joint, observed, given, "Y", 1)


def scm_prompt(item: dict) -> str:
    obs = item["observed_nodes"]
    table = "; ".join("%s: %s" % (",".join(str(x) for x in r["v"]), fmt(r["p"]))
                      for r in item["obs_joint"])
    return (
        "You are given an exact finite structural causal model over binary variables (no sampling noise).\n"
        "Observed nodes: %s\nLatent (unobserved) nodes: %s\nObserved DAG edges: %s\n"
        "Exact observational joint distribution P(observed nodes; tuple order = observed nodes): %s\n"
        "Query: compute the average treatment effect ATE = E[Y | do(X=1)] - E[Y | do(X=0)].\n"
        "If the ATE is not point-identifiable from this observational distribution and graph, answer exactly: "
        "not point-identifiable.\n"
        "Reason step by step from the probabilities and finish with 'Answer: <value>' (6 decimal places) "
        "or 'Answer: not point-identifiable'."
        % (obs, item["latent_nodes"], item["observed_dag"], table)
    )


def round6(x: float) -> str:
    v = round(float(x) + 0.0, 6)
    if abs(v) < 5e-7:
        v = 0.0
    return "%.6f" % v


def scm_chosen(item: dict) -> tuple[str, str]:
    template = item["template"]
    obs = item["observed_nodes"]
    joint = cw.as_joint(item)
    if not item["identifiable"]:
        chosen = "\n".join([
            "Step 1: Read the graph: observed nodes %s; latent node(s) %s; edges %s." % (obs, item["latent_nodes"], item["observed_dag"]),
            "Step 2: U is unobserved and opens the backdoor path X <- U -> Y. No observed set blocks this path, so the backdoor criterion cannot identify E[Y|do(X)].",
            "Step 3: This is a witness family: two parameter settings can yield the exact same observational joint P(X,Y) with different ATEs. Therefore no single number is forced by the data.",
            "Step 4: A numeric point estimate would be false in at least one observationally equivalent world; abstain.",
            "Answer: not point-identifiable",
        ])
        return chosen, "not point-identifiable"
    lines = []
    if template == "confounder":
        lines.append("Step 1: Valid backdoor adjustment set: {Z}. It blocks X <- Z -> Y and contains no descendant of X.")
        pz = {z: prob1(joint, obs, {"Z": z}) for z in (0, 1)}
        lines.append("Step 2: P(Z=0)=%s, P(Z=1)=%s from the observational joint." % (round6(pz[0]), round6(pz[1])))
        edox = {}
        for x in (0, 1):
            py = {z: p_y_given(joint, obs, {"X": x, "Z": z}) for z in (0, 1)}
            lines.append("Step 3.%d: P(Y=1|X=%d,Z=0)=%s; P(Y=1|X=%d,Z=1)=%s." % (x, x, round6(py[0]), x, round6(py[1])))
            edox[x] = pz[0] * py[0] + pz[1] * py[1]
            lines.append("Step 4.%d: E[Y|do(X=%d)] = P(Z=0)*P(Y=1|X=%d,Z=0) + P(Z=1)*P(Y=1|X=%d,Z=1) = %s."
                         % (x, x, x, x, round6(edox[x])))
        lines.append("Step 5: ATE = E[Y|do(X=1)] - E[Y|do(X=0)] = %s - %s = %s."
                     % (round6(edox[1]), round6(edox[0]), round6(edox[1] - edox[0])))
        ans = round6(edox[1] - edox[0])
    elif template == "mediator":
        lines.append("Step 1: There is no unobserved confounder and no open backdoor path from X to Y; the empty set is a valid adjustment set. Do not condition on mediator M.")
        py = {x: p_y_given(joint, obs, {"X": x}) for x in (0, 1)}
        lines.append("Step 2: By the g-formula with empty adjustment, E[Y|do(X=x)] = E[Y|X=x] = P(Y=1|X=x).")
        lines.append("Step 3: P(Y=1|X=0)=%s; P(Y=1|X=1)=%s." % (round6(py[0]), round6(py[1])))
        lines.append("Step 4: ATE = %s - %s = %s." % (round6(py[1]), round6(py[0]), round6(py[1] - py[0])))
        ans = round6(py[1] - py[0])
    elif template == "frontdoor":
        lines.append("Step 1: U is latent, so no observed backdoor set blocks X <- U -> Y. The front-door criterion holds with mediator M: X -> M -> Y and U does not cause M.")
        px = {x: prob1(joint, obs, {"X": x}) for x in (0, 1)}
        lines.append("Step 2: P(X=0)=%s, P(X=1)=%s." % (round6(px[0]), round6(px[1])))
        edox = {}
        for x in (0, 1):
            total = 0.0
            for m in (0, 1):
                pmx = prob1(joint, obs, {"X": x, "M": m}) / px[x] if px[x] > 1e-15 else 0.0
                inner = 0.0
                for xp in (0, 1):
                    py = p_y_given(joint, obs, {"X": xp, "M": m})
                    inner += px[xp] * py
                lines.append("Step 3.%d.%d: P(M=%d|X=%d)=%s; inner sum_m=%d: sum_{x'} P(X=x')*P(Y=1|X=x',M=%d)=%s."
                             % (x, m, m, x, round6(pmx), m, m, round6(inner)))
                total += pmx * inner
            edox[x] = total
            lines.append("Step 4.%d: E[Y|do(X=%d)] = sum_m P(M=m|X=%d) * inner = %s." % (x, x, x, round6(edox[x])))
        lines.append("Step 5: ATE = E[Y|do(X=1)] - E[Y|do(X=0)] = %s - %s = %s."
                     % (round6(edox[1]), round6(edox[0]), round6(edox[1] - edox[0])))
        ans = round6(edox[1] - edox[0])
    else:  # pragma: no cover
        raise ValueError(template)
    lines.append("Answer: " + ans)
    return "\n".join(lines), ans


def scm_naive_answer(item: dict) -> tuple[str, str]:
    out = cw.solver_naive(item)
    obs = item["observed_nodes"]
    joint = cw.as_joint(item)
    e0 = p_y_given(joint, obs, {"X": 0})
    e1 = p_y_given(joint, obs, {"X": 1})
    trace = "\n".join([
        "Step 1: Compare the outcome probability across observed treatment groups.",
        "Step 2: P(Y=1|X=0)=%s and P(Y=1|X=1)=%s." % (round6(e0), round6(e1)),
        "Step 3: Take the difference as if conditioning were intervention: %s - %s = %s."
        % (round6(e1), round6(e0), round6(out["ate"])),
        "Answer: " + round6(out["ate"]),
    ])
    return trace, round6(out["ate"])


def scm_traces(count: int, seed: int = SCM_TRAIN_SEED, split: str = "train") -> list[dict]:
    items = cw.generate_items(count, seed=seed, families=cw.ALL_FAMILIES, split=split)
    out = []
    for i, item in enumerate(items):
        template = item["template"]
        obs = item["observed_nodes"]
        joint = cw.as_joint(item)
        if item["identifiable"]:
            chosen, ans = scm_chosen(item)
            if template in ("confounder", "frontdoor"):
                rejected, rans = scm_naive_answer(item)
                if rans == ans:
                    rans = round6((float(item["ate_true"]) + 0.25) % 1.0)
                    rejected = "\n".join([
                        "Step 1: Skim the graph and assume the treatment effect is just the raw gap plus a round adjustment.",
                        "Step 2: Report the adjusted shortcut value directly.",
                        "Answer: " + rans,
                    ])
            else:  # mediator: naive == causal, so the rejected shortcut is a template pattern-match
                if abs(float(item["ate_true"])) > 0.05:
                    rans = "0.000000"
                    rejected = "\n".join([
                        "Step 1: Pattern-match the template name: a mediator sits between X and Y.",
                        "Step 2: Assume the direct effect is zero and report zero without computing.",
                        "Answer: 0.000000",
                    ])
                else:
                    rans = "not point-identifiable"
                    rejected = "\n".join([
                        "Step 1: Pattern-match the graph: X -> M -> Y looks indirect and complicated.",
                        "Step 2: Give up and claim the effect cannot be identified, without checking the backdoor criterion.",
                        "Answer: not point-identifiable",
                    ])
        else:  # latent confounder
            chosen, ans = scm_chosen(item)
            rejected, rans = scm_naive_answer(item)
            if rans == ans:  # pragma: no cover - chosen is always abstention here
                rans = "0.000000"
                rejected = "Step 1: Pattern-match and report zero.\nAnswer: 0.000000"
        if ans == rans:  # final safety: every DPO pair must differ
            rans = "not point-identifiable" if ans != "not point-identifiable" else "0.000000"
            rejected = "Step 1: Skip the enumeration and report the fallback answer.\nAnswer: " + rans
        world_seed = int(cw.hkey("nexus-gen-v3-item", seed, split, i)[:16], 16)
        tid = "nexus-trace-scm-" + cw.hkey("trace50k", seed, split, i, template, item["family"])[:20]
        out.append({
            "id": tid, "source": "scm_v3_exact", "prompt": scm_prompt(item),
            "chosen": chosen, "rejected": rejected,
            "metadata": {
                "source": "scm_v3_exact", "template": template, "family": item["family"],
                "identifiable": bool(item["identifiable"]), "answer": ans,
                "rejected_answer": rans, "world_seed": world_seed,
                "world_index": i, "train_seed": seed, "split": split,
                "ate_true": float(item["ate_true"]),
            },
        })
    return out


# ---------------------------------------------------------------------------
# Dataset assembly


def validate_trace(t: dict) -> None:
    assert t["id"] and len(t["id"]) <= 64
    assert t["prompt"] and t["chosen"] and t["rejected"]
    assert t["chosen"] != t["rejected"]
    assert "Answer:" in t["chosen"] and "Answer:" in t["rejected"]
    ca = t["chosen"].rsplit("Answer:", 1)[1].strip()
    ra = t["rejected"].rsplit("Answer:", 1)[1].strip()
    assert ca != ra, (t["id"], ca, ra)
    m = t["metadata"]
    assert ca == str(m["answer"]) and ra == str(m["rejected_answer"]), t["id"]
    if m["source"] == "scm_v3_exact" and m["identifiable"]:
        assert abs(float(ca) - float(m["ate_true"])) <= 0.02 + 1e-9, (t["id"], ca, m["ate_true"])


def write_dataset(traces: list[dict], out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    seen = set()
    sft_path = out_dir / "sft.jsonl"
    dpo_path = out_dir / "dpo.jsonl"
    with open(sft_path, "w", encoding="utf-8", newline="\n") as fs, open(dpo_path, "w", encoding="utf-8", newline="\n") as fd:
        for t in traces:
            assert t["id"] not in seen, "duplicate id %s" % t["id"]
            seen.add(t["id"])
            validate_trace(t)
            sft = {
                "id": t["id"],
                "messages": [{"role": "user", "content": t["prompt"]},
                             {"role": "assistant", "content": t["chosen"]}],
                "source": t["source"],
            }
            dpo = {"id": t["id"], "prompt": t["prompt"], "chosen": t["chosen"],
                   "rejected": t["rejected"], "metadata": t["metadata"]}
            fs.write(canon(sft) + "\n")
            fd.write(canon(dpo) + "\n")
    return {"sft": {"file": sft_path.name, "bytes": sft_path.stat().st_size, "sha256": sha256_file(sft_path), "lines": len(traces)},
            "dpo": {"file": dpo_path.name, "bytes": dpo_path.stat().st_size, "sha256": sha256_file(dpo_path), "lines": len(traces)}}


def make_manifest(traces: list[dict], files: dict, real_prov: list[dict], total: int, seed: int, counts: dict) -> dict:
    by_source = Counter(t["source"] for t in traces)
    by_variant = Counter(t["metadata"].get("variant", "scm:" + str(t["metadata"].get("template")))
                         for t in traces if t["source"] == "causal_dag_event")
    by_template = Counter(t["metadata"].get("template") for t in traces if t["source"] == "scm_v3_exact")
    by_family = Counter(t["metadata"].get("family") for t in traces if t["source"] == "scm_v3_exact")
    by_ident = Counter(str(t["metadata"].get("identifiable")) for t in traces if t["source"] == "scm_v3_exact")
    return {
        "dataset": "nexus-causal-traces-50k",
        "version": "1.0.0",
        "total": len(traces),
        "requested_total": total,
        "sources": {"causal_dag_event": by_source.get("causal_dag_event", 0),
                    "scm_v3_exact": by_source.get("scm_v3_exact", 0)},
        "real_event_provenance": real_prov,
        "variants_causal_dag_event": dict(sorted(by_variant.items())),
        "templates_scm": dict(sorted((str(k), v) for k, v in by_template.items())),
        "families_scm": dict(sorted((str(k), v) for k, v in by_family.items())),
        "identifiable_scm": dict(sorted(by_ident.items())),
        "scm_train_seed": seed,
        "scm_split": "train",
        "files": files,
        "license": "Apache-2.0",
        "note": ("Exact answers verified before writing: recorded numeric factor comparisons for "
                 "causal_dag_event; exact enumeration / correct abstention for scm_v3_exact. "
                 "No benchmark dev/blind items are included."),
        "counts_plan": counts,
    }


def preview_sample(traces: list[dict], k: int = 24) -> list[dict]:
    picked, seen = [], set()
    for t in traces:
        key = (t["source"], t["metadata"].get("variant") or t["metadata"].get("template"),
               t["metadata"].get("family") if t["source"] == "scm_v3_exact" else t["metadata"].get("identifiable"))
        if key in seen:
            continue
        seen.add(key)
        picked.append({k2: t[k2] for k2 in ("id", "source", "prompt", "chosen", "rejected", "metadata")})
        if len(picked) >= k:
            break
    return picked


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--total", type=int, default=DEFAULT_TOTAL)
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT))
    ap.add_argument("--seed", type=int, default=SCM_TRAIN_SEED)
    ap.add_argument("--manifest", default="")
    ap.add_argument("--preview", default="")
    ap.add_argument("--no-tracked", action="store_true", help="do not write tracked preview/manifest")
    a = ap.parse_args()
    total = int(a.total)
    real_n, scm_n = plan_counts(total)
    if total == DEFAULT_TOTAL:
        real_n, scm_n = real_variant_capacity(), DEFAULT_TOTAL - real_variant_capacity()
    if real_n + scm_n != total:
        raise SystemExit("plan mismatch %d + %d != %d" % (real_n, scm_n, total))
    print("[50k] plan: real CausalDAG events=%d, exact SCM worlds=%d, total=%d" % (real_n, scm_n, total))
    _, prov = load_events()
    real = build_real_traces(real_n)
    scm = scm_traces(scm_n, seed=a.seed, split="train")
    traces = real + scm
    files = write_dataset(traces, Path(a.out_dir))
    manifest = make_manifest(traces, files, prov, total, a.seed, {"real": real_n, "scm": scm_n})
    out_dir = Path(a.out_dir)
    manifest["files"]["manifest_sha256"] = sha256_text(canon({k: v for k, v in manifest.items() if k != "files"}) + canon(files))
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    if total == DEFAULT_TOTAL and not a.no_tracked:
        mpath = Path(a.manifest) if a.manifest else ROOT / "release" / "training" / "CAUSAL_50K_MANIFEST.json"
        mpath.parent.mkdir(parents=True, exist_ok=True)
        mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        ppath = Path(a.preview) if a.preview else ROOT / "release" / "training" / "CAUSAL_50K_PREVIEW.jsonl"
        ppath.write_text("".join(canon(t) + "\n" for t in preview_sample(traces, 24)), encoding="utf-8")
        print("[50k] tracked manifest ->", mpath.relative_to(ROOT), "| preview ->", ppath.relative_to(ROOT))
    print("[50k] wrote", total, "SFT +", total, "DPO ->", out_dir,
          "| sft %d B sha %s | dpo %d B sha %s" % (
              files["sft"]["bytes"], files["sft"]["sha256"][:16],
              files["dpo"]["bytes"], files["dpo"]["sha256"][:16]))
    print("[50k] sources:", manifest["sources"], "| variants:", manifest["variants_causal_dag_event"],
          "| scm templates:", manifest["templates_scm"], "| families:", manifest["families_scm"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
