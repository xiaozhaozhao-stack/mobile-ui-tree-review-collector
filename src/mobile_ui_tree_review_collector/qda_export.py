from __future__ import annotations

from pathlib import Path
from typing import Any

from .sensory_analysis import CATEGORY_LABELS, matched_terms_by_dimension, summarize_rows
from .storage import write_csv_rows


DIMENSION_FIELDNAMES = [
    "dimension",
    "label",
    "comment_count",
    "average_score",
    "total_score",
    "top_terms",
]


def build_dimension_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary = summarize_rows(rows)
    term_counters = matched_terms_by_dimension(rows)
    result = []
    for row in summary:
        dimension = row["dimension"]
        top_terms = "; ".join(
            f"{word}:{count}"
            for word, count in term_counters.get(dimension, {}).most_common(10)
        )
        result.append({**row, "top_terms": top_terms})
    return result


def write_dimension_summary(path: Path, rows: list[dict[str, Any]]) -> None:
    write_csv_rows(path, DIMENSION_FIELDNAMES, build_dimension_summary(rows))


def print_console_summary(rows: list[dict[str, Any]]) -> None:
    for row in build_dimension_summary(rows):
        label = CATEGORY_LABELS.get(row["dimension"], row["dimension"])
        print(
            f"{label}: count={row['comment_count']} "
            f"avg={row['average_score']} total={row['total_score']}"
        )

