"""Regresion: el checkpoint se escribe atomico (sin archivos .tmp residuales)."""
import os
import pickle
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


class TestCheckpointAtomico(unittest.TestCase):
    def test_sim_runner_deja_checkpoint_cargable_y_sin_tmp(self):
        with tempfile.TemporaryDirectory() as td:
            ckpt = os.path.join(td, "ckpt.pkl")
            py = sys.executable
            if os.path.basename(py).startswith("python-core"):
                py = os.path.join(os.path.dirname(py), "python.exe")
            env = {**os.environ, "PYTHONIOENCODING": "utf-8",
                   "PYTHONPATH": os.path.join(ROOT, "..", "pylibs")}
            r = subprocess.run(
                [py, "scripts/sim_runner.py", "tests/config_memory_test.toml",
                 "--checkpoint", ckpt, "--budget", "1", "--stop-at", "1000000"],
                cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, errors="replace")
            self.assertEqual(r.returncode, 0, r.stdout[-500:])
            self.assertTrue(os.path.isfile(ckpt), "debe existir el checkpoint")
            self.assertFalse(os.path.exists(ckpt + ".tmp"), "no debe quedar el .tmp")
            with open(ckpt, "rb") as f:
                engine = pickle.load(f)
            self.assertGreaterEqual(engine.state.year, 0)


if __name__ == "__main__":
    unittest.main()
