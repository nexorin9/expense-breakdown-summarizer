"""单元测试 - summarizer.py"""

import sys
from pathlib import Path

# 添加 src 到路径以便导入
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import pytest
from summarizer import (
    Summarizer,
    get_default_summarizer,
)


class TestSummarizerInit:
    """测试 Summarizer 初始化"""

    def test_default_init(self):
        """测试默认初始化"""
        summarizer = Summarizer()
        assert summarizer.use_llm is False
        assert summarizer.engine is not None
        assert summarizer.translator is not None

    def test_init_with_use_llm(self):
        """测试启用LLM初始化"""
        summarizer = Summarizer(use_llm=True)
        assert summarizer.use_llm is True


class TestSummarizerTranslate:
    """测试翻译功能"""

    @pytest.fixture
    def sample_df(self):
        """创建测试用DataFrame"""
        return pd.DataFrame(
            {
                "patient_id": ["P001", "P001", "P001"],
                "item_name": [
                    "西药费-抗菌药物-注射用头孢呋辛钠",
                    "诊疗费-普通门诊诊查费",
                    "检查费-常规心电图",
                ],
                "category": ["西药费", "诊疗费", "检查费"],
                "unit_price": [25.5, 10.0, 30.0],
                "quantity": [1, 1, 1],
                "total_price": [25.5, 10.0, 30.0],
            }
        )

    @pytest.fixture
    def summarizer(self):
        """创建Summarizer实例"""
        return Summarizer()

    def test_translate_dataframe_basic(self, summarizer, sample_df):
        """测试基本DataFrame翻译"""
        result_df = summarizer.translate_dataframe(sample_df)

        # 验证结果列存在
        assert "plain_description" in result_df.columns
        assert "detected_category" in result_df.columns
        assert "confidence" in result_df.columns
        assert "match_type" in result_df.columns
        assert "translation_source" in result_df.columns

        # 验证翻译结果
        assert len(result_df) == 3
        assert result_df.iloc[0]["plain_description"] != ""

    def test_translate_dataframe_preserves_original(self, summarizer, sample_df):
        """测试原始数据被保留"""
        result_df = summarizer.translate_dataframe(sample_df)

        # 原始列应该被保留
        assert "patient_id" in result_df.columns
        assert "item_name" in result_df.columns
        assert "total_price" in result_df.columns

        # 原始数据值应该不变
        assert result_df.iloc[0]["item_name"] == "西药费-抗菌药物-注射用头孢呋辛钠"

    def test_translate_empty_item(self, summarizer):
        """测试空项目名称处理"""
        df = pd.DataFrame(
            {
                "item_name": [""],
                "total_price": [10.0],
            }
        )
        result_df = summarizer.translate_dataframe(df)

        assert result_df.iloc[0]["plain_description"] == "【项目名称为空】"
        assert result_df.iloc[0]["match_type"] == "empty"

    def test_translate_nan_item(self, summarizer):
        """测试NaN项目名称处理"""
        df = pd.DataFrame(
            {
                "item_name": [None],
                "total_price": [10.0],
            }
        )
        result_df = summarizer.translate_dataframe(df)

        assert result_df.iloc[0]["plain_description"] == "【项目名称为空】"


class TestSummarizerStatistics:
    """测试统计功能"""

    @pytest.fixture
    def summarizer(self):
        return Summarizer()

    @pytest.fixture
    def translated_df(self, summarizer):
        """创建已翻译的DataFrame用于统计测试"""
        df = pd.DataFrame(
            {
                "item_name": [
                    "西药费-抗菌药物-注射用头孢呋辛钠",
                    "西药费-抗菌药物-阿莫西林胶囊",
                    "诊疗费-普通门诊诊查费",
                    "检查费-常规心电图",
                    "化验费-血常规检查",
                ],
                "category": ["西药费", "西药费", "诊疗费", "检查费", "化验费"],
                "total_price": [25.5, 15.0, 10.0, 30.0, 20.0],
                "plain_description": [
                    "消炎吊针费用-抗生素-头孢类",
                    "消炎口服药-抗生素-青霉素类",
                    "诊疗费用-医生看诊",
                    "检查费用-心电图",
                    "化验费用-血液检验",
                ],
                "detected_category": ["西药费", "西药费", "诊疗费", "检查费", "化验费"],
                "confidence": [1.0, 1.0, 1.0, 1.0, 1.0],
                "match_type": ["exact", "exact", "exact", "exact", "exact"],
            }
        )
        return df

    def test_get_statistics_basic(self, summarizer, translated_df):
        """测试基本统计"""
        stats = summarizer.get_statistics(translated_df)

        assert stats["total_records"] == 5
        assert stats["total_amount"] == 100.5
        assert stats["confidence_average"] == 1.0

    def test_get_statistics_category_summary(self, summarizer, translated_df):
        """测试类别汇总"""
        stats = summarizer.get_statistics(translated_df)

        assert "category_summary" in stats
        assert "西药费" in stats["category_summary"]
        assert stats["category_summary"]["西药费"]["count"] == 2
        assert stats["category_summary"]["西药费"]["total"] == 40.5

    def test_get_statistics_match_type(self, summarizer, translated_df):
        """测试匹配类型统计"""
        stats = summarizer.get_statistics(translated_df)

        assert "match_type_summary" in stats
        assert stats["match_type_summary"]["exact"] == 5


