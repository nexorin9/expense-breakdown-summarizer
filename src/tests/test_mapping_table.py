"""
测试 mapping_table.json 加载和验证
"""

import sys
import os
import json

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestMappingTable:
    """测试映射表加载和结构"""

    @classmethod
    def setup_class(cls):
        """加载映射表"""
        mapping_path = os.path.join(
            os.path.dirname(__file__), "..", "mapping", "mapping_table.json"
        )
        with open(mapping_path, "r", encoding="utf-8") as f:
            cls.data = json.load(f)

    def test_mapping_table_exists(self):
        """测试映射表文件存在"""
        mapping_path = os.path.join(
            os.path.dirname(__file__), "..", "mapping", "mapping_table.json"
        )
        assert os.path.exists(mapping_path)

    def test_has_version(self):
        """测试包含版本信息"""
        assert "version" in self.data
        assert self.data["version"] == "1.0"

    def test_has_description(self):
        """测试包含描述"""
        assert "description" in self.data
        assert len(self.data["description"]) > 0

    def test_has_mappings(self):
        """测试包含映射条目"""
        assert "mappings" in self.data
        assert isinstance(self.data["mappings"], list)

    def test_mapping_count(self):
        """测试映射条目数量 >= 50"""
        assert len(self.data["mappings"]) >= 50

    def test_has_category_mapping(self):
        """测试包含类别映射"""
        assert "category_mapping" in self.data

    def test_each_mapping_has_required_fields(self):
        """测试每个映射条目包含必要字段"""
        required_fields = ["pattern", "plain", "category", "keywords"]
        for mapping in self.data["mappings"]:
            for field in required_fields:
                assert field in mapping, f"映射缺少 {field} 字段: {mapping['pattern']}"

    def test_each_mapping_keywords_is_list(self):
        """测试每个映射的关键词是列表"""
        for mapping in self.data["mappings"]:
            assert isinstance(mapping["keywords"], list), (
                f"关键词不是列表: {mapping['pattern']}"
            )
            assert len(mapping["keywords"]) > 0, f"关键词列表为空: {mapping['pattern']}"

    def test_sample_charges_coverage(self):
        """测试 sample_charges.csv 中的项目能被覆盖"""
        # sample_charges.csv 中的项目
        sample_items = [
            "西药费-抗菌药物-注射用头孢呋辛钠",
            "西药费-消化系统-奥美拉唑肠溶胶囊",
            "诊疗费-普通门诊诊查费",
            "诊疗费-副主任医师诊查费",
            "检查费-数字化X线透视",
            "检查费-常规心电图",
            "化验费-血常规检查",
            "化验费-肝功能全套",
            "化验费-肾功能全套",
            "手术费-局部麻醉费",
            "材料费-一次性注射器",
            "材料费-静脉留置针",
            "护理费-一级护理费",
            "床位费-普通病房床位费",
            "床位费-空调费",
            "中医治疗费-针灸费",
            "中医治疗费-推拿费",
            "其他费用-病历工本费",
            "其他费用-营养咨询费",
        ]

        # 检查至少70%覆盖
        covered = 0
        patterns = [m["pattern"] for m in self.data["mappings"]]

        for item in sample_items:
            # 精确匹配
            if item in patterns:
                covered += 1
                continue
            # 部分匹配（检查pattern是否是item的子串或反之）
            for pattern in patterns:
                if pattern in item or item in pattern:
                    covered += 1
                    break

        coverage = covered / len(sample_items)
        assert coverage >= 0.7, f"覆盖率仅 {coverage:.1%}，低于 70%"

    def test_category_mapping_coverage(self):
        """测试类别映射覆盖主要类别"""
        main_categories = [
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
        category_mapping_keys = set(self.data["category_mapping"].keys())
        for cat in main_categories:
            assert cat in category_mapping_keys, (
                f"类别 {cat} 未在 category_mapping 中定义"
            )

    def test_mappings_have_reasonable_plain_text(self):
        """测试通俗说明不为空且长度合理"""
        for mapping in self.data["mappings"]:
            plain = mapping["plain"]
            assert len(plain) > 0, f"通俗说明为空: {mapping['pattern']}"
            assert len(plain) <= 100, f"通俗说明过长: {mapping['pattern']}"


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
