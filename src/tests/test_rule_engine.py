"""规则引擎单元测试"""

import pytest
from src.mapping.rule_engine import (
    RuleEngine,
    MatchResult,
    match_item,
    match_items,
)


@pytest.fixture
def engine():
    """创建规则引擎实例"""
    return RuleEngine()


class TestExactMatch:
    """精确匹配测试"""

    def test_exact_match_cefotaxime(self, engine):
        """测试精确匹配：注射用头孢呋辛钠"""
        result = engine.exact_match("西药费-抗菌药物-注射用头孢呋辛钠")
        assert result is not None
        assert result.matched is True
        assert result.plain == "消炎吊针费用-抗生素-头孢类（注射）"
        assert result.category == "西药费"
        assert result.match_type == "exact"
        assert result.confidence == 1.0

    def test_exact_match_amoxicillin(self, engine):
        """测试精确匹配：阿莫西林胶囊"""
        result = engine.exact_match("西药费-抗菌药物-阿莫西林胶囊")
        assert result is not None
        assert result.matched is True
        assert "抗生素" in result.plain

    def test_exact_match_nursing(self, engine):
        """测试精确匹配：护理费"""
        result = engine.exact_match("护理费-一级护理费")
        assert result is not None
        assert result.matched is True
        assert result.category == "护理费"

    def test_exact_match_not_found(self, engine):
        """测试精确匹配：未找到"""
        result = engine.exact_match("完全不匹配的收费项目名称xyz")
        assert result is None

    def test_exact_match_partial(self, engine):
        """测试精确匹配：部分匹配（应该匹配到更长的pattern）"""
        # 应该匹配到"西药费-抗菌药物-注射用头孢呋辛钠"而不是"西药费"
        result = engine.exact_match("西药费-抗菌药物-注射用头孢呋辛钠")
        assert result is not None
        assert "头孢" in result.plain


class TestFuzzyMatch:
    """模糊匹配测试"""

    def test_fuzzy_match_unknown_antibiotic(self, engine):
        """测试模糊匹配：未知抗生素"""
        result = engine.fuzzy_match("西药费-抗菌药物-某不知名抗生素")
        # 应当通过模糊匹配找到西药费类别
        assert result is not None
        assert result.matched is True
        assert result.category == "西药费"

    def test_fuzzy_match_with_score(self, engine):
        """测试模糊匹配得分"""
        result = engine.fuzzy_match("西药费-某类药物")
        assert result is not None
        assert result.match_type == "fuzzy"
        assert 0.0 < result.confidence <= 1.0

    def test_fuzzy_match_no_match(self, engine):
        """测试模糊匹配：无匹配（得分低于阈值）"""
        # 可能返回 None（得分低于阈值）或 category_fallback
        # 取决于关键词覆盖范围
        result = engine.fuzzy_match("这是一个完全随机的无效字符串123456")
        # 验证返回值要么是 None 要么是低置信度匹配
        assert result is None or result.confidence < 0.3


class TestMatch:
    """综合匹配测试"""

    def test_match_exact_first(self, engine):
        """测试综合匹配优先精确匹配"""
        result = engine.match("西药费-抗菌药物-注射用头孢呋辛钠")
        assert result.match_type == "exact"
        assert result.confidence == 1.0

    def test_match_fuzzy_fallback(self, engine):
        """测试模糊匹配降级"""
        result = engine.match("西药费-抗菌药物-某新抗生素")
        assert result.matched is True
        # 应该通过模糊匹配或类别降级匹配到
        assert result.category in ["西药费", "其他费用"]

    def test_match_category_fallback(self, engine):
        """测试类别降级"""
        # 注入一个确保只走类别降级的项目
        result = engine.match("未知类别费-某特殊项目", use_llm_fallback=True)
        assert result.matched is True
        assert result.confidence == 0.5
        assert result.match_type == "category_fallback"

    def test_match_unmatched(self, engine):
        """测试完全未匹配"""
        result = engine.match(
            "这是一个无法归类的随机字符串ABC123", use_llm_fallback=False
        )
        assert result.matched is False
        assert result.plain == "【需人工解释】"
        assert result.match_type == "unmatched"

    def test_match_empty_string(self, engine):
        """测试空字符串"""
        result = engine.match("")
        assert result.matched is False
        assert result.plain == "【需人工解释】"

    def test_match_whitespace_string(self, engine):
        """测试空白字符串"""
        result = engine.match("   ")
        assert result.matched is False


