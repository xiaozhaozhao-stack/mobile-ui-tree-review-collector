from __future__ import annotations

import csv
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .storage import write_csv_rows
from .text_cleaning import clean_review_text, filter_comments

try:
    import jieba
except ImportError:  # pragma: no cover
    jieba = None  # type: ignore[assignment]


CATEGORY_LABELS = {
    "appearance": "外观",
    "aroma": "香气",
    "freshness_quality": "新鲜度/品质",
    "mouthfeel": "口感",
    "taste": "滋味",
}

DEFAULT_SENSORY_MAPPING = {
    "颜色": "appearance",
    "色泽": "appearance",
    "乳白": "appearance",
    "奶白": "appearance",
    "颗粒": "appearance",
    "奶皮": "appearance",
    "奶香": "aroma",
    "香味": "aroma",
    "清香": "aroma",
    "腥味": "aroma",
    "膻味": "aroma",
    "异味": "aroma",
    "怪味": "aroma",
    "臭味": "aroma",
    "新鲜": "freshness_quality",
    "不新鲜": "freshness_quality",
    "保质期": "freshness_quality",
    "日期": "freshness_quality",
    "过期": "freshness_quality",
    "临期": "freshness_quality",
    "变质": "freshness_quality",
    "结块": "freshness_quality",
    "沉淀": "freshness_quality",
    "分层": "freshness_quality",
    "凝固": "freshness_quality",
    "口感": "mouthfeel",
    "顺滑": "mouthfeel",
    "丝滑": "mouthfeel",
    "厚重": "mouthfeel",
    "浓稠": "mouthfeel",
    "清爽": "mouthfeel",
    "挂壁": "mouthfeel",
    "水感": "mouthfeel",
    "好喝": "taste",
    "难喝": "taste",
    "味道": "taste",
    "口味": "taste",
    "奶味": "taste",
    "香醇": "taste",
    "浓郁": "taste",
    "清淡": "taste",
    "甜": "taste",
    "甜味": "taste",
    "酸": "taste",
    "酸味": "taste",
    "回甘": "taste",
}

FIELDNAMES = [
    "comment_id",
    "comment",
    "term_count",
    "appearance_score",
    "aroma_score",
    "freshness_quality_score",
    "mouthfeel_score",
    "taste_score",
    "total_sensory_score",
    "top_dimension",
    "matched_sensory_terms",
]


def load_mapping_csv(path: Path | None) -> dict[str, str]:
    mapping = dict(DEFAULT_SENSORY_MAPPING)
    if path is None or not path.exists():
        return mapping
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            word = (row.get("word") or row.get("词") or "").strip()
            category = (row.get("category") or row.get("dimension") or row.get("维度") or "").strip()
            if word and category:
                mapping[word] = category
    return mapping


def add_jieba_words(mapping: dict[str, str]) -> None:
    if jieba is None:
        return
    for word, category in mapping.items():
        jieba.add_word(word, freq=200_000, tag=category)


def segment_text(text: str, mapping: dict[str, str]) -> list[str]:
    text = clean_review_text(text)
    if jieba is not None:
        return [part.strip() for part in jieba.lcut(text) if part.strip()]

    matched = []
    for word in sorted(mapping, key=len, reverse=True):
        if word in text:
            matched.extend([word] * text.count(word))
    if matched:
        return matched
    return re.findall(r"[\u4e00-\u9fffA-Za-z]+", text)


def compute_idf(documents: list[list[str]]) -> dict[str, float]:
    doc_count = len(documents) or 1
    doc_frequency: Counter[str] = Counter()
    for terms in documents:
        doc_frequency.update(set(terms))
    return {
        term: math.log((doc_count + 1) / (frequency + 1)) + 1
        for term, frequency in doc_frequency.items()
    }


def score_terms(terms: list[str], idf: dict[str, float], mapping: dict[str, str]) -> tuple[dict[str, float], list[str]]:
    term_counts = Counter(terms)
    total_terms = sum(term_counts.values()) or 1
    scores = {category: 0.0 for category in CATEGORY_LABELS}
    matched_terms = []

    for term, count in term_counts.items():
        category = mapping.get(term)
        if category not in scores:
            continue
        tf = count / total_terms
        weight = tf * idf.get(term, 0.0)
        scores[category] += weight
        matched_terms.append(f"{term}:{category}:{weight:.6f}")

    return scores, matched_terms


def analyze_comments(
    comments: list[str],
    dictionary_path: Path | None = None,
) -> list[dict[str, Any]]:
    mapping = load_mapping_csv(dictionary_path)
    add_jieba_words(mapping)
    cleaned_comments = filter_comments(comments, min_chars=2)
    documents = [segment_text(comment, mapping) for comment in cleaned_comments]
    idf = compute_idf(documents)
    rows: list[dict[str, Any]] = []

    for index, (comment, terms) in enumerate(zip(cleaned_comments, documents), start=1):
        scores, matched_terms = score_terms(terms, idf, mapping)
        total_score = sum(scores.values())
        top_dimension = max(scores, key=scores.get) if total_score > 0 else ""
        rows.append(
            {
                "comment_id": index,
                "comment": comment,
                "term_count": len(terms),
                "appearance_score": f"{scores['appearance']:.8f}",
                "aroma_score": f"{scores['aroma']:.8f}",
                "freshness_quality_score": f"{scores['freshness_quality']:.8f}",
                "mouthfeel_score": f"{scores['mouthfeel']:.8f}",
                "taste_score": f"{scores['taste']:.8f}",
                "total_sensory_score": f"{total_score:.8f}",
                "top_dimension": top_dimension,
                "matched_sensory_terms": "; ".join(matched_terms),
            }
        )
    return rows


def load_text_comments(path: Path) -> list[str]:
    with path.open("r", encoding="utf-8-sig", errors="replace") as file:
        return [line.strip() for line in file if line.strip()]


def write_scores(path: Path, rows: list[dict[str, Any]]) -> None:
    write_csv_rows(path, FIELDNAMES, rows)


def summarize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary: list[dict[str, Any]] = []
    for dimension in CATEGORY_LABELS:
        key = f"{dimension}_score"
        values = [float(row[key]) for row in rows]
        positive = [value for value in values if value > 0]
        summary.append(
            {
                "dimension": dimension,
                "label": CATEGORY_LABELS[dimension],
                "comment_count": len(positive),
                "average_score": f"{(sum(values) / len(values)) if values else 0:.8f}",
                "total_score": f"{sum(values):.8f}",
            }
        )
    return summary


def matched_terms_by_dimension(rows: list[dict[str, Any]]) -> dict[str, Counter[str]]:
    counters: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        for item in str(row.get("matched_sensory_terms", "")).split(";"):
            parts = item.strip().split(":")
            if len(parts) >= 3:
                word, category = parts[0], parts[1]
                counters[category][word] += 1
    return counters

