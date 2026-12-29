import pytest

from triage_api.classifier import Area, Priority, classify, classify_priority


@pytest.mark.parametrize(
    ("title", "description", "area"),
    [
        ("Pod in CrashLoopBackOff", "The deployment keeps restarting after OOM", Area.INFRA),
        ("SSO login fails", "OAuth callback raises an exception with a traceback", Area.BACKEND),
        ("Logo is misaligned", "The CSS layout breaks in the mobile browser", Area.FRONTEND),
        ("Export to CSV is empty", "The SQL query behind the report returns nothing", Area.DATA),
    ],
)
def test_classifies_each_area(title: str, description: str, area: Area) -> None:
    result = classify(title, description)
    assert result.area == area
    assert result.confidence > 0.5
    assert result.matched_keywords


def test_no_keywords_is_unknown() -> None:
    result = classify("Hello", "Something is weird")
    assert result.area == Area.UNKNOWN
    assert result.confidence == 0.0


def test_tie_goes_to_a_human() -> None:
    result = classify("css sql")
    assert result.area == Area.UNKNOWN
    assert result.matched_keywords == ["css", "sql"]


def test_keywords_match_whole_words_only() -> None:
    # "uidance" contains "ui" and "nodes" contains "node", but neither is a whole word.
    assert classify("Guidance on nodes").area == Area.UNKNOWN


@pytest.mark.parametrize(
    ("text", "priority"),
    [
        ("Site down for all users", Priority.CRITICAL),
        ("Possible security issue", Priority.CRITICAL),
        ("Production is blocked", Priority.HIGH),
        ("I can't login", Priority.HIGH),
        ("How do I change my avatar?", Priority.LOW),
        ("The report has a wrong total", Priority.MEDIUM),
    ],
)
def test_priority(text: str, priority: Priority) -> None:
    assert classify_priority(text) == priority
