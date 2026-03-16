from app.services.nlp_service import NLPService


def test_normalize_text_removes_urls_and_collapses_spaces() -> None:
    service = NLPService()
    text = "Breaking news   visit https://example.com\nnow"
    assert service.normalize_text(text) == "Breaking news visit now"


def test_detect_language_returns_value_for_english_text() -> None:
    service = NLPService()
    language = service.detect_language("This is an official government announcement")
    assert language in {"en", "unknown"}


def test_sanitize_text_removes_control_chars() -> None:
    service = NLPService()
    text = "Hello\x00World\x07Test"
    assert service.sanitize_text(text) == "HelloWorldTest"


def test_sanitize_text_caps_length() -> None:
    service = NLPService()
    long_text = "a" * 6000
    result = service.sanitize_text(long_text)
    assert len(result) == 5000


def test_clean_combines_sanitize_and_normalize() -> None:
    service = NLPService()
    text = "Breaking\x00 news   visit https://example.com\nnow"
    result = service.clean(text)
    assert result == "Breaking news visit now"
