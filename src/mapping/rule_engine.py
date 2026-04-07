"""规则匹配引擎模块

支持精确匹配和模糊匹配两种策略：
1. 精确匹配：按映射表中的 pattern 长度降序匹配（更长的 pattern 优先）
2. 模糊匹配：提取关键词并计算相似度得分
3. 降级处理：未匹配项目标记为待 LLM 处理或"未分类"
"""

import json
from pathlib import Path
from typing import Optional

from .category_rules import extract_category_from_item_name


class MatchResult:
    """匹配结果对象"""

    def __init__(
        self,
        matched: bool,
        plain: Optional[str] = None,
        category: Optional[str] = None,
        match_type: Optional[str] = None,  # "exact", "fuzzy", "unmatched"
        confidence: float = 0.0,  # 0.0-1.0
        needs_llm: bool = False,
        original_item: str = "",
    ):
        self.matched = matched
        self.plain = plain
        self.category = category
        self.match_type = match_type
        self.confidence = confidence
        self.needs_llm = needs_llm
        self.original_item = original_item

    def to_dict(self) -> dict:
        return {
            "matched": self.matched,
            "plain": self.plain,
            "category": self.category,
            "match_type": self.match_type,
            "confidence": self.confidence,
            "needs_llm": self.needs_llm,
            "original_item": self.original_item,
        }


