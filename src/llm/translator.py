"""
LLM translation module for converting medical expense item names to plain Chinese.

Supports OpenAI/Claude compatible APIs via .env configuration.
Implements caching, fallback, and mock modes for robustness.
"""

import os
import hashlib
from functools import lru_cache
from typing import Optional, Dict

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Translation cache
_translation_cache: Dict[str, str] = {}

# Configuration
API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
API_BASE = os.getenv("OPENAI_API_BASE") or os.getenv("ANTHROPIC_API_BASE")
API_MODEL = os.getenv("OPENAI_MODEL") or os.getenv("ANTHROPIC_MODEL") or "gpt-3.5-turbo"
USE_MOCK = os.getenv("USE_MOCK_MODE", "false").lower() == "true"

# Fallback response when no API key is available
FALLBACK_RESPONSE = "【需人工解释】"


class Translator:
    """LLM translator with caching and fallback support."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: Optional[str] = None,
        use_mock: bool = False,
    ):
        """
        Initialize the translator.

        Args:
            api_key: API key for LLM service (reads from env if not provided)
            api_base: Base URL for API (reads from env if not provided)
            model: Model name to use (defaults to gpt-3.5-turbo)
            use_mock: If True, use mock mode without real API calls
        """
        self.api_key = api_key or API_KEY
        self.api_base = api_base or API_BASE
        self.model = model or API_MODEL
        self.use_mock = use_mock or USE_MOCK

    def _get_cache_key(self, item_name: str, category: str) -> str:
        """Generate a cache key for the translation request."""
        content = f"{item_name}|{category}"
        return hashlib.md5(content.encode()).hexdigest()

    def _translate_via_openai(self, item_name: str, category: str) -> str:
        """
        Translate using OpenAI-compatible API.

        Args:
            item_name: The medical expense item name
            category: The category of the item

        Returns:
            Plain Chinese translation
        """
        try:
            import openai

            client = openai.OpenAI(api_key=self.api_key, base_url=self.api_base)

            prompt = f"""你是一个医院费用清单翻译助手。请将以下医疗收费项目名称翻译为普通患者能理解的通俗中文说明。

收费项目：{item_name}
类别：{category}

要求：
- 用通俗易懂的语言解释该费用的含义
- 保持在15字以内
- 只输出翻译结果，不要其他内容

通俗说明："""

            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个医院费用清单翻译助手。"},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=50,
                temperature=0.3,
            )

            result = response.choices[0].message.content.strip()
            return result if result else FALLBACK_RESPONSE

        except Exception as e:
            print(f"OpenAI API call failed: {e}")
            return FALLBACK_RESPONSE

    def _translate_via_anthropic(self, item_name: str, category: str) -> str:
        """
        Translate using Anthropic Claude API.

        Args:
            item_name: The medical expense item name
            category: The category of the item

        Returns:
            Plain Chinese translation
        """
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=self.api_key)

            prompt = f"""你是一个医院费用清单翻译助手。请将以下医疗收费项目名称翻译为普通患者能理解的通俗中文说明。

收费项目：{item_name}
类别：{category}

要求：
- 用通俗易懂的语言解释该费用的含义
- 保持在15字以内
- 只输出翻译结果，不要其他内容

通俗说明："""

            response = client.messages.create(
                model=self.model,
                max_tokens=50,
                messages=[
                    {"role": "user", "content": prompt},
                ],
            )

            result = response.content[0].text.strip()
            return result if result else FALLBACK_RESPONSE

        except Exception as e:
            print(f"Anthropic API call failed: {e}")
            return FALLBACK_RESPONSE

    def translate(self, item_name: str, category: str) -> str:
        """
        Translate a medical expense item name to plain Chinese.

        Args:
            item_name: The medical expense item name
            category: The category of the item

        Returns:
            Plain Chinese translation, or fallback if translation fails
        """
        cache_key = self._get_cache_key(item_name, category)

        # Check cache first
        if cache_key in _translation_cache:
            return _translation_cache[cache_key]

        # Mock mode
        if self.use_mock or not self.api_key:
            result = self._mock_translate(item_name, category)
            _translation_cache[cache_key] = result
            return result

        # Determine which API to use based on available key
        if (
            "claude" in self.model.lower()
            or "anthropic" in (self.api_base or "").lower()
        ):
            result = self._translate_via_anthropic(item_name, category)
        else:
            result = self._translate_via_openai(item_name, category)

        # Cache the result
        _translation_cache[cache_key] = result
        return result

    def _mock_translate(self, item_name: str, category: str) -> str:
        """
        Provide a mock translation based on category heuristics.

        This is used when no API key is available or in mock mode.
        """
        category_hints = {
            "药品": "药品费用",
            "诊疗": "医生诊疗费用",
            "检查": "检查化验费用",
            "手术": "手术操作费用",
            "材料": "医用材料费用",
            "护理": "护理服务费用",
            "床位": "住院床位费用",
            "中医": "中医治疗费用",
            "其他": "其他医疗费用",
        }

        for cat_key, cat_desc in category_hints.items():
            if cat_key in category:
                return f"{cat_desc}相关"
        return FALLBACK_RESPONSE


# Global translator instance
_translator: Optional[Translator] = None


def get_translator() -> Translator:
    """Get or create the global translator instance."""
    global _translator
    if _translator is None:
        _translator = Translator()
    return _translator


@lru_cache(maxsize=1024)
def translate_item(item_name: str, category: str) -> str:
    """
    Translate a medical expense item name to plain Chinese.

    This is a convenience function that uses the global translator instance.

    Args:
        item_name: The medical expense item name
        category: The category of the item

    Returns:
        Plain Chinese translation
    """
    return get_translator().translate(item_name, category)


def clear_cache():
    """Clear the translation cache."""
    global _translation_cache
    _translation_cache = {}
    translate_item.cache_clear()


def set_translator(translator: Translator):
    """Set the global translator instance."""
    global _translator
    _translator = translator
