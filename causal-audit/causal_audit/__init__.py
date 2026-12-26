"""Audit a multiple-choice benchmark with solvers that see only part of each question."""
from .audit import audit, chance, folds, interval, leaks, markdown, run_solver, summary
from .solvers import SOLVERS, Hashed, Table
from .views import STANDARD, last_sentence, ngrams

__version__ = "0.1.0"
__all__ = ["audit", "chance", "folds", "interval", "leaks", "markdown", "run_solver", "summary",
           "SOLVERS", "Hashed", "Table", "STANDARD", "last_sentence", "ngrams"]
