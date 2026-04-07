"""费用翻译主引擎模块

整合数据加载、规则映射、LLM翻译，
输出含原始列+通俗说明列的 DataFrame，
支持各类别金额统计汇总。

用法:
    from summarizer import ExpenseSummarizer

    summarizer = ExpenseSummarizer()
    result_df = summarizer.translate_file("data/sample_charges.csv")
    stats = summarizer.get_statistics(result_df)
"""

import pandas as pd
from typing import Optional

try:
    from .data.load_charges import load_charges
    from .mapping.rule_engine import RuleEngine, get_default_engine
    from .llm.translator import Translator, get_translator
except ImportError:
    # 直接执行时的导入
    from data.load_charges import load_charges
    from mapping.rule_engine import RuleEngine, get_default_engine
    from llm.translator import Translator, get_translator


class Summarizer:
    """费用翻译主引擎，整合规则映射和LLM翻译"""

    def __init__(
        self,
        engine: Optional[RuleEngine] = None,
        translator: Optional[Translator] = None,
        use_llm: bool = False,
    ):
        """
        初始化翻译引擎

        Args:
            engine: 规则引擎实例（默认使用全局实例）
            translator: LLM翻译器实例（默认使用全局实例）
            use_llm: 是否启用LLM翻译（默认关闭，使用规则匹配）
        """
        self.engine = engine or get_default_engine()
        self.translator = translator or get_translator()
        self.use_llm = use_llm

    def _translate_single_rule(self, item_name: str) -> tuple[str, str, float, str]:
        """
        使用规则引擎翻译单个项目

        Returns:
            (plain_text, category, confidence, match_type)
        """
        result = self.engine.match(item_name, use_llm_fallback=True)
        return (
            result.plain or "【需人工解释】",
            result.category or "未分类",
            result.confidence,
            result.match_type,
        )

    def _translate_single_llm(self, item_name: str, category: str) -> tuple[str, float]:
        """
        使用LLM翻译单个项目

        Returns:
            (plain_text, confidence)
        """
        plain = self.translator.translate(item_name, category)
        # LLM翻译置信度设为0.8
        return plain, 0.8

    def _translate_item(self, item_name: str, use_llm: bool = False) -> dict:
        """
        翻译单个费用项目

        Args:
            item_name: 原始费用项目名称
            use_llm: 是否使用LLM翻译

        Returns:
            包含翻译结果的字典
        """
        # 规则引擎优先
        plain, category, confidence, match_type = self._translate_single_rule(item_name)

        # 如果规则匹配效果好（置信度>=0.5），直接返回
        if confidence >= 0.5 and not use_llm:
            return {
                "plain": plain,
                "category": category,
                "confidence": confidence,
                "match_type": match_type,
                "source": "rule",
            }

        # 如果启用了LLM且规则匹配效果不好，使用LLM
        if use_llm and self.translator.api_key:
            llm_plain, llm_conf = self._translate_single_llm(item_name, category)
            # 只有LLM置信度更高时才使用
            if llm_conf > confidence:
                return {
                    "plain": llm_plain,
                    "category": category,
                    "confidence": llm_conf,
                    "match_type": "llm",
                    "source": "llm",
                }

        return {
            "plain": plain,
            "category": category,
            "confidence": confidence,
            "match_type": match_type,
            "source": "rule",
        }

    def translate_dataframe(
        self, df: pd.DataFrame, use_llm: Optional[bool] = None
    ) -> pd.DataFrame:
        """
        翻译整个DataFrame

        Args:
            df: 费用数据DataFrame（需包含 item_name 列）
            use_llm: 是否使用LLM翻译（默认使用初始化时的设置）

        Returns:
            包含原始列+通俗说明列的新DataFrame
        """
        if use_llm is None:
            use_llm = self.use_llm

        # 复制原始数据
        result_df = df.copy()

        # 添加新列
        result_df["plain_description"] = ""
        result_df["detected_category"] = ""
        result_df["confidence"] = 0.0
        result_df["match_type"] = ""
        result_df["translation_source"] = ""

        # 翻译每一行
        for idx, row in result_df.iterrows():
            item_name = row.get("item_name", "")

            if not item_name or pd.isna(item_name):
                result_df.at[idx, "plain_description"] = "【项目名称为空】"
                result_df.at[idx, "detected_category"] = "未分类"
                result_df.at[idx, "confidence"] = 0.0
                result_df.at[idx, "match_type"] = "empty"
                result_df.at[idx, "translation_source"] = "none"
                continue

            trans_result = self._translate_item(item_name, use_llm=use_llm)

            result_df.at[idx, "plain_description"] = trans_result["plain"]
            result_df.at[idx, "detected_category"] = trans_result["category"]
            result_df.at[idx, "confidence"] = trans_result["confidence"]
            result_df.at[idx, "match_type"] = trans_result["match_type"]
            result_df.at[idx, "translation_source"] = trans_result["source"]

        return result_df

    def translate_file(
        self,
        file_path: str,
        use_llm: Optional[bool] = None,
        validate: bool = True,
    ) -> pd.DataFrame:
        """
        翻译费用数据文件

        Args:
            file_path: CSV 或 Excel 文件路径
            use_llm: 是否使用LLM翻译
            validate: 是否验证数据

        Returns:
            包含原始列+通俗说明列的DataFrame
        """
        # 加载数据
        df = load_charges(file_path, validate=validate)

        # 翻译
        return self.translate_dataframe(df, use_llm=use_llm)

    def get_statistics(self, df: pd.DataFrame) -> dict:
        """
        获取费用统计信息

        Args:
            df: 翻译后的DataFrame

        Returns:
            统计信息字典
        """
        stats = {
            "total_records": len(df),
            "total_amount": float(df["total_price"].sum())
            if "total_price" in df.columns
            else 0.0,
            "category_summary": {},
            "match_type_summary": {},
            "confidence_average": float(df["confidence"].mean())
            if "confidence" in df.columns
            else 0.0,
            "items_needing_llm": int((df["match_type"] == "llm").sum())
            if "match_type" in df.columns
            else 0,
        }

        # 按类别汇总
        if "detected_category" in df.columns and "total_price" in df.columns:
            cat_summary = df.groupby("detected_category")["total_price"].agg(
                ["count", "sum", "mean"]
            )
            stats["category_summary"] = {
                cat: {
                    "count": int(row["count"]),
                    "total": float(row["sum"]),
                    "average": float(row["mean"]),
                }
                for cat, row in cat_summary.iterrows()
            }

        # 按匹配类型汇总
        if "match_type" in df.columns:
            match_counts = df["match_type"].value_counts()
            stats["match_type_summary"] = {
                mtype: int(count) for mtype, count in match_counts.items()
            }

        return stats

    def generate_summary_text(self, df: pd.DataFrame) -> str:
        """
        生成费用摘要文本报告

        Args:
            df: 翻译后的DataFrame

        Returns:
            格式化的文本报告
        """
        stats = self.get_statistics(df)

        lines = []
        lines.append("=" * 60)
        lines.append("住院费用通俗化摘要报告")
        lines.append("=" * 60)
        lines.append("")

        # 基本统计
        lines.append(f"总记录数: {stats['total_records']} 条")
        lines.append(f"总费用: {stats['total_amount']:.2f} 元")
        lines.append(f"平均置信度: {stats['confidence_average']:.2%}")
        lines.append(f"LLM翻译项: {stats['items_needing_llm']} 条")
        lines.append("")

        # 类别汇总
        lines.append("-" * 60)
        lines.append("【各类别费用汇总】")
        lines.append("-" * 60)

        if stats["category_summary"]:
            # 按总金额降序排列
            sorted_cats = sorted(
                stats["category_summary"].items(),
                key=lambda x: x[1]["total"],
                reverse=True,
            )
            for cat, info in sorted_cats:
                lines.append(
                    f"  {cat}: {info['count']} 项, 合计 {info['total']:.2f} 元, "
                    f"均价 {info['average']:.2f} 元"
                )
        else:
            lines.append("  无数据")
        lines.append("")

        # 匹配类型统计
        lines.append("-" * 60)
        lines.append("【匹配类型统计】")
        lines.append("-" * 60)

        if stats["match_type_summary"]:
            for mtype, count in stats["match_type_summary"].items():
                type_names = {
                    "exact": "精确匹配",
                    "fuzzy": "模糊匹配",
                    "category_fallback": "类别降级",
                    "llm": "LLM翻译",
                    "unmatched": "未匹配",
                    "empty": "空项目",
                }
                name = type_names.get(mtype, mtype)
                lines.append(f"  {name}: {count} 条")
        else:
            lines.append("  无数据")
        lines.append("")

        # 未分类/需人工解释项目
        if "plain_description" in df.columns:
            unclear_items = df[
                df["plain_description"].str.contains("【需人工解释】|未分类", na=False)
            ]
            if len(unclear_items) > 0:
                lines.append("-" * 60)
                lines.append(f"【需人工解释项目】({len(unclear_items)} 项)")
                lines.append("-" * 60)
                for _, row in unclear_items.iterrows():
                    lines.append(
                        f"  - {row.get('item_name', '未知')}: {row.get('plain_description', '')}"
                    )
                lines.append("")

        lines.append("=" * 60)
        lines.append("报告生成完毕")

        return "\n".join(lines)


