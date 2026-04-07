"""Click CLI 主入口

用法:
    expense-summary import <file>
    expense-summary translate <file> [--output <output_file>] [--use-llm | --no-llm]
    expense-summary report <file>
    expense-summary serve [--host <host>] [--port <port>]
"""

import click
import sys

try:
    from .summarizer import Summarizer
    from .data.load_charges import (
        load_charges,
        get_charges_summary,
        DataValidationError,
    )
except ImportError:
    from summarizer import Summarizer
    from data.load_charges import load_charges, get_charges_summary, DataValidationError


@click.group()
@click.version_option(version="1.0.0")
def expense_summary():
    """住院费用清单通俗化翻译工具

    将HIS收费项目标准名称翻译为通俗中文，生成患者可读的双视图报告。
    """
    pass


@expense_summary.command()
@click.argument("file", type=click.Path(exists=True))
def import_cmd(file):
    """导入费用数据 CSV，验证格式，输出导入结果摘要（记录数、金额合计）"""
    click.echo(f"正在导入文件: {file}")

    try:
        df = load_charges(file, validate=True)
        summary = get_charges_summary(df)

        click.echo("\n导入成功！")
        click.echo(f"记录数: {summary['total_records']} 条")
        click.echo(f"总金额: {summary['total_amount']:.2f} 元")

        if summary.get("categories"):
            click.echo("\n类别分布:")
            for cat, info in summary["categories"].items():
                click.echo(f"  {cat}: {info['count']} 条, 合计 {info['sum']:.2f} 元")

    except DataValidationError as e:
        click.echo(f"数据验证失败: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"导入失败: {e}", err=True)
        sys.exit(1)


@expense_summary.command()
@click.argument("file", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    default=None,
    help="输出文件路径（CSV格式）",
)
@click.option(
    "--use-llm",
    is_flag=True,
    default=False,
    help="启用LLM翻译（需配置API key）",
)
@click.option(
    "--no-llm",
    is_flag=True,
    default=False,
    help="禁用LLM翻译，仅使用规则匹配",
)
def translate(file, output, use_llm, no_llm):
    """对输入的 CSV/Excel 文件进行通俗化翻译"""
    # 确定是否使用 LLM
    enable_llm = use_llm and not no_llm

    click.echo(f"正在翻译文件: {file}")
    if enable_llm:
        click.echo("LLM翻译: 已启用")
    else:
        click.echo("LLM翻译: 已禁用（使用规则匹配）")

    try:
        summarizer = Summarizer(use_llm=enable_llm)
        result_df = summarizer.translate_file(file, use_llm=enable_llm)

        click.echo(f"\n翻译完成！共处理 {len(result_df)} 条记录")

        # 输出统计
        stats = summarizer.get_statistics(result_df)
        click.echo(f"总金额: {stats['total_amount']:.2f} 元")
        click.echo(f"平均置信度: {stats['confidence_average']:.2%}")

        # 按匹配类型统计
        if stats.get("match_type_summary"):
            click.echo("\n匹配类型:")
            type_names = {
                "exact": "精确匹配",
                "fuzzy": "模糊匹配",
                "category_fallback": "类别降级",
                "llm": "LLM翻译",
                "unmatched": "未匹配",
                "empty": "空项目",
            }
            for mtype, count in stats["match_type_summary"].items():
                name = type_names.get(mtype, mtype)
                click.echo(f"  {name}: {count} 条")

        # 保存结果
        if output:
            result_df.to_csv(output, index=False, encoding="utf-8-sig")
            click.echo(f"\n翻译结果已保存到: {output}")
        else:
            # 默认输出到控制台（仅显示前10条）
            click.echo("\n翻译结果（前10条）:")
            display_cols = ["item_name", "plain_description", "detected_category"]
            available_cols = [c for c in display_cols if c in result_df.columns]
            click.echo(result_df[available_cols].head(10).to_string(index=False))

    except Exception as e:
        click.echo(f"翻译失败: {e}", err=True)
        sys.exit(1)


@expense_summary.command()
@click.argument("file", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    default=None,
    help="输出报告文件路径",
)
@click.option(
    "--use-llm",
    is_flag=True,
    default=False,
    help="启用LLM翻译（需配置API key）",
)
def report(file, output, use_llm):
    """生成费用摘要报告（文本格式），含各类别金额汇总+通俗说明"""
    click.echo(f"正在生成报告: {file}")

    try:
        summarizer = Summarizer(use_llm=use_llm)
        result_df = summarizer.translate_file(file, use_llm=use_llm)

        # 生成文本报告
        report_text = summarizer.generate_summary_text(result_df)

        if output:
            with open(output, "w", encoding="utf-8") as f:
                f.write(report_text)
            click.echo(f"报告已保存到: {output}")
        else:
            click.echo("\n" + report_text)

    except Exception as e:
        click.echo(f"报告生成失败: {e}", err=True)
        sys.exit(1)


@expense_summary.command()
@click.option(
    "--host",
    "-h",
    default="127.0.0.1",
    help="监听主机地址（默认: 127.0.0.1）",
)
@click.option(
    "--port",
    "-p",
    default=5000,
    type=int,
    help="监听端口（默认: 5000）",
)
def serve(host, port):
    """启动Flask Web应用"""
    click.echo(f"正在启动Web服务: http://{host}:{port}")

    try:
        from .web import create_app

        app = create_app()
        click.echo("Web服务已启动，按 Ctrl+C 停止")
        app.run(host=host, port=port, debug=False)
    except ImportError:
        click.echo("错误: Web模块未找到，请确保已安装所有依赖", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Web服务启动失败: {e}", err=True)
        sys.exit(1)


# CLI 入口点
def main():
    """主入口函数"""
    expense_summary()


if __name__ == "__main__":
    main()