class TestBatchMatch:
    """批量匹配测试"""

    def test_match_batch(self, engine):
        """测试批量匹配"""
        items = [
            "西药费-抗菌药物-注射用头孢呋辛钠",
            "诊疗费-普通门诊诊查费",
            "检查费-常规心电图",
            "材料费-一次性注射器",
            "未知项目xyz",
        ]
        results = engine.match_batch(items)
        assert len(results) == len(items)
        assert all(isinstance(r, MatchResult) for r in results)

    def test_get_unmatched_items(self, engine):
        """测试获取未匹配项目"""
        items = [
            "西药费-抗菌药物-注射用头孢呋辛钠",
            "诊疗费-普通门诊诊查费",
            "未知项目xyz",
        ]
        unmatched = engine.get_unmatched_items(items)
        assert "未知项目xyz" in unmatched
        assert "西药费-抗菌药物-注射用头孢呋辛钠" not in unmatched

    def test_get_match_statistics(self, engine):
        """测试匹配统计"""
        items = [
            "西药费-抗菌药物-注射用头孢呋辛钠",
            "诊疗费-普通门诊诊查费",
            "检查费-常规心电图",
        ]
        stats = engine.get_match_statistics(items)
        assert stats["total"] == 3
        assert stats["exact_match"] >= 2  # 至少2个精确匹配
        assert stats["matched_rate"] > 0


class TestMatchResult:
    """MatchResult 对象测试"""

    def test_match_result_to_dict(self):
        """测试 MatchResult 序列化"""
        result = MatchResult(
            matched=True,
            plain="测试通俗说明",
            category="西药费",
            match_type="exact",
            confidence=1.0,
            needs_llm=False,
            original_item="原始项目名",
        )
        d = result.to_dict()
        assert d["matched"] is True
        assert d["plain"] == "测试通俗说明"
        assert d["category"] == "西药费"
        assert d["match_type"] == "exact"
        assert d["confidence"] == 1.0
        assert d["needs_llm"] is False
        assert d["original_item"] == "原始项目名"


class TestShortcutFunctions:
    """快捷函数测试"""

    def test_match_item_shortcut(self):
        """测试快捷函数 match_item"""
        result = match_item("西药费-抗菌药物-注射用头孢呋辛钠")
        assert result.matched is True
        assert result.match_type == "exact"

    def test_match_items_shortcut(self):
        """测试快捷函数 match_items"""
        items = [
            "西药费-抗菌药物-注射用头孢呋辛钠",
            "诊疗费-普通门诊诊查费",
        ]
        results = match_items(items)
        assert len(results) == 2
        assert all(isinstance(r, MatchResult) for r in results)


class TestCategoryFallback:
    """类别降级测试"""

    def test_category_fallback_western_medicine(self, engine):
        """测试西药类别降级"""
        result = engine.category_fallback("西药费-某类新药")
        assert result.matched is True
        assert result.category == "西药费"
        assert result.match_type == "category_fallback"
        assert result.confidence == 0.5
        assert result.needs_llm is True

    def test_category_fallback_surgery(self, engine):
        """测试手术类别降级"""
        result = engine.category_fallback("手术费-某新型手术")
        assert result.matched is True
        assert result.category == "手术费"

    def test_category_fallback_unknown(self, engine):
        """测试未知类别降级"""
        result = engine.category_fallback("未知类别费-测试项目")
        assert result.category == "其他费用"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
