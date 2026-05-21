from __future__ import annotations

import html
import re
from collections.abc import Iterable


UI_BLACKLIST = {
    "进店",
    "客服",
    "加购物车",
    "立即购买",
    "图集",
    "成分",
    "全部",
    "综合",
    "最新",
    "有用",
    "回复",
    "被折叠评价",
    "此用户未填写评价内容",
    "展开",
    "收起",
    "商品评价",
    "全部评价",
    "官方正品",
    "正品保障",
    "售后无忧",
    "运费险",
}

COMMENT_PREFIX_RE = re.compile(
    r"(外观包装|口感味道|营养成分|性价比|整体评价|用户.*?追评|系统标签)[:：]"
)
INLINE_METADATA_RE = re.compile(r"\s*[|｜]?\s*浏览\s*\d+\s*$")

METADATA_PATTERNS = [
    re.compile(r"浏览\s*\d+"),
    re.compile(r"\d+\s*(天前|小时前|分钟前|个月前|年前)"),
    re.compile(r"(昨天|今天|刚刚)"),
    re.compile(r"^\+?\d+(\.\d+)?$"),
    re.compile(r"^\d+\s*(ml|mL|g|kg|盒|箱|瓶|包|袋)\b"),
    re.compile(r"^[¥￥]\s*\d+"),
    re.compile(r"(KB/s|MB/s)"),
]

SENSITIVE_REPLACEMENTS = [
    (re.compile(r"https?://\S+", re.IGNORECASE), "[LINK]"),
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE), "[EMAIL]"),
    (re.compile(r"\b1[3-9]\d{9}\b"), "[CONTACT]"),
    (re.compile(r"\b\d{6,}\b"), "[NUMBER]"),
]


def normalize_text(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[\u200b\u200c\u200d\ufeff\xa0\u3000\r\n\t]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def sanitize_text(text: str) -> str:
    text = normalize_text(text)
    for pattern, replacement in SENSITIVE_REPLACEMENTS:
        text = pattern.sub(replacement, text)
    text = re.sub(r"[\w.-]*\*{2,}[\w.-]*", "[MASKED_USER]", text)
    return normalize_text(text)


def strip_review_prefix(text: str) -> str:
    text = COMMENT_PREFIX_RE.sub("", text)
    text = INLINE_METADATA_RE.sub("", text)
    return normalize_text(text)


def is_metadata(text: str) -> bool:
    text = normalize_text(text)
    for pattern in METADATA_PATTERNS:
        if pattern.fullmatch(text):
            return True
        if len(text) <= 24 and pattern.search(text):
            return True
    return False


def is_meaningful_review(text: str, min_chars: int = 4) -> bool:
    text = normalize_text(text)
    if not text:
        return False
    if text in UI_BLACKLIST:
        return False
    if any(item in text for item in UI_BLACKLIST) and len(text) <= 8:
        return False
    if is_metadata(text):
        return False
    if re.fullmatch(r"[\W_]+", text):
        return False
    if re.fullmatch(r"[A-Za-z0-9_]+", text):
        return False
    if len(text) < min_chars and not re.search(r"[好香甜酸浓淡鲜滑]", text):
        return False
    if re.search(r"(箱】|发货|盒/|已售|去抢购|店铺销量|购物车)", text):
        return False
    return re.search(r"[\u4e00-\u9fffA-Za-z]", text) is not None


def clean_review_text(text: str) -> str:
    text = strip_review_prefix(text)
    text = sanitize_text(text)
    return text


def dedupe_preserve_order(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        cleaned = clean_review_text(item)
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        result.append(cleaned)
    return result


def filter_comments(items: Iterable[str], min_chars: int = 4) -> list[str]:
    cleaned = []
    for item in items:
        text = clean_review_text(item)
        if is_meaningful_review(text, min_chars=min_chars):
            cleaned.append(text)
    return dedupe_preserve_order(cleaned)
