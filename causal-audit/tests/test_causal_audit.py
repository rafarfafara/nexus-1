"""The audit finds planted shortcuts, and finds none where there is none."""
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import causal_audit as ca  # noqa: E402

WORDS = "rain sun wind snow road train river stone bread music paper glass metal plant storm light".split()


def clean(n=600, seed=0):
    """The answer is the parity of two words: no single word or option says anything."""
    r = random.Random(seed)
    code = {w: i % 2 for i, w in enumerate(WORDS)}
    out = []
    for i in range(n):
        a, b = r.sample(WORDS, 2)
        out.append({"question": "Given %s and %s, which one?" % (a, b), "choices": ["no", "yes"], "answer": code[a] ^ code[b], "group": i})
    return out


class Audit(unittest.TestCase):
    def test_clean_benchmark_is_not_flagged_by_linear_views(self):
        rep = ca.audit(clean(), views={k: v for k, v in ca.STANDARD.items() if v[1] != "neural"})
        self.assertEqual(rep["flagged"], [])

    def test_neural_solver_learns_what_the_linear_one_cannot(self):
        items = clean(1500)
        view = ca.STANDARD["bag of words"][0]
        self.assertGreater(ca.run_solver(items, view, "neural").mean(), 0.9)
        self.assertLess(ca.run_solver(items, view, "linear").mean(), 0.6)

    def test_options_that_reveal_the_answer(self):
        r, items = random.Random(1), []
        for i in range(400):
            v = r.choice([-1, 1]) * r.randint(10, 90) / 100
            opts = [v, -v, v / 2, r.randint(10, 99) / 100 + 1]
            r.shuffle(opts)
            items.append({"question": "What is the effect?", "choices": ["%+.4f" % x for x in opts], "answer": opts.index(v)})
        rep = ca.audit(items)
        self.assertIn("options only", rep["flagged"])
        self.assertGreater(rep["solvers"]["options only"]["accuracy"], 0.9)
        self.assertNotIn("position only", rep["flagged"])

    def test_reversed_pairs_between_splits(self):
        r, train, test = random.Random(2), [], []
        for i in range(300):
            topic, a = "%s %s %d" % (*r.sample(WORDS, 2), i), r.randint(0, 1)
            for split, answer, form in ((train, a, "Does %s cause it?"), (test, 1 - a, "Is %s the cause?")):
                split.append({"question": form % topic, "choices": ["no", "yes"], "answer": answer})
        rep = ca.audit(test, train)
        self.assertGreater(rep["leaks"]["reverse the answer of the nearest training question"]["accuracy"], 0.95)
        self.assertEqual(rep["leaks"]["exact_duplicates"], 0)

    def test_groups_are_never_split(self):
        """Labels depend only on the group, so with whole groups held out nothing can be learned."""
        r, items = random.Random(3), []
        for g in range(60):
            a = r.randint(0, 1)
            items += [{"question": "story%d item %d" % (g, i), "choices": ["no", "yes"], "answer": a, "group": g} for i in range(10)]
        fold = ca.folds([it["group"] for it in items])
        self.assertTrue(all(len({f for f, it in zip(fold, items) if it["group"] == g}) == 1 for g in range(60)))
        rep = ca.audit(items, views={"bag": ca.STANDARD["bag of words"]})
        self.assertEqual(rep["flagged"], [])
        ok = [i % 2 == 0 for i in range(100)]
        wide, narrow = ca.interval([i < 50 for i in range(100)], [i // 10 for i in range(100)]), ca.interval(ok, range(100))
        self.assertGreater(wide[1] - wide[0], narrow[1] - narrow[0])

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "x.jsonl"
            path.write_text("".join(json.dumps({"q": it["question"], "label": ["no", "yes"][it["answer"]]}) + "\n" for it in clean(200)))
            run = lambda *a: subprocess.run([sys.executable, "-m", "causal_audit", str(path), *a], capture_output=True, text=True,
                                            cwd=Path(__file__).resolve().parent.parent)
            ok = run("--question", "q", "--answer", "label", "--json", str(Path(d) / "r.json"))
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads((Path(d) / "r.json").read_text())["n"], 200)
            self.assertIn("no column", run().stderr)
            self.assertEqual(run("--question", "q", "--answer", "label", "--fail-above", "0.1").returncode, 1)


if __name__ == "__main__":
    unittest.main()
