from moderation.detector import extract_urls, inspect_text


def test_normal_greetings_are_allowed():
    for text in ("hi", "hello", "hey", "good morning"):
        assert inspect_text(text).flagged is False


def test_explicit_promotional_text_is_flagged_and_muted():
    result = inspect_text("Join my channel")
    assert result.flagged and result.should_mute
    assert result.category == "promotion"


def test_ambiguous_profile_request_is_review_only():
    result = inspect_text("Check my profile")
    assert result.flagged and not result.should_mute


def test_hindi_promotional_text_is_detected():
    result = inspect_text("मेरे चैनल में जुड़ो")
    assert result.flagged and result.should_mute


def test_telegram_link_is_review_only_not_auto_muted():
    result = inspect_text("Please see https://t.me/example")
    assert result.flagged and not result.should_mute
    assert result.category == "link_review"


def test_ordinary_url_is_not_automatically_spam():
    assert not inspect_text("Official docs: https://python.org").flagged


def test_zero_width_characters_are_normalized():
    result = inspect_text("Join my\u200b channel")
    assert result.flagged and result.should_mute


def test_extract_urls():
    assert extract_urls("visit https://example.com.") == ["https://example.com"]
