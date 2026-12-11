from moderation.detector import inspect_text


def test_normal_greetings_are_allowed():
    for text in ("hi", "hello", "hey", "good morning"):
        assert inspect_text(text).flagged is False


def test_explicit_promotional_text_is_flagged_and_muted():
    result = inspect_text("Join my channel")
    assert result.flagged is True
    assert result.should_mute is True


def test_ambiguous_profile_request_is_review_only():
    result = inspect_text("Check my profile")
    assert result.flagged is True
    assert result.should_mute is False


def test_hindi_promotional_text_is_detected():
    result = inspect_text("मेरे चैनल में जुड़ो")
    assert result.flagged is True
    assert result.should_mute is True
