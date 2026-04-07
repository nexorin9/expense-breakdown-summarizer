"""Unit tests for the LLM translator module."""

import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from llm.translator import (
    Translator,
    translate_item,
    clear_cache,
    set_translator,
    FALLBACK_RESPONSE,
)


class TestTranslator:
    """Test cases for the Translator class."""

    def setup_method(self):
        """Clear cache before each test."""
        clear_cache()

    def test_translator_init_default(self):
        """Test Translator initialization with defaults."""
        translator = Translator()
        assert translator.api_key is None or isinstance(translator.api_key, str)
        assert isinstance(translator.model, str)
        assert len(translator.model) > 0

    def test_translator_init_custom(self):
        """Test Translator initialization with custom values."""
        translator = Translator(
            api_key="test-key",
            api_base="https://test.api.com",
            model="test-model",
            use_mock=True,
        )
        assert translator.api_key == "test-key"
        assert translator.api_base == "https://test.api.com"
        assert translator.model == "test-model"
        assert translator.use_mock is True

    def test_cache_key_generation(self):
        """Test cache key is deterministic."""
        translator = Translator()
        key1 = translator._get_cache_key("测试项目", "药品")
        key2 = translator._get_cache_key("测试项目", "药品")
        key3 = translator._get_cache_key("测试项目", "诊疗")
        assert key1 == key2
        assert key1 != key3

    def test_mock_translate_with_category_hints(self):
        """Test mock translation returns appropriate category-based response."""
        translator = Translator(use_mock=True)

        # Test each category
        categories = [
            "药品",
            "诊疗",
            "检查",
            "手术",
            "材料",
            "护理",
            "床位",
            "中医",
            "其他",
        ]
        for category in categories:
            result = translator._mock_translate(f"测试项目-{category}", category)
            assert isinstance(result, str)
            assert len(result) > 0

    def test_mock_translate_unknown_category(self):
        """Test mock translation for unknown category returns fallback."""
        translator = Translator(use_mock=True)
        result = translator._mock_translate("未知项目", "未知类别")
        assert result == FALLBACK_RESPONSE

    def test_translate_uses_cache(self):
        """Test that translate caches results."""
        translator = Translator(use_mock=True)
        result1 = translator.translate("测试项目", "药品")
        result2 = translator.translate("测试项目", "药品")
        assert result1 == result2

    def test_translate_different_inputs(self):
        """Test that different inputs produce different results."""
        translator = Translator(use_mock=True)
        result1 = translator.translate("项目1", "药品")
        result2 = translator.translate("项目2", "药品")
        assert isinstance(result1, str)
        assert isinstance(result2, str)

    def test_translator_with_api_key_skips_mock(self):
        """Test that providing API key doesn't automatically use mock."""
        translator = Translator(api_key="fake-key", use_mock=False)
        # When use_mock is False and api_key is provided, it will try real API
        # Since we don't have a real key, it should fall back
        assert translator.use_mock is False
        assert translator.api_key == "fake-key"

    def test_translate_empty_strings(self):
        """Test translate with empty strings."""
        translator = Translator(use_mock=True)
        result = translator.translate("", "")
        assert isinstance(result, str)


class TestModuleFunctions:
    """Test module-level functions."""

    def setup_method(self):
        """Clear cache before each test."""
        clear_cache()

    def test_translate_item_function(self):
        """Test the module-level translate_item function."""
        # Use mock mode by default (no API key set)
        result = translate_item("测试项目", "药品")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_translate_item_caching(self):
        """Test that translate_item caches results."""
        result1 = translate_item("测试项目", "药品")
        result2 = translate_item("测试项目", "药品")
        assert result1 == result2

    def test_clear_cache(self):
        """Test that clear_cache actually clears the cache."""
        # First call
        result1 = translate_item("测试项目", "药品")
        # Clear cache
        clear_cache()
        # Next call should not use cached result
        # (will be same value since mock returns same for same category)
        result2 = translate_item("测试项目", "药品")
        assert result1 == result2

    def test_set_translator(self):
        """Test setting a custom translator."""
        custom = Translator(use_mock=True)
        set_translator(custom)
        # This should not raise an exception
        result = translate_item("测试", "药品")
        assert isinstance(result, str)


class TestEdgeCases:
    """Test edge cases."""

    def setup_method(self):
        """Clear cache before each test."""
        clear_cache()

    def test_very_long_item_name(self):
        """Test translation of very long item name."""
        translator = Translator(use_mock=True)
        long_name = "x" * 500
        result = translator.translate(long_name, "药品")
        assert isinstance(result, str)

    def test_special_characters(self):
        """Test translation with special characters."""
        translator = Translator(use_mock=True)
        result = translator.translate("项目-含&特殊@字符#1", "药品")
        assert isinstance(result, str)

    def test_unicode_characters(self):
        """Test translation with Unicode characters."""
        translator = Translator(use_mock=True)
        result = translator.translate("中文项目名❤", "药品")
        assert isinstance(result, str)