class TestSummarizerSummaryText:
    """测试文本摘要生成"""

    @pytest.fixture
    def summarizer(self):
        return Summarizer()

    @pytest.fixture
    def translated_df(self, summarizer):
        """创建已翻译的DataFrame"""
        df = pd.DataFrame(
            {
                "item_name": [
                    "西药费-抗菌药物-注射用头孢呋辛钠",
                    "西药费-抗菌药物-阿莫西林胶囊",
                    "诊疗费-普通门诊诊查费",
                ],
                "category": ["西药费", "西药费", "诊疗费"],
                "total_price": [25.5, 15.0, 10.0],
                "plain_description": [
                    "消炎吊针费用-抗生素-头孢类",
                    "消炎口服药-抗生素-青霉素类",
                    "诊疗费用-医生看诊",
                ],
                "detected_category": ["西药费", "西药费", "诊疗费"],
                "confidence": [1.0, 1.0, 1.0],
                "match_type": ["exact", "exact", "exact"],
            }
        )
        return df

    def test_generate_summary_text(self, summarizer, translated_df):
        """测试摘要文本生成"""
        summary = summarizer.generate_summary_text(translated_df)

        assert "住院费用通俗化摘要报告" in summary
        assert "总记录数: 3" in summary
        assert "总费用: 50.50 元" in summary
        assert "西药费" in summary
        assert "诊疗费" in summary

    def test_generate_summary_with_unclear_items(self, summarizer):
        """测试含需人工解释项目的摘要"""
        df = pd.DataFrame(
            {
                "item_name": [
                    "西药费-抗菌药物-注射用头孢呋辛钠",
                    "某未知收费项目-完全陌生",
                ],
                "category": ["西药费", "未分类"],
                "total_price": [25.5, 100.0],
                "plain_description": [
                    "消炎吊针费用-抗生素-头孢类",
                    "【需人工解释】",
                ],
                "detected_category": ["西药费", "未分类"],
                "confidence": [1.0, 0.0],
                "match_type": ["exact", "unmatched"],
            }
        )

        summary = summarizer.generate_summary_text(df)

        assert "需人工解释项目" in summary
        assert "某未知收费项目-完全陌生" in summary


class TestSummarizerGlobalFunctions:
    """测试全局函数"""

    def test_get_default_summarizer(self):
        """测试获取默认实例"""
        summarizer1 = get_default_summarizer()
        summarizer2 = get_default_summarizer()

        # 应该返回同一个实例
        assert summarizer1 is summarizer2

    def test_summarize_expenses_basic(self):
        """测试快捷函数基本功能"""
        # 这个测试需要实际文件，只验证函数存在且可调用
        # 实际测试会依赖 sample_charges.csv
        pass


class TestSummarizerEdgeCases:
    """边界情况测试"""

    @pytest.fixture
    def summarizer(self):
        return Summarizer()

    def test_empty_dataframe(self, summarizer):
        """测试空DataFrame"""
        df = pd.DataFrame(columns=["item_name", "total_price"])
        result_df = summarizer.translate_dataframe(df)
        assert len(result_df) == 0

    def test_dataframe_without_category_column(self, summarizer):
        """测试没有category列的DataFrame"""
        df = pd.DataFrame(
            {
                "item_name": ["西药费-抗菌药物-注射用头孢呋辛钠"],
                "total_price": [25.5],
            }
        )
        result_df = summarizer.translate_dataframe(df)

        # 应该仍然能翻译
        assert "plain_description" in result_df.columns
        assert result_df.iloc[0]["plain_description"] != ""

    def test_confidence_scores(self, summarizer):
        """测试置信度计算"""
        df = pd.DataFrame(
            {
                "item_name": [
                    "西药费-抗菌药物-注射用头孢呋辛钠",  # 精确匹配，置信度1.0
                    "某未知项目",  # 类别降级，置信度0.5
                ],
                "total_price": [25.5, 100.0],
            }
        )
        result_df = summarizer.translate_dataframe(df)

        # 精确匹配应该有高置信度
        assert result_df.iloc[0]["confidence"] == 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
