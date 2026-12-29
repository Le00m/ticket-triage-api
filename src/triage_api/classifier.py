"""Rule-based ticket classifier.

Each area has weighted keywords. The area with the highest score wins; ties and
tickets with no matches fall back to ``unknown`` so a human triages them.
Priority is raised by impact words ("down", "all users") and lowered by
how-to questions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum


class Area(StrEnum):
    INFRA = "infra"
    BACKEND = "backend"
    FRONTEND = "frontend"
    DATA = "data"
    UNKNOWN = "unknown"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


AREA_KEYWORDS: dict[Area, dict[str, int]] = {
    Area.INFRA: {
        "pod": 3,
        "kubernetes": 3,
        "k8s": 3,
        "deploy": 2,
        "deployment": 2,
        "container": 2,
        "docker": 2,
        "crashloop": 3,
        "oom": 3,
        "memory": 1,
        "cpu": 1,
        "disk": 2,
        "dns": 2,
        "ssl": 2,
        "certificate": 1,
        "timeout": 1,
        "502": 3,
        "503": 3,
        "504": 3,
        "node": 1,
        "ingress": 3,
    },
    Area.BACKEND: {
        "api": 2,
        "500": 2,
        "exception": 2,
        "traceback": 3,
        "login": 2,
        "password": 1,
        "sso": 3,
        "oauth": 3,
        "email": 2,
        "enrollment": 2,
        "permission": 2,
        "celery": 3,
        "queue": 1,
        "webhook": 2,
        "migration": 2,
    },
    Area.FRONTEND: {
        "button": 2,
        "page": 1,
        "css": 3,
        "layout": 2,
        "browser": 2,
        "javascript": 3,
        "render": 2,
        "display": 1,
        "theme": 2,
        "logo": 2,
        "mobile": 1,
        "blank screen": 3,
        "ui": 2,
    },
    Area.DATA: {
        "report": 2,
        "export": 2,
        "csv": 3,
        "sql": 3,
        "query": 2,
        "dashboard": 2,
        "metrics": 2,
        "analytics": 3,
        "database": 2,
        "duplicate": 2,
        "grades": 1,
    },
}

CRITICAL_PHRASES = ("site down", "outage", "data loss", "security", "breach", "all users")
HIGH_PHRASES = ("down", "cannot login", "can't login", "urgent", "blocked", "production")
LOW_PHRASES = ("how do i", "how to", "question", "feature request", "would be nice")


@dataclass(frozen=True)
class Classification:
    area: Area
    priority: Priority
    confidence: float
    matched_keywords: list[str] = field(default_factory=list)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _contains(text: str, phrase: str) -> bool:
    return re.search(rf"(?<![\w']){re.escape(phrase)}(?![\w'])", text) is not None


def classify_priority(text: str) -> Priority:
    text = _normalize(text)
    if any(_contains(text, p) for p in CRITICAL_PHRASES):
        return Priority.CRITICAL
    if any(_contains(text, p) for p in HIGH_PHRASES):
        return Priority.HIGH
    if any(_contains(text, p) for p in LOW_PHRASES):
        return Priority.LOW
    return Priority.MEDIUM


def classify(title: str, description: str = "") -> Classification:
    text = _normalize(f"{title} {description}")
    scores: dict[Area, int] = {}
    matches: dict[Area, list[str]] = {}

    for area, keywords in AREA_KEYWORDS.items():
        for keyword, weight in keywords.items():
            if _contains(text, keyword):
                scores[area] = scores.get(area, 0) + weight
                matches.setdefault(area, []).append(keyword)

    priority = classify_priority(text)
    if not scores:
        return Classification(Area.UNKNOWN, priority, 0.0)

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_area, best_score = ranked[0]
    if len(ranked) > 1 and ranked[1][1] == best_score:
        tied = sorted(
            kw for area, _ in ranked if scores[area] == best_score for kw in matches[area]
        )
        return Classification(Area.UNKNOWN, priority, 0.0, tied)

    confidence = round(best_score / sum(scores.values()), 2)
    return Classification(best_area, priority, confidence, sorted(matches[best_area]))
