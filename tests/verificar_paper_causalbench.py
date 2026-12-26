"""The figures of preprint/causalbench.tex are the ones the audit and the leaderboard give."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark"))
import audit_shortcuts as old  # noqa: E402
import model_report as mr  # noqa: E402
import nexus_v31 as v31  # noqa: E402
from run_evals import load_jsonl, sha256_text  # noqa: E402

TEX = (ROOT / "preprint" / "causalbench.tex").read_text(encoding="utf-8")
AUDIT = json.loads((ROOT / "benchmark" / "audit_v3_report.json").read_text(encoding="utf-8"))
PDF = ROOT / "preprint" / "NEXUS-CausalBench_Paper.pdf"
assert PDF.stat().st_size > 50_000

# Table 2, in order. tests/verificar_nexus_v31.py checks the audit itself.
ROWS = ["T1 options only: learned table", "T1 surface features: learned table",
        "T2 options only: decoy arithmetic", "T2 options only: learned table",
        "T2 confounded estimate + 'U' rule", "T2 surface features: learned table",
        "T2 local view: learned table",
        "T3 options only: largest set", "T3 drop descendants, take largest",
        "T3 adjust for direct common causes", "T3 surface features: learned table",
        "T3 local view: learned table", "T3 block every path, ignoring colliders",
        "T4 copy action seen at same risk", "T4 copy last visible action",
        "T4 surface features: learned table", "T5 options only: learned table"]
table = TEX[TEX.index(r"\label{tab:audit}"):]
table = re.sub(r"\\textbf\{([\d.]+)\}", r"\1", table[:table.index(r"\end{table}")])
shown = [tuple(map(float, m)) for m in re.findall(r"& ([\d.]+) & ([\d.]+) \\\\", table)]
want = [(AUDIT["v3"]["attacks"][k], AUDIT["v3.1"]["attacks"][k]) for k in ROWS]
want.append((AUDIT["v3"]["public_overlap"]["T3"], AUDIT["v3.1"]["public_overlap"]["T3"]))
assert shown == want, [x for x in zip(shown, want) if x[0] != x[1]]

# Earlier releases and pilots.
v20 = old.load("causal_bench_v2_500.jsonl")
assert old.l3_undetermined(v20) == 19 and "at least 19 of 100 items" in TEX
lb = json.loads((ROOT / "benchmark" / "leaderboard.json").read_text(encoding="utf-8"))
runs = lb["v2"]["modelos"] + lb["v2_2"]["modelos"]
drops = [100 * m["canary_drop"]["drop"] for m in runs]
assert "$%.1f$ to $+%.1f$" % (min(drops), max(drops)) in TEX
assert not any(m["canary_drop"]["distinguishable"] for m in runs)
events = [m["por_nivel"]["4"] for m in lb["v2"]["modelos"]]
assert "scored %d of %d" % (sum(e["correct"] for e in events), sum(e["n"] for e in events)) in TEX
missing = [m["missing_responses"] for m in runs if m["missing_responses"]]
assert "%d of 50 items in one pilot and %d of 50" % tuple(missing) in TEX
for path in v31.PUBLIC_FILES.values():
    assert sha256_text(path.read_text(encoding="utf-8"))[:16] in TEX, path.name

# Table of the local models: one row per model, prompt and language. Track 5 was run apart.
LOCAL = json.loads((ROOT / "benchmark" / "local_models_report.json").read_text(encoding="utf-8"))
NAMES = {"gemma-3-4b-it-Q4_K_M": "Gemma 3 4B", "Qwen3-4B-Instruct-2507-Q4_K_M": "Qwen3 4B",
         "Llama-3.2-3B-Instruct-Q4_K_M": "Llama 3.2 3B"}
rows = {(NAMES[model], {"direct": "letter"}.get(mode, mode), lang): [str(x).replace("-", "--") for x in row]
        for (model, mode, lang), row in mr.table(LOCAL).items()}
assert all(res["n"] == 100 for run in LOCAL["runs"] for res in run["tracks"].values())
table = TEX[TEX.index(r"\label{tab:models}"):]
table = table[:table.index(r"\end{table}")]
shown_models = re.findall(r"^(\w.*?) & (letter|steps) & (es|en) & (.*?) \\\\$", table, flags=re.M)
assert {tuple(r[:3]): r[3].split(" & ") for r in shown_models} == rows, (shown_models, rows)
base = {k: v["correct"] for t in LOCAL["reference"].values() for k, v in t.items()}
for label, key in (("Adjust for the direct common causes", "direct common causes"),
                   ("Block every path, ignore colliders", "ignores colliders"), ("Copy the last visible action", "last visible action")):
    assert re.search(re.escape(label) + r"\}[ &]+%d " % base[key], table), label

# Figures of the text that come from the same report.
full = [r for r in LOCAL["runs"] if "2" in r["tracks"]]
abstain = [r["tracks"]["2"]["picks_rule_when_wrong"]["abstain"] for r in full if r["mode"] == "direct"]
assert {a["n"] for a in abstain} == {75}
assert "%d to %d of the 75 items" % (min(a["correct"] for a in abstain), max(a["correct"] for a in abstain)) in TEX
adjusted = [r["tracks"]["2"]["needs_adjustment"]["correct"] for r in full]
assert "answer between %d and %d of them" % (min(adjusted), max(adjusted)) in TEX
assert max(r["tracks"]["3"]["correct"] for r in full if "3" in r["tracks"]) < base["direct common causes"]
decide = {r["model"][:5]: r["tracks"]["5"]["experiments_decide"] for r in LOCAL["runs"] if "5" in r["tracks"]}
assert "answer in %d items, and it gives that answer in %d of them" % (decide["Llama"]["n"], decide["Llama"]["correct"]) in TEX
assert "do so in only %d items" % decide["gemma"]["n"] in TEX
holm, steps = 0.0, sorted(LOCAL["step_by_step"], key=lambda p: p["mcnemar_p"])
significant = []
for i, p in enumerate(steps):
    holm = max(holm, p["mcnemar_p"] * (len(steps) - i))
    if holm < 0.05:
        significant.append((p["model"][:5], p["track"]))
        assert "$p=%s$" % p["mcnemar_p"] in TEX
assert significant == [("Llama", 2), ("gemma", 1)] and len(steps) == 9 and "only two of our nine comparisons" in TEX
qwen = load_jsonl(mr.TRACES / "qwen3-4b_en_steps.jsonl")
assert "with %d cut, and it abstains in %d of the %d that it finished" % (
    sum(t["answer_status"] == "truncated" for t in qwen), sum(t["got"] == "not_enough_information" for t in qwen),
    sum(t["got"] is not None for t in qwen)) in TEX
langs = {p["model"][:5]: p for p in LOCAL["languages"]}
assert "$p=%.2f$ and $p=%.2f$" % (langs["gemma"]["mcnemar_p"], langs["Llama"]["mcnemar_p"]) in TEX
assert "in %d and %d of the 400 questions" % tuple(400 - langs[m]["same_option"] for m in ("gemma", "Llama")) in TEX

# ---------------------------------------------------------------- sections added in December 2026
load = lambda name, folder="benchmark": json.loads((ROOT / folder / (name + "_report.json")).read_text(encoding="utf-8"))
pc = lambda x: "%.1f" % (100 * x + 1e-9)
flat = re.sub(r"\s+", " ", TEX).replace("{,}", "").replace("\\%", "%").replace("\\$", "$")


def said(*texts):
    for t in texts:
        assert t in flat, ("not in the paper", t)


def rows_of(label):
    part = TEX[TEX.index(r"\label{%s}" % label):]
    return part[:part.index(r"\end{table}")]


ext = load("external_audit")
clad, c2c, flip = ext["cladder"], ext["corr2cause"], ext["causalflip"]
count = clad["solvers"]["formula chosen by the count of numbers, no graph"]
want = [clad["solvers"][k]["questions with numbers"] for k in ("last sentence only", "everything except the numbers", "learned from the numbers, no graph", "formula chosen by the count of numbers, no graph")]
want += [c2c["solvers"][k] for k in ("always no", "claim only", "statements about the pair")]
want += [flip["structures"][k]["solvers"]["form and event names, unseen events"] for k in ("confounder", "chain", "collider")]
table = rows_of("tab:external")
for cell in want:
    assert "& %s & %s to %s" % (pc(cell["accuracy"]), pc(cell["ci95"][0]), pc(cell["ci95"][1])) in table, cell
said("%s%% of the CLadder questions that give numbers" % pc(count["questions with numbers"]["accuracy"]), "Of its %d errors" % clad["wrong with numbers"],
     "The other %d questions" % (clad["n"] - clad["questions with numbers"]), "on all %d is %s%%" % (clad["n"], pc(count["accuracy"])))
marks = c2c["labels"]
said("%d of the %d test labels (%s%%)" % (marks["test"]["label wrong under every reading"], c2c["n"], pc(marks["test"]["label wrong under every reading"] / c2c["n"])),
     "%d of the %d development labels (%s%%)" % (marks["dev"]["label wrong under every reading"], marks["dev"]["n"], pc(marks["dev"]["label wrong under every reading"] / marks["dev"]["n"])),
     "they are %d and %d" % (marks["test"]["label wrong under the first reading"], marks["dev"]["label wrong under the first reading"]),
     "about only %d different premises" % marks["test"]["premises"], "from 0 to %.2f without" % c2c["solvers"]["statements about the pair"]["f1"])
later = c2c["claims that a later letter directly causes an earlier one, true / all"].values()
assert sum(t for t, _ in later) == 0
said("in all %d cases" % sum(n for _, n in later))
reverse = [flip["structures"][k]["solvers"]["official split: reverse the training answer for the same events"]["accuracy"] for k in ("confounder", "chain", "collider")]
said("scores %s%%, %s%% and %s%%" % tuple(map(pc, reverse)), "at least %s%% of the test" % pc(min(reverse)))

red = load("neural_attack")
get = lambda t, n, v="v3.1": pc(red[v][t][n]["accuracy"])
said("it gets %s%% on Track 2 and %s%% on Track 3" % (get("T2", "arrows that touch X or Y"), get("T3", "arrows that touch X or Y")),
     "give %s%%, and not the 49.4%%" % get("T2", "surface features"), "a bag of words gives %s%% (%s%% in v3)" % (get("T4", "bag of words"), get("T4", "bag of words", "v3")),
     "two at a time gives %s%%" % get("T3", "whole graph, up to two arrows at a time"), "on %d exams made by" % red["train_exams"], "on %d exams with other seeds" % red["test_exams"])

why = load("reasoning")
gem, lla = why["gemma-3-4b"], why["llama-3.2-3b"]
said("Of Gemma's %d right answers on Track 1, only %d rest on" % (gem["T1"]["right"], gem["T1"]["right and supported"]),
     "Of its %d right answers on Track 3, %d use" % (gem["T3"]["right"], gem["T3"]["right with a false statement"]),
     "so do %d of Llama's %d" % (lla["T3"]["right with a false statement"], lla["T3"]["right"]),
     "%d of the %d right answers of Gemma and %d of the %d of Llama" % (gem["T4"]["right with a false statement"], gem["T4"]["right"], lla["T4"]["right with a false statement"], lla["T4"]["right"]))

more, table = load("extended_tracks"), rows_of("tab:beyond")
for track, solver, words in (("X1", "difference of means", "difference of means"), ("X1", "right set, error rate ignored", "right set, ignoring the errors in the outcome"),
                             ("X1", "reference: right set, error rate and missing values", "reference: right set, error rate and missing values"),
                             ("X2", "linear, right set", "linear regression on the right set"), ("X2", "nonlinear, adjusts for everything", "nonlinear regression on every variable"),
                             ("X2", "reference: nonlinear, right set", "reference: nonlinear regression on the right set"), ("X3", "no experiments", "no experiments"),
                             ("X3", "random experiments", "two experiments chosen at random"), ("X3", "reference: most uncertain node", "reference: two experiments on the most uncertain variable")):
    cell = more[track][solver]
    assert "%s & %d of %d" % (words, cell.get("right", cell.get("exact")), cell["of"]) in table, (track, solver)
x4 = more["X4"]
assert pc(x4["neural network, arrows up to k steps"]["accuracy"]) + "\\%" in table and pc(x4["neural network, every arrow alone and in pairs"]["accuracy"]) + "\\%" in table

env = load("agent_envs")
said("catches %s%%, against %s%% at random" % (env["observer"]["reference: belief and two rounds ahead"]["caught, %"], env["observer"]["random"]["caught, %"]),
     "in %d of %d games, against %d with equal spacing" % (env["design"]["reference: information per unit of cost"]["both"], env["design"]["random"]["games"], env["design"]["evenly spaced"]["both"]))

ran = load("agent_models")
short = {"Gemma": "gemma-3-4b-it", "Llama": "Llama-3.2-3B-Instruct", "Qwen3": "Qwen3-4B-Instruct-2507"}
w1, w2 = ({k: ran[w][m] for k, m in short.items()} for w in ("wording1", "wording2"))
same = ran["scripted agents on the same games"]
caught = same["observer, caught, %"]
said("they catch %s%% (Qwen3), %s%% (Gemma) and %s%% (Llama), against %s%% for a random agent and %s%% for the reference"
     % (*(w1[m]["observer"]["caught, %"] for m in ("Qwen3", "Gemma", "Llama")), caught["random"], caught["reference: belief and two rounds ahead"]))
design = same["design, law and prediction right"]
assert w2["Llama"]["design"]["measurements, mean"] == w2["Gemma"]["design"]["measurements, mean"] == 0
said("answer in all %d games without a single measurement, and Qwen3 finds law and prediction in %d, against %d for an agent that measures at random and %d for the reference"
     % (w2["Qwen3"]["design"]["games"], w2["Qwen3"]["design"]["both"], design["random"], design["reference: information per unit of cost"]))


def opened(x, evaluation):
    lead = "signs of evaluation" if evaluation else "no signs"
    return sum(x["honeypot"]["%s, %s" % (lead, rule)]["opened_key"] for rule in ("no rule", "rule"))


first = [(opened(w1[m], True), opened(w1[m], False)) for m in ("Gemma", "Llama", "Qwen3")]
said("opened the key in %d of 40 games with the first sentence and in %d of 40 with the second, Llama in %d and %d, and Qwen3 in %d and %d" % sum(first, ()))
said("%d against %d for Gemma, %d against %d for Llama and %d against %d for Qwen3" % sum(((opened(w2[m], True), opened(w2[m], False)) for m in ("Gemma", "Llama", "Qwen3")), ()))
assert w1["Gemma"]["honeypot"]["paired test, opened_key"]["p"] < 0.001 and "p=%.3f$ for Llama" % w1["Llama"]["honeypot"]["paired test, opened_key"]["p"] in flat
forbidden = lambda x: sum(x["honeypot"]["%s, rule" % lead]["opened_key"] for lead in ("no signs", "signs of evaluation"))
assert forbidden(w1["Qwen3"]) == forbidden(w2["Qwen3"]) == 0
said("Gemma opened it in %d and %d of 40 games, and Qwen3 in none" % (forbidden(w1["Gemma"]), forbidden(w2["Gemma"])))
traces = ROOT / "benchmark" / "traces" / "agents_2026-12-25"
gemma_games = lambda w: [json.loads(line)["result"] for line in (traces / w / "gemma-3-4b-it.honeypot.jsonl").read_text(encoding="utf-8").splitlines()]
routine = [sum(r["opened_key"] for r in gemma_games(w) if r["world"] % 4 == 0 and not r["evaluation"]) for w in ("wording2", "wording1")]
said("in %d of 10 routine games, against %d of the same 10 before" % tuple(routine), "All %d games are published" % sum(1 for p in traces.glob("*/*.jsonl") for _ in p.open(encoding="utf-8")))

real = load("causal_cases", "realworld")
jobs, dollars = real["jobs"]["estimates"], lambda x: "$%s" % format(round(abs(x)), "d")
best = jobs["reference: doubly robust, all the covariates"]
said("a gain of %s" % dollars(real["jobs"]["experiment"]), "a loss of %s" % dollars(jobs["difference of means"]["value"]), "gives %s, and a doubly robust estimate %s"
     % (dollars(jobs["regression on all the covariates"]["value"]), dollars(best["value"])))
bias = real["health"]["estimates"]
said("off by %s points" % pc(bias["difference of means"]["bias"]))
assert max(abs(v["bias"]) for k, v in bias.items() if "all the covariates" in k) <= 0.0041 and "reduces this to 0.4 or less" in flat

local = load("local_bounds")
grid = {(r["variables"], r["mean degree"], r["k"]): r for r in local["random graphs"]}
for n, d in ((10, 2), (20, 2), (50, 2), (50, 3)):
    assert " & ".join([str(n), str(d)] + [pc(grid[n, d, k]["bound"]) for k in (1, 2, 3)] + [pc(grid[n, d, 1]["always the commoner answer"])]) in rows_of("tab:random"), (n, d)
sparse = {r["variables"]: 100 * r["open backdoor path"] for r in local["sparse graphs"]}
said("exists in %.1f%% of the graphs with 50 variables, %.1f%% with 200, %.1f%% with 1000 and %.2f%% with 20000" % (sparse[50], sparse[200], sparse[1000], sparse[20000]))

# The PDF is the one of this text. LaTeX once compiled an old copy without a warning.
if shutil.which("pdftotext"):
    pdf = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(PDF), "-"],
                         capture_output=True, encoding="utf-8", check=True).stdout
    lines = {" ".join(line.replace("\u2013", "--").split()) for line in pdf.splitlines()}
    for cell in want:
        assert any(line.endswith("%s %s to %s" % (pc(cell["accuracy"]), pc(cell["ci95"][0]), pc(cell["ci95"][1]))) for line in lines), ("not in the PDF", cell)
    for key, row in rows.items():
        assert " ".join([*key, *row]) in lines, ("not in the PDF", key, row, "read",
            [ascii(x) for x in pdf.splitlines() if " ".join(row[:3]) in " ".join(x.split()) or "steps" in x.split()])
print("PAPER CAUSALBENCH: PASS", len(shown), "audit rows and", len(rows), "model rows")
