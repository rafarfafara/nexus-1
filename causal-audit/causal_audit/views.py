"""Views: what a solver is allowed to see. Each returns the tokens of one option of one item."""
from __future__ import annotations

import re

WORD = re.compile(r"[^\W\d_]+|\d+(?:\.\d+)?|[{}<>=+-]")
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?")


def ngrams(text, n=2):
    w = WORD.findall(text.lower())
    return [" ".join(w[i:i + k]) for k in range(1, n + 1) for i in range(len(w) - k + 1)]


def last_sentence(text):
    return re.split(r"(?<=[.?!:])\s+(?=\S)", text.strip())[-1]


def _number(text):
    try:
        return float(text.replace("%", ""))
    except ValueError:
        return None


def option_shape(item, k):
    """Cheap facts about one option among the others: position, size, order and arithmetic."""
    opts = [str(c) for c in item["choices"]]
    nums = [_number(c) for c in opts]
    out = ["longer than %d" % sum(len(opts[k]) > len(c) for c in opts)]
    if nums[k] is None:
        return ["not a number, among %d numbers" % sum(n is not None for n in nums)] + out
    others = [n for j, n in enumerate(nums) if j != k and n is not None]
    near = lambda a, b: abs(a - b) <= 0.0051 * max(1.0, abs(a), abs(b))
    out.insert(0, "generates %d others" % sum(near(o, -nums[k]) or near(o, nums[k] / 2) or near(o, 2 * nums[k]) for o in others))
    out.insert(1, "rank %d by size" % sum(abs(nums[k]) > abs(o) for o in others))
    return out


def options_only(item, k):
    return option_shape(item, k)


def options_text(item, k):
    return ["o:" + t for t in ngrams(str(item["choices"][k]))] + option_shape(item, k)


def position_only(item, k):
    return ["position %d" % k]


def _with_option(item, k, tokens):
    return ["q:" + t for t in tokens] + ["o:" + t for t in ngrams(str(item["choices"][k]))]


def last_sentence_only(item, k):
    return _with_option(item, k, ngrams(last_sentence(item["question"])))


def without_numbers(item, k):
    return _with_option(item, k, ngrams(NUMBER.sub("#", item["question"])))


def full_text(item, k):
    return _with_option(item, k, ngrams(item["question"]))


STANDARD = {"position only": (position_only, "table"), "options only": (options_only, "table"),
            "options as text": (options_text, "linear"), "last sentence only": (last_sentence_only, "linear"),
            "question without numbers": (without_numbers, "linear"), "bag of words": (full_text, "linear"),
            "bag of words, neural": (full_text, "neural")}
