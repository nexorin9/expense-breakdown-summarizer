"""费用数据加载模块单元测试"""

import pytest
import pandas as pd
import tempfile
import os

from src.data.load_charges import (
    load_charges,
    validate_data,
    get_charges_summary,
    DataValidationError,
)


class TestValidateData:
    """数据验证测试"""

    def test_valid_data(self):
        """验证有效数据"""
        df = pd.DataFrame(
            {
                "item_name": ["测试项目"],
                "total_price": [100.0],
            }
        )
        errors = validate_data(df)
        assert len(errors) == 0

    def test_missing_required_column(self):
        """缺少必填字段"""
        df = pd.DataFrame(
            {
                "item_name": ["测试项目"],
                # 缺少 total_price
            }
        )
        errors = validate_data(df)
        assert len(errors) > 0
        assert any("total_price" in e for e in errors)

    def test_null_value(self):
        """空值检查"""
        df = pd.DataFrame(
            {
                "item_name": ["测试项目", None],
                "total_price": [100.0, 200.0],
            }
        )
        errors = validate_data(df)
        assert len(errors) > 0
        assert any("空值" in e for e in errors)

    def test_negative_price(self):
        """负价格检查"""
        df = pd.DataFrame(
            {
                "item_name": ["测试项目"],
                "total_price": [-100.0],
            }
        )
        errors = validate_data(df)
        assert len(errors) > 0
        assert any("负值" in e for e in errors)


class TestLoadCharges:
    """加载费用数据测试"""

    def test_load_csv_success(self):
        """成功加载 CSV"""
        # 创建临时 CSV 文件
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("item_name,total_price,category\n")
            f.write("测试项目,100.0,测试类别\n")
            temp_path = f.name

        try:
            df = load_charges(temp_path, validate=True)
            assert len(df) == 1
            assert df["item_name"].iloc[0] == "测试项目"
            assert df["total_price"].iloc[0] == 100.0
        finally:
            os.unlink(temp_path)

    def test_load_nonexistent_file(self):
        """文件不存在"""
        with pytest.raises(FileNotFoundError):
            load_charges("nonexistent_file.csv")

    def test_load_invalid_format(self):
        """不支持的文件格式"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("item_name,total_price\n")
            temp_path = f.name

        try:
            with pytest.raises(ValueError) as exc_info:
                load_charges(temp_path)
            assert "不支持的文件格式" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_load_with_validation_error(self):
        """验证失败"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("item_name,total_price\n")
            f.write("测试项目,abc\n")  # total_price 应该是数值
            temp_path = f.name

        try:
            with pytest.raises(DataValidationError):
                load_charges(temp_path, validate=True)
        finally:
            os.unlink(temp_path)

    def test_load_skip_validation(self):
        """跳过验证"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, encoding="utf-8"
        ) as f:
            f.write("item_name,total_price\n")
            f.write("测试项目,abc\n")  # total_price 不是数值，但跳过验证
            temp_path = f.name

        try:
            df = load_charges(temp_path, validate=False)
            assert len(df) == 1
        finally:
            os.unlink(temp_path)


class TestGetChargesSummary:
    """费用摘要测试"""

    def test_basic_summary(self):
        """基本摘要"""
        df = pd.DataFrame(
            {
                "item_name": ["项目1", "项目2", "项目3"],
                "total_price": [100.0, 200.0, 300.0],
            }
        )
        summary = get_charges_summary(df)

        assert summary["total_records"] == 3
        assert summary["total_amount"] == 600.0

    def test_summary_with_category(self):
        """带类别的摘要"""
        df = pd.DataFrame(
            {
                "item_name": ["项目1", "项目2", "项目3"],
                "total_price": [100.0, 200.0, 300.0],
                "category": ["A", "A", "B"],
            }
        )
        summary = get_charges_summary(df)

        assert summary["categories"]["A"]["count"] == 2
        assert summary["categories"]["A"]["sum"] == 300.0
        assert summary["categories"]["B"]["count"] == 1
        assert summary["categories"]["B"]["sum"] == 300.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
