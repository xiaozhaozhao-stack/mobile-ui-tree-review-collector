from __future__ import annotations

import csv
import hashlib
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .storage import append_csv_row, append_text_line
from .text_cleaning import clean_review_text, is_meaningful_review


@dataclass(slots=True)
class ADBCollectorConfig:
    adb_path: str = "adb"
    serial: str | None = None
    output_dir: Path = Path("output/adb")
    max_swipes: int = 80
    max_no_new_rounds: int = 10
    phone_xml_path: str = "/sdcard/window.xml"


def run_adb(config: ADBCollectorConfig, args: list[str], timeout: int = 20) -> subprocess.CompletedProcess[str]:
    command = [config.adb_path]
    if config.serial:
        command.extend(["-s", config.serial])
    command.extend(args)
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def get_devices(adb_path: str = "adb") -> list[str]:
    result = subprocess.run(
        [adb_path, "devices"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    devices = []
    for line in result.stdout.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def dump_ui_tree(config: ADBCollectorConfig) -> Path | None:
    config.output_dir.mkdir(parents=True, exist_ok=True)
    local_xml = config.output_dir / "screen_dump.xml"
    run_adb(config, ["shell", "uiautomator", "dump", config.phone_xml_path], timeout=15)
    run_adb(config, ["pull", config.phone_xml_path, str(local_xml)], timeout=20)
    if local_xml.exists() and local_xml.stat().st_size > 50:
        return local_xml
    return None


def parse_bounds(bounds: str) -> tuple[int, int, int, int] | None:
    nums = re.findall(r"\d+", bounds or "")
    if len(nums) != 4:
        return None
    return tuple(int(num) for num in nums)  # type: ignore[return-value]


def parse_text_nodes(xml_path: Path) -> list[dict[str, object]]:
    tree = ET.parse(xml_path)
    nodes: list[dict[str, object]] = []
    for node in tree.getroot().iter("node"):
        raw_text = node.attrib.get("text") or node.attrib.get("content-desc") or ""
        text = clean_review_text(raw_text)
        if not text:
            continue
        nodes.append(
            {
                "text": text,
                "bounds": parse_bounds(node.attrib.get("bounds", "")),
                "class": node.attrib.get("class", ""),
            }
        )
    return nodes


def page_hash(nodes: list[dict[str, object]]) -> str:
    joined = " ".join(str(node["text"]) for node in nodes)
    return hashlib.md5(joined.encode("utf-8")).hexdigest()


def swipe_up(config: ADBCollectorConfig) -> None:
    run_adb(config, ["shell", "input", "swipe", "540", "1800", "540", "760", "500"], timeout=15)
    time.sleep(1.2)


def collect_reviews_with_adb(config: ADBCollectorConfig) -> list[str]:
    comments_txt = config.output_dir / "comments.txt"
    comments_csv = config.output_dir / "comments.csv"
    collected: set[str] = set()
    previous_hash = ""
    no_new_rounds = 0

    for _ in range(config.max_swipes):
        xml_path = dump_ui_tree(config)
        if xml_path is None:
            no_new_rounds += 1
            swipe_up(config)
            continue

        nodes = parse_text_nodes(xml_path)
        current_hash = page_hash(nodes)
        page_new = 0

        for node in nodes:
            text = str(node["text"])
            if not is_meaningful_review(text):
                continue
            if text in collected:
                continue
            collected.add(text)
            append_text_line(comments_txt, text)
            append_csv_row(
                comments_csv,
                ["comment", "collected_at"],
                {"comment": text, "collected_at": datetime.now().isoformat(timespec="seconds")},
            )
            page_new += 1
            print(f"[saved {len(collected)}] {text[:60]}")

        if page_new == 0 or current_hash == previous_hash:
            no_new_rounds += 1
        else:
            no_new_rounds = 0
        if no_new_rounds >= config.max_no_new_rounds:
            break

        previous_hash = current_hash
        swipe_up(config)

    return list(collected)


def read_csv_comments(path: Path, column_candidates: list[str] | None = None) -> list[str]:
    column_candidates = column_candidates or ["comment", "评论", "评价内容", "评论内容", "评价正文"]
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as file:
        reader = csv.DictReader(file)
        comments = []
        for row in reader:
            for column in column_candidates:
                value = clean_review_text(row.get(column, ""))
                if value:
                    comments.append(value)
                    break
        return comments

