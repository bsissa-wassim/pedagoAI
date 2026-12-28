"""Small deterministic BM25 and reciprocal-rank fusion implementation."""

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Mapping
from typing import Any


def text_values(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(text_values(item) for item in value)
    if isinstance(value, dict):
        return " ".join(text_values(item) for key, item in value.items()
                        if key not in {"id", "source", "source_refs", "source_pages", "learning_stage", "provenance"})
    return ""


def tokenize(text: str) -> list[str]:
    text = "".join(character for character in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(character))
    words = re.findall(r"[^\W_]+", text.replace("ـ", ""), re.UNICODE)
    return [word[2:] if word.startswith("ال") and len(word) > 3 else word for word in words if len(word) > 1]


def bm25(query: str, documents: Mapping[str, str], *, k1: float = 1.2, b: float = 0.75) -> list[tuple[str, float]]:
    terms = set(tokenize(query))
    corpus = {identifier: Counter(tokenize(text)) for identifier, text in documents.items()}
    lengths = {identifier: sum(counts.values()) for identifier, counts in corpus.items()}
    average = sum(lengths.values()) / max(1, len(lengths))
    if not terms or not average:
        return []
    frequencies = {term: sum(term in counts for counts in corpus.values()) for term in terms}
    scores: list[tuple[str, float]] = []
    for identifier, counts in corpus.items():
        score = 0.0
        for term in terms:
            frequency = counts.get(term, 0)
            if frequency:
                inverse = math.log(1 + (len(corpus) - frequencies[term] + 0.5) / (frequencies[term] + 0.5))
                score += inverse * frequency * (k1 + 1) / (frequency + k1 * (1 - b + b * lengths[identifier] / average))
        if score:
            scores.append((identifier, score))
    return sorted(scores, key=lambda item: (-item[1], item[0]))


def reciprocal_rank_fusion(rankings: list[list[str]], *, k: int = 60) -> list[tuple[str, float]]:
    scores: Counter[str] = Counter()
    for ranking in rankings:
        for rank, identifier in enumerate(dict.fromkeys(ranking), start=1):
            scores[identifier] += 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))
