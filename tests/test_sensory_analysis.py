from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mobile_ui_tree_review_collector.sensory_analysis import analyze_comments


class SensoryAnalysisTests(unittest.TestCase):
    def test_analyze_comments_scores_known_terms(self) -> None:
        rows = analyze_comments(["日期新鲜，奶香自然，口感顺滑，味道浓郁"])
        self.assertEqual(len(rows), 1)
        self.assertGreater(float(rows[0]["total_sensory_score"]), 0)
        self.assertTrue(rows[0]["matched_sensory_terms"])


if __name__ == "__main__":
    unittest.main()

