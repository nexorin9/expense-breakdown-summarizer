"""
测试 category_rules 模块
"""

import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mapping.category_rules import (
    extract_category_from_item_name,
    get_category_description,
    get_all_categories,
    is_category_match,
    get_fuzzy_category,
    CATEGORY_KEYWORDS,
)


class TestExtractCategory:
    """测试 extract_category_from_item_name 函数"""

    def test_西药费_抗菌药物(self):
        """测试西药费-抗菌药物类别"""
        item = "西药费-抗菌药物-注射用头孢呋辛钠"
        assert extract_category_from_item_name(item) == "西药费"

    def test_西药费_消化系统(self):
        """测试西药费-消化系统类别"""
        item = "西药费-消化系统-奥美拉唑肠溶胶囊"
        assert extract_category_from_item_name(item) == "西药费"

    def test_诊疗费_门诊(self):
        """测试诊疗费-普通门诊"""
        item = "诊疗费-普通门诊诊查费"
        assert extract_category_from_item_name(item) == "诊疗费"

    def test_诊疗费_副主任(self):
        """测试诊疗费-副主任医师"""
        item = "诊疗费-副主任医师诊查费"
        assert extract_category_from_item_name(item) == "诊疗费"

    def test_检查费_X线(self):
        """测试检查费-X线"""
        item = "检查费-数字化X线透视"
        assert extract_category_from_item_name(item) == "检查费"

    def test_检查费_心电图(self):
        """测试检查费-心电图"""
        item = "检查费-常规心电图"
        assert extract_category_from_item_name(item) == "检查费"

    def test_化验费_血常规(self):
        """测试化验费-血常规"""
        item = "化验费-血常规检查"
        assert extract_category_from_item_name(item) == "化验费"

    def test_化验费_肝功能(self):
        """测试化验费-肝功能"""
        item = "化验费-肝功能全套"
        assert extract_category_from_item_name(item) == "化验费"

    def test_化验费_肾功能(self):
        """测试化验费-肾功能"""
        item = "化验费-肾功能全套"
        assert extract_category_from_item_name(item) == "化验费"

    def test_手术费_局部麻醉(self):
        """测试手术费-局部麻醉"""
        item = "手术费-局部麻醉费"
        assert extract_category_from_item_name(item) == "手术费"

    def test_材料费_注射器(self):
        """测试材料费-注射器"""
        item = "材料费-一次性注射器"
        assert extract_category_from_item_name(item) == "材料费"

    def test_材料费_留置针(self):
        """测试材料费-静脉留置针"""
        item = "材料费-静脉留置针"
        assert extract_category_from_item_name(item) == "材料费"

    def test_护理费_一级(self):
        """测试护理费-一级"""
        item = "护理费-一级护理费"
        assert extract_category_from_item_name(item) == "护理费"

    def test_床位费_普通(self):
        """测试床位费-普通病房"""
        item = "床位费-普通病房床位费"
        assert extract_category_from_item_name(item) == "床位费"

    def test_床位费_空调(self):
        """测试床位费-空调"""
        item = "床位费-空调费"
        assert extract_category_from_item_name(item) == "床位费"

    def test_中医治疗费_针灸(self):
        """测试中医治疗费-针灸"""
        item = "中医治疗费-针灸费"
        assert extract_category_from_item_name(item) == "中医治疗费"

    def test_中医治疗费_推拿(self):
        """测试中医治疗费-推拿"""
        item = "中医治疗费-推拿费"
        assert extract_category_from_item_name(item) == "中医治疗费"

    def test_其他费用_病历(self):
        """测试其他费用-病历"""
        item = "其他费用-病历工本费"
        assert extract_category_from_item_name(item) == "其他费用"

    def test_其他费用_营养咨询(self):
        """测试其他费用-营养咨询"""
        item = "其他费用-营养咨询费"
        assert extract_category_from_item_name(item) == "其他费用"

    def test_empty_string(self):
        """测试空字符串"""
        assert extract_category_from_item_name("") is None

    def test_none(self):
        """测试 None"""
        assert extract_category_from_item_name(None) is None

    def test_未知项目(self):
        """测试无法识别的项目"""
        item = "某些奇怪的收费项目"
        result = extract_category_from_item_name(item)
        # 应该返回其他费用或None
        assert result in ["其他费用", None]


class TestGetCategoryDescription:
    """测试 get_category_description 函数"""

    def test_已知类别(self):
        """测试已知类别"""
        assert "化学药品" in get_category_description("西药费")
        assert "草药" in get_category_description("中药费")
        assert "看诊" in get_category_description("诊疗费")
        assert "影像" in get_category_description("检查费")
        assert "检验" in get_category_description("化验费")
        assert "手术" in get_category_description("手术费")
        assert "耗材" in get_category_description("材料费")
        assert "护理" in get_category_description("护理费")
        assert "病房" in get_category_description("床位费")
        assert "中医" in get_category_description("中医治疗费")
        assert "杂项" in get_category_description("其他费用")

    def test_未知类别(self):
        """测试未知类别"""
        assert "未知类别" in get_category_description("不存在的类别")


class TestGetAllCategories:
    """测试 get_all_categories 函数"""

    def test_返回列表(self):
        """测试返回的是列表"""
        categories = get_all_categories()
        assert isinstance(categories, list)

    def test_包含主要类别(self):
        """测试包含主要类别"""
        categories = get_all_categories()
        expected = [
            "西药费",
            "中药费",
            "诊疗费",
            "检查费",
            "化验费",
            "手术费",
            "材料费",
            "护理费",
            "床位费",
            "中医治疗费",
            "其他费用",
        ]
        for cat in expected:
            assert cat in categories

    def test_至少11个类别(self):
        """测试至少有11个类别"""
        categories = get_all_categories()
        assert len(categories) >= 11


class TestIsCategoryMatch:
    """测试 is_category_match 函数"""

    def test_匹配_西药费(self):
        """测试西药费匹配"""
        item = "西药费-抗菌药物-注射用头孢呋辛钠"
        assert is_category_match(item, "西药费") is True

    def test_不匹配_西药费(self):
        """测试非西药费项目"""
        item = "诊疗费-普通门诊诊查费"
        assert is_category_match(item, "西药费") is False

    def test_检查费_匹配(self):
        """测试检查费匹配"""
        item = "检查费-常规心电图"
        assert is_category_match(item, "检查费") is True


class TestGetFuzzyCategory:
    """测试 get_fuzzy_category 函数"""

    def test_已知类别返回(self):
        """测试已知类别返回"""
        item = "西药费-抗菌药物-注射用头孢呋辛钠"
        assert get_fuzzy_category(item) == "西药费"

    def test_未知类别返回其他费用(self):
        """测试未知类别返回其他费用"""
        item = "某些无法识别的收费项目"
        assert get_fuzzy_category(item) == "其他费用"

    def test_空字符串返回其他费用(self):
        """测试空字符串返回其他费用"""
        assert get_fuzzy_category("") == "其他费用"


class TestCategoryKeywords:
    """测试 CATEGORY_KEYWORDS 配置"""

    def test_西药费有关键词(self):
        """测试西药费有必要的关键词"""
        assert "西药" in CATEGORY_KEYWORDS["西药费"]
        assert "抗菌" in CATEGORY_KEYWORDS["西药费"]

    def test_所有类别非空(self):
        """测试所有类别都有关键词"""
        for category, keywords in CATEGORY_KEYWORDS.items():
            assert len(keywords) > 0, f"{category} 没有关键词"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
