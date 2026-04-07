#!/bin/bash
# 示例运行脚本 - 演示：导入样本数据 → 翻译 → 生成报告 → 启动Web
# 使用方法: bash run_example.sh

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
DATA_DIR="$PROJECT_DIR/data/samples"
SRC_DIR="$PROJECT_DIR/src"
OUTPUT_DIR="$PROJECT_DIR/data/output"

echo "========================================"
echo "  住院费用清单通俗化翻译器 - 示例演示"
echo "========================================"
echo ""

# 创建输出目录
mkdir -p "$OUTPUT_DIR"

# 1. 导入样本数据
echo "[Step 1/4] 导入样本数据..."
echo "----------------------------------------"
python -m src.cli import "$DATA_DIR/sample_charges.csv"
echo ""

# 2. 翻译费用数据
echo "[Step 2/4] 翻译费用数据..."
echo "----------------------------------------"
python -m src.cli translate "$DATA_DIR/sample_charges.csv" \
    --output "$OUTPUT_DIR/translated_sample.csv" \
    --no-llm
echo ""

# 3. 生成费用摘要报告
echo "[Step 3/4] 生成费用摘要报告..."
echo "----------------------------------------"
python -m src.cli report "$DATA_DIR/sample_charges.csv" \
    --output "$OUTPUT_DIR/summary_report.txt"
echo ""

# 4. 显示报告内容
echo "[Step 4/4] 报告内容预览..."
echo "----------------------------------------"
cat "$OUTPUT_DIR/summary_report.txt"
echo ""

echo "========================================"
echo "  示例运行完成！"
echo "========================================"
echo ""
echo "生成的文件："
echo "  - 翻译后CSV: $OUTPUT_DIR/translated_sample.csv"
echo "  - 摘要报告: $OUTPUT_DIR/summary_report.txt"
echo ""
echo "如需启动Web界面，请运行："
echo "  python -m src.cli serve --port 5000"
echo ""