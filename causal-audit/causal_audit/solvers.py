"""Solvers that learn from a restricted view of each item. Only numpy is needed.

An item has a list of options and the index of the right one. A view turns (item, option index)
into tokens, so a solver knows nothing about the item that its view leaves out. If every item has
the same options (yes/no), the tokens of the question are crossed with the option, because
otherwise they would cancel out in the comparison.
"""
from __future__ import annotations

import collections
import zlib

import numpy as np

BUCKETS = 1 << 16


def fixed_options(items):
    first = items[0]["choices"]
    return first if all(it["choices"] == first for it in items) else None


def option_tokens(items, view):
    """[[tokens of option 0, tokens of option 1, ...] for each item]."""
    fixed = fixed_options(items)
    out = []
    for it in items:
        rows = []
        for k in range(len(it["choices"])):
            tokens = [str(t) for t in view(it, k)]
            rows.append(["%s|%s" % (it["choices"][k], t) for t in tokens] + [str(it["choices"][k])] if fixed else tokens)
        out.append(rows)
    return out


class Table:
    """How often an option with exactly these tokens was right. Unseen: fall back to fewer tokens."""

    def fit(self, tokens, answers, seed=0):
        self.right, self.seen = collections.Counter(), collections.Counter()
        for rows, a in zip(tokens, answers):
            for k, row in enumerate(rows):
                for key in self._keys(row):
                    self.seen[key] += 1
                    self.right[key] += k == a
        return self

    @staticmethod
    def _keys(row):
        return [tuple(row[:n]) for n in range(len(row), -1, -1)]

    def scores(self, tokens):
        out = []
        for rows in tokens:
            s = []
            for row in rows:
                key = next((key for key in self._keys(row) if self.seen[key]), ())
                s.append((self.right[key] + 0.5) / (self.seen[key] + 1.0))
            out.append(np.array(s))
        return out


class Hashed:
    """Logistic model over hashed tokens; with `hidden`, a small neural network."""

    def __init__(self, hidden=0, epochs=12, lr=0.02, l2=1e-6, steps=60):
        self.hidden, self.epochs, self.lr, self.l2, self.steps = hidden, epochs, lr, l2, steps  # steps per epoch

    @staticmethod
    def _encode(tokens):
        ids, row, item = [], [], []
        r = 0
        for i, rows in enumerate(tokens):
            for toks in rows:
                h = {zlib.crc32(t.encode()) % BUCKETS for t in toks}
                ids.extend(h)
                row.extend([r] * len(h))
                item.append(i)
                r += 1
        return np.array(ids, np.int64), np.array(row, np.int64), np.array(item, np.int64)

    def _forward(self, ids, row, n):
        size = np.maximum(np.bincount(row, minlength=n), 1) ** 0.5
        w = (1 / size)[row]
        if not self.hidden:
            return np.bincount(row, self.E[ids, 0] * w, minlength=n), w, None
        x = np.zeros((n, self.hidden))
        np.add.at(x, row, self.E[ids] * w[:, None])
        h = np.tanh(x + self.b)
        return h @ self.v, w, h

    def fit(self, tokens, answers, seed=0):
        rng = np.random.default_rng(seed)
        dim = self.hidden or 1
        self.E = rng.normal(0, 0.1, (BUCKETS, dim)) if self.hidden else np.zeros((BUCKETS, 1))
        self.b, self.v = np.zeros(dim), rng.normal(0, 0.3, dim)
        params = [self.E, self.b, self.v]
        m, s = [np.zeros_like(p) for p in params], [np.zeros_like(p) for p in params]
        packs = [self._encode([t]) for t in tokens]
        step, batch = 0, max(16, len(tokens) // self.steps)
        for _ in range(self.epochs):
            order = rng.permutation(len(tokens))
            for lo in range(0, len(order), batch):
                part = order[lo:lo + batch]
                ids, row, item, right, n = [], [], [], [], 0
                for j, i in enumerate(part):
                    a, b, c = packs[i]
                    ids.append(a), row.append(b + n), item.append(np.full(len(c), j))
                    right.append(n + answers[i])
                    n += len(c)
                ids, row, item, right = map(np.concatenate, (ids, row, item, [right]))
                z, w, h = self._forward(ids, row, n)
                top = np.full(len(part), -np.inf)
                np.maximum.at(top, item, z)
                e = np.exp(z - top[item])
                g = e / np.bincount(item, e)[item]
                g[right] -= 1
                g /= len(part)
                if self.hidden:
                    back = (g[:, None] * self.v) * (1 - h * h)
                    grads = [back[row] * w[:, None], back.sum(0), h.T @ g]
                else:
                    grads = [(g[row] * w)[:, None], np.zeros(1), np.zeros(1)]
                step += 1
                touched, inv = np.unique(ids, return_inverse=True)
                ge = np.zeros((len(touched), dim))
                np.add.at(ge, inv, grads[0])
                ge += self.l2 * self.E[touched]
                rate = self.lr * (1 - 0.999 ** step) ** 0.5 / (1 - 0.9 ** step)
                m[0][touched] = 0.9 * m[0][touched] + 0.1 * ge
                s[0][touched] = 0.999 * s[0][touched] + 0.001 * ge * ge
                self.E[touched] -= rate * m[0][touched] / (s[0][touched] ** 0.5 + 1e-8)
                for q in (1, 2) if self.hidden else ():
                    m[q] = 0.9 * m[q] + 0.1 * grads[q]
                    s[q] = 0.999 * s[q] + 0.001 * grads[q] ** 2
                    params[q] -= rate * m[q] / (s[q] ** 0.5 + 1e-8)
        return self

    def scores(self, tokens):
        out = []
        for lo in range(0, len(tokens), 2048):
            part = tokens[lo:lo + 2048]
            ids, row, item = self._encode(part)
            z = self._forward(ids, row, len(item))[0]
            out.extend(np.split(z, np.cumsum([len(r) for r in part])[:-1]))
        return out


SOLVERS = {"table": Table, "linear": Hashed, "neural": lambda: Hashed(hidden=32, epochs=20, lr=0.01)}


def predict(scores, seed=0):
    """Index of the best option; ties are broken at random, never by position."""
    rng = np.random.default_rng(seed)
    return np.array([rng.choice(np.flatnonzero(s >= s.max() - 1e-12)) for s in scores])
