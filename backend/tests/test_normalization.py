from app.services.text_normalize import (
    compute_review_hash,
    is_valid_review_text,
    normalize_rating,
    normalize_source_name,
    normalize_whitespace,
)


def test_normalize_whitespace_collapses_and_trims():
    assert normalize_whitespace("  hello   world\n\t") == "hello world"


def test_normalize_source_name_aliases():
    assert normalize_source_name("Google Play") == "google_play"
    assert normalize_source_name("YouTube") == "youtube"


def test_normalize_rating_clamps_and_scales():
    assert normalize_rating("4") == 4
    assert normalize_rating(4.6) == 5
    assert normalize_rating(8, scale_max=10) == 4
    assert normalize_rating(None) is None
    assert normalize_rating("not-a-number") is None


def test_review_hash_stable_and_case_insensitive():
    a = compute_review_hash(source="reddit", source_id="1", text="This is Great!")
    b = compute_review_hash(source="reddit", source_id="2", text="this is great")
    assert a == b  # same normalized content, different source_id -> same identity hash


def test_is_valid_review_text():
    assert is_valid_review_text("ok text")
    assert not is_valid_review_text("")
    assert not is_valid_review_text("  ")
    assert not is_valid_review_text(None)