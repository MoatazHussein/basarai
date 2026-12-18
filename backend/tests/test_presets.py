from datetime import datetime, timezone

from app.services.presets import (
    MODEL_FOR_PROVIDER,
    PLATFORM_PRESETS,
    PRESET_TO_ASPECT_RATIO,
    build_download_filename,
    sanitize_brand_name,
)


def test_presets_has_exactly_13_entries():
    assert len(PLATFORM_PRESETS) == 13


def test_presets_dimensions_within_db_bounds():
    for key, (w, h, _label) in PLATFORM_PRESETS.items():
        assert 256 <= w <= 4096, f"{key} width out of range"
        assert 256 <= h <= 4096, f"{key} height out of range"


def test_every_preset_has_an_aspect_ratio():
    assert set(PLATFORM_PRESETS.keys()) == set(PRESET_TO_ASPECT_RATIO.keys())


def test_aspect_ratios_are_from_supported_set():
    supported = {"1:1", "9:16", "16:9"}
    for ratio in PRESET_TO_ASPECT_RATIO.values():
        assert ratio in supported


def test_model_for_provider():
    assert MODEL_FOR_PROVIDER == {
        "openai": "gpt-image-2",
        "gemini": "gemini-3-pro-image-preview",
    }


def test_sanitize_brand_name_simple():
    assert sanitize_brand_name("My Brand!") == "my-brand"


def test_sanitize_brand_name_keeps_non_latin_letters():
    assert sanitize_brand_name("日本語") == "日本語"


def test_sanitize_brand_name_keeps_arabic_letters():
    assert sanitize_brand_name("بصر") == "بصر"


def test_sanitize_brand_name_arabic_words_joined_with_hyphen():
    assert sanitize_brand_name("مقهى  الصباح!") == "مقهى-الصباح"


def test_sanitize_brand_name_mixed_arabic_and_latin():
    assert sanitize_brand_name("Basar بصر") == "basar-بصر"


def test_sanitize_brand_name_keeps_arabic_diacritics_inside_word():
    # Harakat are combining marks, not letters: they must not split the word.
    assert sanitize_brand_name("بَصَر") == "بَصَر"


def test_sanitize_brand_name_keeps_arabic_indic_digits():
    assert sanitize_brand_name("متجر ٣٦٥") == "متجر-٣٦٥"


def test_sanitize_brand_name_arabic_strips_path_and_bidi_characters():
    # "/" and "\" must never reach a filename; RLM/RLO bidi controls are dropped too.
    assert sanitize_brand_name("\u200fبصر/../\\استوديو\u202e") == "بصر-استوديو"


def test_sanitize_brand_name_arabic_truncation_at_40():
    result = sanitize_brand_name("استوديو " * 10)
    assert len(result) <= 40
    assert not result.endswith("-")
    assert result.startswith("استوديو-استوديو")


def test_sanitize_brand_name_only_punctuation_fallback():
    assert sanitize_brand_name("!!!---...") == "brand"


def test_sanitize_brand_name_truncation_at_40():
    raw = "A very long brand name with many many many words to test truncation"
    result = sanitize_brand_name(raw)
    assert len(result) <= 40
    assert not result.endswith("-")


def test_sanitize_brand_name_collapses_hyphens():
    assert sanitize_brand_name("foo  !! bar") == "foo-bar"


def test_build_download_filename_example_from_spec():
    dt = datetime(2026, 4, 11, 14, 30, 52, tzinfo=timezone.utc)
    result = build_download_filename("My Brand!", "instagram_post", dt)
    assert result == "my-brand-instagram_post-20260411-143052.png"


def test_build_download_filename_converts_to_utc():
    from datetime import timedelta, timezone as tz
    eastern = tz(timedelta(hours=-4))
    dt = datetime(2026, 4, 11, 10, 30, 52, tzinfo=eastern)
    result = build_download_filename("My Brand!", "instagram_post", dt)
    assert result == "my-brand-instagram_post-20260411-143052.png"


def test_build_download_filename_arabic_brand_keeps_arabic():
    dt = datetime(2026, 4, 11, 14, 30, 52, tzinfo=timezone.utc)
    result = build_download_filename("مقهى الصباح", "instagram_post", dt)
    assert result == "مقهى-الصباح-instagram_post-20260411-143052.png"
    assert not result.startswith("brand-")
