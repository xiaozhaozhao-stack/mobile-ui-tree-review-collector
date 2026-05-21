from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .storage import append_text_line
from .text_cleaning import clean_review_text, is_meaningful_review


@dataclass(slots=True)
class U2CollectorConfig:
    output_file: Path = Path("output/comments.txt")
    max_items: int = 200
    min_y_ratio: float = 0.08
    expand_text: str = "展开"
    sleep_seconds: float = 0.5
    max_no_new_rounds: int = 20
    gentle_swipe_duration: float = 0.08
    long_swipe_duration: float = 0.05


def connect_device(device_url: str | None = None) -> Any:
    try:
        import uiautomator2 as u2
    except ImportError as exc:
        raise RuntimeError("Please install uiautomator2 before collecting from a device.") from exc
    return u2.connect(device_url) if device_url else u2.connect()


def _top_bound(node: Any) -> int:
    bounds = getattr(node, "bounds", None)
    if isinstance(bounds, (list, tuple)) and len(bounds) >= 2:
        return int(bounds[1])
    if hasattr(bounds, "top"):
        return int(bounds.top)
    return 0


def _iter_text_nodes(device: Any) -> list[Any]:
    return device.xpath("//android.widget.TextView").all()


def _try_expand_visible_comment(device: Any, expand_text: str) -> None:
    try:
        target = device(text=expand_text)
        if target.exists:
            target.click()
            time.sleep(0.3)
    except Exception:
        return


def collect_current_review_page(device: Any, config: U2CollectorConfig) -> list[str]:
    screen_height = int(device.info.get("displayHeight") or 0)
    fringe_height = screen_height * config.min_y_ratio
    collected: set[str] = set()
    last_review = ""
    no_new_rounds = 0

    while len(collected) < config.max_items and no_new_rounds < config.max_no_new_rounds:
        _try_expand_visible_comment(device, config.expand_text)
        time.sleep(config.sleep_seconds)
        page_new = 0

        for node in _iter_text_nodes(device):
            if _top_bound(node) < fringe_height:
                continue

            raw = clean_review_text(getattr(node, "text", "") or "")
            if not raw or not is_meaningful_review(raw):
                continue

            if last_review:
                item = last_review
                last_review = ""
            else:
                item = raw

            if item not in collected:
                collected.add(item)
                append_text_line(config.output_file, item)
                page_new += 1
                print(f"[saved {len(collected)}] {item[:60]}")

        if page_new == 0:
            no_new_rounds += 1
            if no_new_rounds % 8 == 0:
                device.swipe(0.5, 0.9, 0.5, 0.1, config.long_swipe_duration)
            else:
                device.swipe(0.5, 0.8, 0.5, 0.3, config.gentle_swipe_duration)
        else:
            no_new_rounds = 0
            device.swipe(0.5, 0.85, 0.5, 0.2, config.gentle_swipe_duration)

    return list(collected)


def collect_with_uiautomator2(
    output_file: Path,
    max_items: int = 200,
    device_url: str | None = None,
) -> list[str]:
    device = connect_device(device_url)
    config = U2CollectorConfig(output_file=output_file, max_items=max_items)
    return collect_current_review_page(device, config)

