from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mobile_ui_tree_review_collector.text_cleaning import filter_comments, sanitize_text


class TextCleaningTests(unittest.TestCase):
    def test_sanitize_replaces_sensitive_patterns(self) -> None:
        text = sanitize_text("联系 13812345678，编号 123456789，网址 https://example.com")
        self.assertNotIn("13812345678", text)
        self.assertNotIn("123456789", text)
        self.assertNotIn("https://example.com", text)

    def test_filter_comments_removes_ui_noise(self) -> None:
        comments = filter_comments(["展开", "¥39.9", "日期新鲜，口感顺滑"])
        self.assertEqual(comments, ["日期新鲜，口感顺滑"])


if __name__ == "__main__":
    unittest.main()

