from app.services.enrich import classify


def test_negative_with_severity_and_theme():
    c = classify("This app is terrible and keeps crashing", 1)
    assert c.sentiment == "negative"
    assert c.score < 0
    assert c.severity == "high"
    assert c.theme == "reliability"


def test_positive():
    c = classify("I love it, great and helpful", 5)
    assert c.sentiment == "positive"
    assert c.score > 0
    assert c.severity is None


def test_negation_flips_polarity():
    assert classify("not good at all", None).sentiment == "negative"


def test_mixed():
    assert classify("Great features but constant crashes", 3).sentiment == "mixed"


def test_theme_office_integration():
    assert classify("The Outlook add-in fails to load recent emails", 2).theme == "office-integration"


def test_theme_performance():
    assert classify("Responses are noticeably slower during peak hours", 2).theme == "performance"


def test_unknown_text_is_neutral_without_theme():
    c = classify("hmm", None)
    assert c.sentiment == "neutral"
    assert c.theme is None