class RuleEngine:
    """规则匹配引擎"""

    def __init__(self, mapping_path: Optional[str] = None):
        """
        初始化规则引擎

        Args:
            mapping_path: 映射表 JSON 文件路径，若为 None 则使用默认路径
        """
        if mapping_path is None:
            # 默认路径：src/mapping/mapping_table.json
            base_dir = Path(__file__).parent
            mapping_path = base_dir / "mapping_table.json"

        self.mapping_path = Path(mapping_path)
        self.mappings: list[dict] = []
        self._load_mappings()

        # 构建精确匹配索引（按 pattern 长度降序排列）
        self._exact_patterns: list[tuple[str, dict]] = []
        self._build_exact_index()

    def _load_mappings(self) -> None:
        """加载映射表"""
        if not self.mapping_path.exists():
            raise FileNotFoundError(f"映射表文件不存在: {self.mapping_path}")

        with open(self.mapping_path, encoding="utf-8") as f:
            data = json.load(f)

        self.mappings = data.get("mappings", [])

    def _build_exact_index(self) -> None:
        """构建精确匹配索引（按 pattern 长度降序）"""
        self._exact_patterns = [(m["pattern"], m) for m in self.mappings]
        # 按 pattern 长度降序排列，确保更长的 pattern 优先匹配
        self._exact_patterns.sort(key=lambda x: len(x[0]), reverse=True)

    def exact_match(self, item_name: str) -> Optional[MatchResult]:
        """
        精确匹配：在 item_name 中查找映射表 pattern 子串

        Args:
            item_name: 收费项目标准名称

        Returns:
            MatchResult 或 None（未匹配）
        """
        for pattern, mapping in self._exact_patterns:
            if pattern in item_name:
                return MatchResult(
                    matched=True,
                    plain=mapping.get("plain"),
                    category=mapping.get("category"),
                    match_type="exact",
                    confidence=1.0,  # 精确匹配最高置信度
                    needs_llm=False,
                    original_item=item_name,
                )
        return None

    def _calculate_keyword_score(self, item_name: str, keywords: list[str]) -> float:
        """
        计算关键词匹配得分

        Args:
            item_name: 收费项目标准名称
            keywords: 关键词列表

        Returns:
            得分（0.0-1.0）
        """
        if not keywords:
            return 0.0

        matched_count = 0
        total_weight = 0

        for keyword in keywords:
            weight = len(keyword)  # 关键词越长权重越高
            total_weight += weight
            if keyword in item_name:
                matched_count += weight

        if total_weight == 0:
            return 0.0

        return matched_count / total_weight

    def _get_category_from_rules(self, item_name: str) -> Optional[str]:
        """使用 category_rules 模块提取类别"""
        return extract_category_from_item_name(item_name)

    def fuzzy_match(self, item_name: str) -> Optional[MatchResult]:
        """
        模糊匹配：基于关键词得分和类别规则

        Args:
            item_name: 收费项目标准名称

        Returns:
            MatchResult 或 None（无法模糊匹配）
        """
        best_score = 0.0
        best_mapping: Optional[dict] = None

        for mapping in self.mappings:
            keywords = mapping.get("keywords", [])
            score = self._calculate_keyword_score(item_name, keywords)

            if score > best_score:
                best_score = score
                best_mapping = mapping

        # 设定阈值：得分低于 0.3 认为匹配不可信
        if best_score < 0.3 or best_mapping is None:
            return None

        return MatchResult(
            matched=True,
            plain=best_mapping.get("plain"),
            category=best_mapping.get("category"),
            match_type="fuzzy",
            confidence=best_score,
            needs_llm=False,
            original_item=item_name,
        )

    def category_fallback(self, item_name: str) -> MatchResult:
        """
        类别降级：根据 category_rules 提取类别，生成通用通俗说明

        Args:
            item_name: 收费项目标准名称

        Returns:
            MatchResult
        """
        category = self._get_category_from_rules(item_name)

        if category is None:
            category = "其他费用"

        # 生成基于类别的通俗说明
        plain = self._generate_category_plain(item_name, category)

        return MatchResult(
            matched=True,
            plain=plain,
            category=category,
            match_type="category_fallback",
            confidence=0.5,
            needs_llm=True,  # 标记为可能需要 LLM 进一步处理
            original_item=item_name,
        )

    def _generate_category_plain(self, item_name: str, category: str) -> str:
        """生成基于类别的通俗说明"""
        # 提取项目名称中的具体描述部分（去掉类别前缀）
        parts = item_name.split("-")
        if len(parts) > 1:
            # 去掉第一部分（类别），保留后面的描述
            specific_part = "-".join(parts[1:]).strip()
            if specific_part:
                return f"{category}相关费用-{specific_part}"

        # 类别通用说明
        category_defaults: dict[str, str] = {
            "西药费": "西药费用（化学药品）",
            "中药费": "中药费用（中草药/中成药）",
            "诊疗费": "诊疗费用（医生看诊/查房）",
            "检查费": "检查费用（影像/功能检查）",
            "化验费": "化验费用（血液/体液检验）",
            "手术费": "手术费用（含麻醉/手术操作）",
            "材料费": "材料费用（一次性医疗耗材）",
            "护理费": "护理费用（护士护理服务）",
            "床位费": "床位费用（住院病房住宿）",
            "中医治疗费": "中医治疗费用（传统中医疗法）",
            "其他费用": "其他费用（杂项收费）",
        }

        return category_defaults.get(category, f"{category}相关费用")

    def unmatched(self, item_name: str) -> MatchResult:
        """
        完全未匹配时的处理

        Args:
            item_name: 收费项目标准名称

        Returns:
            MatchResult，标记为需要 LLM 处理
        """
        return MatchResult(
            matched=False,
            plain="【需人工解释】",
            category="未分类",
            match_type="unmatched",
            confidence=0.0,
            needs_llm=True,
            original_item=item_name,
        )

    def match(self, item_name: str, use_llm_fallback: bool = True) -> MatchResult:
        """
        综合匹配策略：精确匹配 → 模糊匹配 → 类别降级 → 未匹配

        Args:
            item_name: 收费项目标准名称
            use_llm_fallback: 是否使用类别降级（True）或直接标记为需 LLM（False）

        Returns:
            MatchResult
        """
        if not item_name or not item_name.strip():
            return self.unmatched(item_name)

        # Step 1: 精确匹配
        exact_result = self.exact_match(item_name)
        if exact_result and exact_result.matched:
            return exact_result

        # Step 2: 模糊匹配
        fuzzy_result = self.fuzzy_match(item_name)
        if fuzzy_result and fuzzy_result.matched:
            return fuzzy_result

        # Step 3: 类别降级或未匹配
        if use_llm_fallback:
            return self.category_fallback(item_name)
        else:
            return self.unmatched(item_name)

    def match_batch(
        self, items: list[str], use_llm_fallback: bool = True
    ) -> list[MatchResult]:
        """
        批量匹配

        Args:
            items: 项目名称列表
            use_llm_fallback: 是否使用类别降级

        Returns:
            MatchResult 列表
        """
        return [self.match(item, use_llm_fallback) for item in items]

    def get_unmatched_items(self, items: list[str]) -> list[str]:
        """
        获取所有未匹配的项目列表

        Args:
            items: 项目名称列表

        Returns:
            未匹配的项目列表
        """
        results = self.match_batch(items, use_llm_fallback=False)
        return [
            r.original_item
            for r in results
            if r.match_type in ("unmatched", "category_fallback")
        ]

    def get_match_statistics(self, items: list[str]) -> dict:
        """
        获取匹配统计信息

        Args:
            items: 项目名称列表

        Returns:
            统计字典
        """
        results = self.match_batch(items)

        stats = {
            "total": len(items),
            "exact_match": 0,
            "fuzzy_match": 0,
            "category_fallback": 0,
            "unmatched": 0,
            "needs_llm": 0,
            "by_category": {},
        }

        for r in results:
            if r.match_type == "exact":
                stats["exact_match"] += 1
            elif r.match_type == "fuzzy":
                stats["fuzzy_match"] += 1
            elif r.match_type == "category_fallback":
                stats["category_fallback"] += 1
            elif r.match_type == "unmatched":
                stats["unmatched"] += 1

            if r.needs_llm:
                stats["needs_llm"] += 1

            if r.category:
                stats["by_category"][r.category] = (
                    stats["by_category"].get(r.category, 0) + 1
                )

        stats["matched_rate"] = (
            (stats["total"] - stats["unmatched"]) / stats["total"] * 100
            if stats["total"] > 0
            else 0
        )

        return stats


