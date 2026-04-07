"""
类别归类规则模块

提供费用项目的类别归类逻辑，根据项目名称中的关键词判断所属类别。
"""

from typing import Optional


# 类别关键词配置
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "西药费": [
        "西药",
        "药",
        "注射",
        "口服",
        "胶囊",
        "片",
        "针",
        "抗菌",
        "消炎",
        "抗生素",
        "止痛",
        "退烧",
        "降压",
        "降糖",
        "胰岛素",
        "抗凝",
        "抗血小板",
        "麻醉",
        "胃药",
        "护胃",
        "心脑血管",
        "中药",
    ],
    "中药费": ["中药", "中成药", "饮片", "草药", "中医药"],
    "诊疗费": [
        "诊疗",
        "诊查",
        "挂号",
        "门诊",
        "查房",
        "会诊",
        "急诊",
        "复诊",
        "知名专家",
        "主任",
        "副主任",
    ],
    "检查费": [
        "检查",
        "CT",
        "MRI",
        "核磁",
        "超声",
        "B超",
        "彩超",
        "心电图",
        "脑电图",
        "肌电图",
        "透视",
        "拍片",
        "X光",
        "X线",
        "钼靶",
        "红外",
        "多普勒",
        "心功能",
    ],
    "化验费": [
        "化验",
        "检验",
        "血常规",
        "尿常规",
        "大便常规",
        "血糖",
        "血脂",
        "肝功能",
        "肾功能",
        "凝血",
        "血型",
        "配血",
        "输血",
        "免疫",
        "抗体",
        "抗原",
        "肿瘤标志物",
        "甲功",
        "性激素",
        "电解质",
    ],
    "手术费": [
        "手术",
        "切除",
        "缝合",
        "切开",
        "引流",
        "止血",
        "麻醉",
        "局麻",
        "全麻",
        "腰麻",
        "硬膜外",
        "剖宫产",
        "阑尾",
        "胆囊",
        "甲状腺",
        "乳腺",
        "骨折",
        "内固定",
        "外固定",
        "关节",
        "置换",
    ],
    "材料费": [
        "材料",
        "耗材",
        "注射器",
        "输液器",
        "输血器",
        "导管",
        "导尿管",
        "胃管",
        "引流管",
        "气管",
        "纱布",
        "绷带",
        "棉签",
        "棉球",
        "酒精",
        "留置针",
        "采血",
        "真空采血管",
        "手套",
        "口罩",
        "帽子",
        "手术衣",
        "巾单",
    ],
    "护理费": [
        "护理",
        "一级护理",
        "二级护理",
        "三级护理",
        "特级护理",
        "ICU",
        "CCU",
        "NICU",
        "新生儿",
        "婴儿",
        "翻身",
        "吸痰",
        "雾化",
        "导尿",
        "会阴",
        "口腔",
    ],
    "床位费": [
        "床位",
        "病房",
        "空调",
        "陪床",
        "陪护",
        "VIP",
        "单间",
        "双人间",
        "普通病房",
    ],
    "中医治疗费": [
        "中医",
        "针灸",
        "推拿",
        "拔罐",
        "艾灸",
        "刮痧",
        "熏洗",
        "药浴",
        "正骨",
        "整脊",
        "整复",
        "小针刀",
        "埋线",
        "耳穴",
    ],
    "其他费用": [
        "其他",
        "病历",
        "工本",
        "复印",
        "会诊",
        "远程",
        "营养",
        "咨询",
        "打印",
        "鉴定",
    ],
}

# 类别优先级（按优先级从高到低）
# 当一个项目匹配多个类别时使用优先级
CATEGORY_PRIORITY: list[str] = [
    "手术费",  # 手术相关优先
    "检查费",  # 检查次之
    "化验费",  # 化验再次
    "西药费",  # 西药
    "中药费",  # 中药
    "材料费",  # 材料
    "护理费",  # 护理
    "诊疗费",  # 诊疗
    "床位费",  # 床位
    "中医治疗费",  # 中医
    "其他费用",  # 其他兜底
]


def extract_category_from_item_name(item_name: str) -> Optional[str]:
    """
    从项目名称中提取类别。

    Args:
        item_name: 收费项目标准名称，如 "西药费-抗菌药物-注射用头孢呋辛钠"

    Returns:
        类别名称，如 "西药费"，如果无法匹配则返回 None
    """
    if not item_name:
        return None

    # 先检查是否包含常见的大类前缀
    # 格式通常是 "类别-子类-具体名称"
    parts = item_name.split("-")
    if parts:
        first_part = parts[0]
        # 检查第一部分是否就是类别
        for category in CATEGORY_PRIORITY:
            if category in first_part:
                return category

    # 按关键词匹配，统计每个类别匹配的关键词数量
    category_scores: dict[str, int] = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            if keyword in item_name:
                # 匹配到的关键词越长分数越高（更精确）
                score += len(keyword)
        if score > 0:
            category_scores[category] = score

    if not category_scores:
        return None

    # 按分数排序，分数相同则按优先级
    sorted_categories = sorted(
        category_scores.items(),
        key=lambda x: (
            -x[1],
            CATEGORY_PRIORITY.index(x[0]) if x[0] in CATEGORY_PRIORITY else 999,
        ),
    )

    return sorted_categories[0][0]


def get_category_description(category: str) -> str:
    """
    获取类别的描述文本。

    Args:
        category: 类别名称

    Returns:
        类别的描述文本
    """
    descriptions: dict[str, str] = {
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
    return descriptions.get(category, "未知类别")


def get_all_categories() -> list[str]:
    """
    获取所有已定义的类别列表。

    Returns:
        类别名称列表
    """
    return list(CATEGORY_KEYWORDS.keys())


def is_category_match(item_name: str, category: str) -> bool:
    """
    检查项目名称是否属于指定类别。

    Args:
        item_name: 收费项目标准名称
        category: 类别名称

    Returns:
        如果匹配返回 True，否则返回 False
    """
    extracted = extract_category_from_item_name(item_name)
    return extracted == category


def get_fuzzy_category(item_name: str) -> str:
    """
    获取模糊类别（用于未精确匹配时的降级处理）。

    Args:
        item_name: 收费项目标准名称

    Returns:
        模糊匹配的类别名称
    """
    category = extract_category_from_item_name(item_name)
    if category:
        return category

    # 如果完全无法匹配，根据名称特征做模糊推断
    # 基于字符特征推断
    if any(kw in item_name for kw in ["费", "费用"]):
        # 包含"费"字，尝试进一步分析
        for cat in CATEGORY_PRIORITY:
            if cat in item_name:
                return cat

    return "其他费用"


if __name__ == "__main__":
    # 简单测试
    test_items = [
        "西药费-抗菌药物-注射用头孢呋辛钠",
        "诊疗费-普通门诊诊查费",
        "检查费-常规心电图",
        "化验费-血常规检查",
        "手术费-局部麻醉费",
        "材料费-一次性注射器",
        "护理费-一级护理费",
        "床位费-普通病房床位费",
        "中医治疗费-针灸费",
        "其他费用-病历工本费",
        "西药费-消化系统-奥美拉唑肠溶胶囊",
    ]

    print("=== 类别提取测试 ===")
    for item in test_items:
        cat = extract_category_from_item_name(item)
        print(f"{item} -> {cat}")
