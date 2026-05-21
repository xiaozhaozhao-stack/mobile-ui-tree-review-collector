from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def safe_filename(name: str, fallback: str = "reviews") -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", name).strip(" ._")
    return cleaned or fallback


def append_text_line(path: Path, text: str) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8", newline="\n") as file:
        file.write(text.replace("\n", " ") + "\n")


def write_text_lines(path: Path, lines: list[str]) -> None:
    ensure_parent(path)
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for line in lines:
            file.write(line.replace("\n", " ") + "\n")


def append_csv_row(path: Path, fieldnames: list[str], row: dict[str, Any]) -> None:
    ensure_parent(path)
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def write_csv_rows(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    ensure_parent(path)
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