# 全局默认实例
_default_summarizer: Optional[Summarizer] = None


def get_default_summarizer() -> Summarizer:
    """获取默认翻译器实例"""
    global _default_summarizer
    if _default_summarizer is None:
        _default_summarizer = Summarizer()
    return _default_summarizer


def summarize_expenses(
    file_path: str,
    use_llm: bool = False,
    output_path: Optional[str] = None,
) -> pd.DataFrame:
    """
    快捷函数：翻译费用文件并可选保存结果

    Args:
        file_path: 输入文件路径
        use_llm: 是否使用LLM翻译
        output_path: 输出文件路径（CSV格式）

    Returns:
        翻译后的DataFrame
    """
    summarizer = get_default_summarizer()
    result_df = summarizer.translate_file(file_path, use_llm=use_llm)

    if output_path:
        result_df.to_csv(output_path, index=False, encoding="utf-8-sig")

    return result_df


if __name__ == "__main__":
    # 简单测试
    import sys

    if len(sys.argv) > 1:
        test_file = sys.argv[1]
        summarizer = Summarizer()

        print(f"正在翻译文件: {test_file}")
        result_df = summarizer.translate_file(test_file)

        print("\n=== 翻译结果（前10条）===")
        print(
            result_df[["item_name", "plain_description", "detected_category"]]
            .head(10)
            .to_string()
        )

        print("\n=== 统计信息 ===")
        stats = summarizer.get_statistics(result_df)
        print(f"总记录数: {stats['total_records']}")
        print(f"总金额: {stats['total_amount']:.2f} 元")

        print("\n=== 文本摘要 ===")
        summary_text = summarizer.generate_summary_text(result_df)
        print(summary_text)
    else:
        print("用法: python summarizer.py <费用数据文件路径>")