# 全局默认引擎实例
_default_engine: Optional[RuleEngine] = None


def get_default_engine() -> RuleEngine:
    """获取默认规则引擎实例（延迟初始化）"""
    global _default_engine
    if _default_engine is None:
        _default_engine = RuleEngine()
    return _default_engine


def match_item(item_name: str, use_llm_fallback: bool = True) -> MatchResult:
    """
    快捷函数：使用默认引擎匹配单个项目

    Args:
        item_name: 收费项目标准名称
        use_llm_fallback: 是否使用类别降级

    Returns:
        MatchResult
    """
    engine = get_default_engine()
    return engine.match(item_name, use_llm_fallback)


def match_items(items: list[str], use_llm_fallback: bool = True) -> list[MatchResult]:
    """
    快捷函数：使用默认引擎批量匹配

    Args:
        items: 项目名称列表
        use_llm_fallback: 是否使用类别降级

    Returns:
        MatchResult 列表
    """
    engine = get_default_engine()
    return engine.match_batch(items, use_llm_fallback)


if __name__ == "__main__":
    # 简单测试
    engine = RuleEngine()

    test_items = [
        "西药费-抗菌药物-注射用头孢呋辛钠",
        "西药费-抗菌药物-阿莫西林胶囊",
        "诊疗费-普通门诊诊查费",
        "检查费-常规心电图",
        "化验费-血常规检查",
        "材料费-一次性注射器",
        "护理费-一级护理费",
        "手术费-阑尾切除术",
        "床位费-普通病房床位费",
        "中医治疗费-针灸费",
        "西药费-抗菌药物-某不知名抗生素",
        "这是一个完全未知的收费项目",
        "西药费-解热镇痛-布洛芬缓释胶囊",
    ]

    print("=== 规则引擎匹配测试 ===\n")
    for item in test_items:
        result = engine.match(item)
        print(f"原始: {item}")
        print(f"通俗: {result.plain}")
        print(f"类别: {result.category}")
        print(f"类型: {result.match_type}")
        print(f"置信度: {result.confidence:.2f}")
        print(f"需LLM: {result.needs_llm}")
        print("-" * 60)
