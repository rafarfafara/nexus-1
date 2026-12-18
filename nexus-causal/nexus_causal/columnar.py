"""Prototipo columnar (CSV) para el hito 9. NO es Parquet.

Parquet requiere pyarrow, no instalado y sin espacio seguro en disco. Este módulo
demuestra la proyección del Causal DAG v1 a columnas y su round-trip exacto.
Esquema destino documentado en `spec/HITO9_FORMATO_COLUMNAR.md`.
"""
from __future__ import annotations

import csv
import json
import os
from typing import Iterable

COLUMNS = (
    "year", "type", "has_dag", "event_id", "parent_event_ids", "equation", "weights",
    "rng_branch", "factors", "emerged", "description", "data",
)


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def to_columns(events: Iterable[dict]) -> dict[str, list]:
    cols = {c: [] for c in COLUMNS}
    for e in events:
        cols["year"].append(e.get("year"))
        cols["type"].append(e.get("type"))
        has_dag = "event_id" in e
        cols["has_dag"].append(has_dag)
        cols["event_id"].append(e.get("event_id", ""))
        cols["parent_event_ids"].append(_j(e.get("parent_event_ids", [])))
        cols["equation"].append(e.get("equation", ""))
        cols["weights"].append(_j(e.get("weights", {})))
        cols["rng_branch"].append(e.get("rng_branch", ""))
        cols["factors"].append(_j(e.get("factors", {})))
        cols["emerged"].append(e.get("emerged", False))
        cols["description"].append(e.get("description", ""))
        cols["data"].append(_j(e.get("data", {})))
    return cols


def from_columns(cols: dict[str, list]) -> list[dict]:
    out = []
    n = len(cols["year"])
    for i in range(n):
        item = {
            "year": int(cols["year"][i]),
            "type": cols["type"][i],
            "description": cols["description"][i],
            "data": json.loads(cols["data"][i]),
        }
        has_dag = str(cols["has_dag"][i]) == "True" or cols["has_dag"][i] is True
        if has_dag:
            item.update({
                "event_id": cols["event_id"][i],
                "parent_event_ids": json.loads(cols["parent_event_ids"][i]),
                "equation": cols["equation"][i],
                "weights": json.loads(cols["weights"][i]),
                "rng_branch": cols["rng_branch"][i],
                "factors": json.loads(cols["factors"][i]),
                "emerged": cols["emerged"][i] == "True" or cols["emerged"][i] is True,
            })
        out.append(item)
    return out


def write_csv(cols: dict[str, list], path: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        n = len(cols["year"])
        for i in range(n):
            w.writerow({c: cols[c][i] for c in COLUMNS})


def read_csv(path: str) -> dict[str, list]:
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        cols = {c: [] for c in COLUMNS}
        for row in r:
            for c in COLUMNS:
                cols[c].append(row[c])
    return cols


def round_trip_ok(events: Iterable[dict]) -> bool:
    original = list(events)
    cols = to_columns(original)
    rebuilt = from_columns(cols)
    return [_j(e) for e in original] == [_j(e) for e in rebuilt]
