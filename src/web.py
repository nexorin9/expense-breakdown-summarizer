"""Flask Web 应用模块

提供费用清单的上传、翻译、对比和导出功能。

用法:
    from web import create_app
    app = create_app()
    app.run(host='127.0.0.1', port=5000)
"""

import os
import tempfile
from flask import Flask, request, render_template_string, send_file, jsonify
import uuid

try:
    from .summarizer import Summarizer
    from .data.load_charges import DataValidationError
except ImportError:
    from summarizer import Summarizer
    from data.load_charges import DataValidationError


# 简单的HTML模板
INDEX_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>住院费用清单通俗化翻译器</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Microsoft YaHei", sans-serif; background: #f5f7fa; color: #333; line-height: 1.6; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        header { background: linear-gradient(135deg, #1890ff, #096dd9); color: white; padding: 30px 0; text-align: center; border-radius: 8px; margin-bottom: 30px; box-shadow: 0 4px 12px rgba(24, 144, 255, 0.3); }
        header h1 { font-size: 28px; margin-bottom: 10px; }
        header p { opacity: 0.9; font-size: 14px; }
        .upload-section { background: white; border-radius: 8px; padding: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .upload-section h2 { margin-bottom: 20px; color: #1890ff; font-size: 18px; }
        .upload-form { display: flex; gap: 15px; align-items: center; flex-wrap: wrap; }
        .file-input-wrapper { flex: 1; min-width: 200px; }
        .file-input-wrapper input[type="file"] { width: 100%; padding: 10px; border: 2px dashed #d9d9d9; border-radius: 6px; cursor: pointer; }
        .file-input-wrapper input[type="file"]:hover { border-color: #1890ff; }
        .btn { padding: 10px 24px; background: #1890ff; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; transition: all 0.3s; }
        .btn:hover { background: #096dd9; transform: translateY(-1px); }
        .btn-secondary { background: #52c41a; }
        .btn-secondary:hover { background: #3b8b00; }
        .btn-outline { background: transparent; border: 1px solid #d9d9d9; color: #666; }
        .btn-outline:hover { border-color: #1890ff; color: #1890ff; }
        .tabs { display: flex; gap: 10px; margin-bottom: 20px; background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .tab { padding: 10px 20px; border: none; background: #f5f5f5; border-radius: 6px; cursor: pointer; font-size: 14px; transition: all 0.3s; }
        .tab.active { background: #1890ff; color: white; }
        .tab:hover:not(.active) { background: #e6f7ff; }
        .data-section { background: white; border-radius: 8px; padding: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .table-wrapper { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; font-size: 14px; }
        th, td { padding: 12px 8px; text-align: left; border-bottom: 1px solid #f0f0f0; }
        th { background: #fafafa; font-weight: 600; color: #333; position: sticky; top: 0; }
        tr:hover { background: #f5f7fa; }
        .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; }
        .badge-exact { background: #d9f7be; color: #52c41a; }
        .badge-fuzzy { background: #ffe58f; color: #d48806; }
        .badge-fallback { background: #fff1f0; color: #ff4d4f; }
        .badge-unmatched { background: #ffedde; color: #ad6800; }
        .badge-empty { background: #f5f5f5; color: #999; }
        .highlight-warning { background: #fff1f0 !important; }
        .pagination { display: flex; justify-content: center; align-items: center; gap: 10px; margin-top: 20px; }
        .pagination button { padding: 6px 12px; border: 1px solid #d9d9d9; background: white; border-radius: 4px; cursor: pointer; }
        .pagination button:disabled { opacity: 0.5; cursor: not-allowed; }
        .pagination span { color: #666; font-size: 14px; }
        .pagination .page-info { margin: 0 15px; color: #666; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 15px; margin-bottom: 20px; }
        .stat-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; }
        .stat-card.green { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
        .stat-card.orange { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }
        .stat-card h3 { font-size: 12px; opacity: 0.9; margin-bottom: 5px; }
        .stat-card .value { font-size: 24px; font-weight: bold; }
        .compare-container { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
        .compare-col { background: #fafafa; border-radius: 8px; padding: 15px; max-height: 600px; overflow-y: auto; }
        .compare-col h3 { margin-bottom: 15px; color: #1890ff; font-size: 16px; border-bottom: 2px solid #1890ff; padding-bottom: 10px; }
        .compare-item { padding: 12px; background: white; border-radius: 6px; margin-bottom: 10px; border-left: 3px solid #1890ff; }
        .compare-item.unmatched { border-left-color: #ff4d4f; background: #fff1f0; }
        .compare-item .original { font-weight: bold; color: #333; margin-bottom: 5px; }
        .compare-item .plain { color: #52c41a; font-size: 13px; }
        .compare-item .meta { font-size: 11px; color: #999; margin-top: 5px; }
        .export-section { display: flex; gap: 10px; margin-top: 20px; flex-wrap: wrap; }
        .empty-state { text-align: center; padding: 60px 20px; color: #999; }
        .empty-state h3 { font-size: 18px; margin-bottom: 10px; }
        .error { color: #ff4d4f; padding: 15px; background: #fff1f0; border-radius: 6px; margin: 20px 0; }
        .success { color: #52c41a; padding: 15px; background: #f6ffed; border-radius: 6px; margin: 20px 0; }
        @media (max-width: 768px) {
            .compare-container { grid-template-columns: 1fr; }
            .stats { grid-template-columns: repeat(2, 1fr); }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🏥 住院费用清单通俗化翻译器</h1>
            <p>将HIS收费项目标准名称翻译为通俗中文，生成患者可读的报告</p>
        </header>

        {% if error %}
        <div class="error">{{ error }}</div>
        {% endif %}

        {% if success %}
        <div class="success">{{ success }}</div>
        {% endif %}

        <div class="upload-section">
            <h2>📤 上传费用数据</h2>
            <form class="upload-form" method="post" enctype="multipart/form-data" action="/upload">
                <div class="file-input-wrapper">
                    <input type="file" name="file" accept=".csv,.xlsx,.xls" required>
                </div>
                <button type="submit" class="btn">上传并翻译</button>
            </form>
            <p style="margin-top: 10px; font-size: 12px; color: #999;">支持 CSV、Excel 格式，包含列：item_name（项目名称）、total_price（总金额）等</p>
        </div>

        {% if session_id %}
        <div class="stats">
            <div class="stat-card">
                <h3>总记录数</h3>
                <div class="value">{{ stats.total_records }}</div>
            </div>
            <div class="stat-card green">
                <h3>总金额</h3>
                <div class="value">{{ "%.2f"|format(stats.total_amount) }} 元</div>
            </div>
            <div class="stat-card orange">
                <h3>平均置信度</h3>
                <div class="value">{{ "%.1f"|format(stats.confidence_average * 100) }}%</div>
            </div>
        </div>

        <div class="tabs">
            <button class="tab active" onclick="showTab('raw')">📋 原始视图</button>
            <button class="tab" onclick="showTab('plain')">📝 通俗视图</button>
            <button class="tab" onclick="showTab('compare')">🔄 对比视图</button>
        </div>

        <div class="data-section">
            <div id="tab-raw" class="tab-content">
                <h3 style="margin-bottom: 15px;">原始费用明细</h3>
                <div class="table-wrapper">
                    <table>
                        <thead>
                            <tr>
                                {% for col in columns %}
                                <th>{{ col }}</th>
                                {% endfor %}
                            </tr>
                        </thead>
                        <tbody>
                            {% for row in page_data %}
                            <tr>
                                {% for col in columns %}
                                <td>{{ row[col] }}</td>
                                {% endfor %}
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                <div class="pagination">
                    <button onclick="goToPage({{ page - 1 }})" {% if page <= 1 %}disabled{% endif %}>上一页</button>
                    <span class="page-info">第 {{ page }} / {{ total_pages }} 页，共 {{ total_records }} 条</span>
                    <button onclick="goToPage({{ page + 1 }})" {% if page >= total_pages %}disabled{% endif %}>下一页</button>
                    <select onchange="goToPage(this.value)" style="padding: 6px; border: 1px solid #d9d9d9; border-radius: 4px; margin-left: 10px;">
                        {% for p in range(1, total_pages + 1) %}
                        <option value="{{ p }}" {% if p == page %}selected{% endif %}>第 {{ p }} 页</option>
                        {% endfor %}
                    </select>
                </div>
            </div>

            <div id="tab-plain" class="tab-content" style="display: none;">
                <h3 style="margin-bottom: 15px;">通俗化翻译结果</h3>
                <div class="table-wrapper">
                    <table>
                        <thead>
                            <tr>
                                <th>项目名称</th>
                                <th>通俗说明</th>
                                <th>类别</th>
                                <th>金额</th>
                                <th>匹配类型</th>
                            </tr>
                        </thead>
                        <tbody>
                            {% for row in translated_data %}
                            <tr class="{% if '需人工解释' in row.plain_description or '未分类' in row.plain_description %}highlight-warning{% endif %}">
                                <td>{{ row.item_name }}</td>
                                <td>{{ row.plain_description }}</td>
                                <td>{{ row.detected_category }}</td>
                                <td>{{ "%.2f"|format(row.total_price) }} 元</td>
                                <td><span class="badge badge-{{ row.match_type }}">{{ row.match_type }}</span></td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>

            <div id="tab-compare" class="tab-content" style="display: none;">
                <h3 style="margin-bottom: 15px;">原始 vs 通俗对比</h3>
                <div class="compare-container">
                    <div class="compare-col">
                        <h3>📋 原始项目名称</h3>
                        {% for row in translated_data %}
                        <div class="compare-item {% if '需人工解释' in row.plain_description or '未分类' in row.plain_description %}unmatched{% endif %}">
                            <div class="original">{{ row.item_name }}</div>
                            <div class="meta">{{ row.detected_category }} | {{ "%.2f"|format(row.total_price) }} 元</div>
                        </div>
                        {% endfor %}
                    </div>
                    <div class="compare-col">
                        <h3>📝 通俗说明</h3>
                        {% for row in translated_data %}
                        <div class="compare-item {% if '需人工解释' in row.plain_description or '未分类' in row.plain_description %}unmatched{% endif %}">
                            <div class="plain">{{ row.plain_description }}</div>
                            <div class="meta">{{ row.match_type }} | 置信度: {{ "%.0f"|format(row.confidence * 100) }}%</div>
                        </div>
                        {% endfor %}
                    </div>
                </div>
            </div>
        </div>

        <div class="export-section">
            <a href="/export/csv/{{ session_id }}"><button class="btn btn-secondary">📥 导出CSV</button></a>
            <a href="/export/report/{{ session_id }}"><button class="btn btn-secondary">📥 导出报告</button></a>
            <a href="/"><button class="btn btn-outline">🗑️ 清除数据</button></a>
        </div>
        {% endif %}
    </div>

    <script>
        function goToPage(page) {
            const url = new URL(window.location.href);
            url.searchParams.set('page', page);
            window.location.href = url.toString();
        }

        // 双列滚动同步
        function setupCompareScrollSync() {
            const leftCol = document.querySelector('#tab-compare .compare-col:first-child');
            const rightCol = document.querySelector('#tab-compare .compare-col:last-child');

            if (!leftCol || !rightCol) return;

            let isScrolling = false;

            function syncScroll(source, target) {
                if (isScrolling) return;
                isScrolling = true;

                const sourceScrollRatio = source.scrollTop / (source.scrollHeight - source.clientHeight);
                target.scrollTop = sourceScrollRatio * (target.scrollHeight - target.clientHeight);

                requestAnimationFrame(() => {
                    isScrolling = false;
                });
            }

            leftCol.addEventListener('scroll', () => syncScroll(leftCol, rightCol));
            rightCol.addEventListener('scroll', () => syncScroll(rightCol, leftCol));
        }

        // 每次切换到对比标签时初始化/重新初始化滚动同步
        function showTab(tabName) {
            document.querySelectorAll('.tab-content').forEach(el => el.style.display = 'none');
            document.querySelectorAll('.tab').forEach(el => el.classList.remove('active'));
            document.getElementById('tab-' + tabName).style.display = 'block';
            if (event && event.target) {
                event.target.classList.add('active');
            }
            // 对比视图切换时重新初始化滚动同步
            if (tabName === 'compare') {
                setTimeout(setupCompareScrollSync, 100);
            }
        }

        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', function() {
            setTimeout(setupCompareScrollSync, 100);
        });
    </script>
</body>
</html>
"""


# 存储会话数据（生产环境应使用Redis等）
_sessions = {}


def create_app():
    """创建Flask应用实例"""
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "expense-summarizer-secret")

    @app.route("/")
    def index():
        """首页/上传页面"""
        # 分页参数
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 20, type=int)
        per_page = min(per_page, 100)  # 限制最大每页100条

        # 检查是否有session_id参数
        session_id = request.args.get("session_id")
        if session_id and session_id in _sessions:
            session_data = _sessions[session_id]
            raw_data = session_data["raw_data"]
            total_records = len(raw_data)
            total_pages = max(1, (total_records + per_page - 1) // per_page)
            page = max(1, min(page, total_pages))  # 确保页码在有效范围内

            # 计算分页数据
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page
            page_data = raw_data[start_idx:end_idx]

            return render_template_string(
                INDEX_TEMPLATE,
                session_id=session_id,
                columns=session_data["columns"],
                raw_data=raw_data,
                page_data=page_data,
                translated_data=session_data["translated_data"],
                stats=session_data["stats"],
                page=page,
                per_page=per_page,
                total_pages=total_pages,
                total_records=total_records,
                error=None,
                success=None,
            )
        return render_template_string(
            INDEX_TEMPLATE,
            session_id=None,
            columns=[],
            raw_data=[],
            page_data=[],
            translated_data=[],
            stats=None,
            page=1,
            per_page=20,
            total_pages=1,
            total_records=0,
            error=None,
            success=None,
        )

    @app.route("/upload", methods=["POST"])
    def upload():
        """处理文件上传并翻译"""
        if "file" not in request.files:
            return render_template_string(
                INDEX_TEMPLATE,
                session_id=None,
                columns=[],
                raw_data=[],
                page_data=[],
                translated_data=[],
                stats=None,
                page=1,
                per_page=20,
                total_pages=1,
                total_records=0,
                error="请选择要上传的文件",
                success=None,
            )

        file = request.files["file"]
        if file.filename == "":
            return render_template_string(
                INDEX_TEMPLATE,
                session_id=None,
                columns=[],
                raw_data=[],
                page_data=[],
                translated_data=[],
                stats=None,
                page=1,
                per_page=20,
                total_pages=1,
                total_records=0,
                error="请选择要上传的文件",
                success=None,
            )

        try:
            # 保存上传的文件到临时目录
            suffix = os.path.splitext(file.filename)[1]
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                file.save(tmp.name)
                tmp_path = tmp.name

            # 加载并翻译数据
            summarizer = Summarizer()
            result_df = summarizer.translate_file(tmp_path, use_llm=False)
            stats = summarizer.get_statistics(result_df)

            # 生成session_id
            session_id = str(uuid.uuid4())[:8]

            # 准备显示数据
            columns = list(result_df.columns)

            # 将DataFrame转换为列表字典（处理特殊类型）
            raw_data = []
            for _, row in result_df.iterrows():
                raw_dict = {}
                for col in columns:
                    val = row[col]
                    if hasattr(val, "item"):  # numpy/pandas类型
                        val = val.item()
                    if isinstance(val, float):
                        val = round(val, 2)
                    raw_dict[col] = val
                raw_data.append(raw_dict)

            translated_data = raw_data  # 已包含翻译结果

            # 存储会话数据
            _sessions[session_id] = {
                "columns": columns,
                "raw_data": raw_data,
                "translated_data": translated_data,
                "stats": stats,
                "result_df": result_df,
            }

            # 清理临时文件
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

            # 计算分页数据（默认每页20条）
            per_page = 20
            total_records = len(raw_data)
            total_pages = max(1, (total_records + per_page - 1) // per_page)
            start_idx = 0
            end_idx = per_page
            page_data = raw_data[start_idx:end_idx]

            return render_template_string(
                INDEX_TEMPLATE,
                session_id=session_id,
                columns=columns,
                raw_data=raw_data,
                page_data=page_data,
                translated_data=translated_data,
                stats=stats,
                page=1,
                per_page=per_page,
                total_pages=total_pages,
                total_records=total_records,
                error=None,
                success=f"成功导入 {stats['total_records']} 条记录，总金额 {stats['total_amount']:.2f} 元",
            )

        except DataValidationError as e:
            return render_template_string(
                INDEX_TEMPLATE,
                session_id=None,
                columns=[],
                raw_data=[],
                page_data=[],
                translated_data=[],
                stats=None,
                page=1,
                per_page=20,
                total_pages=1,
                total_records=0,
                error=f"数据验证失败: {e}",
                success=None,
            )
        except Exception as e:
            return render_template_string(
                INDEX_TEMPLATE,
                session_id=None,
                columns=[],
                raw_data=[],
                page_data=[],
                translated_data=[],
                stats=None,
                page=1,
                per_page=20,
                total_pages=1,
                total_records=0,
                error=f"处理失败: {str(e)}",
                success=None,
            )

    @app.route("/export/csv/<session_id>")
    def export_csv(session_id):
        """导出翻译后的CSV"""
        if session_id not in _sessions:
            return jsonify({"error": "会话不存在或已过期"}), 404

        session_data = _sessions[session_id]
        result_df = session_data["result_df"]

        # 创建临时文件
        tmp_path = tempfile.mktemp(suffix=".csv")
        result_df.to_csv(tmp_path, index=False, encoding="utf-8-sig")

        return send_file(
            tmp_path,
            mimetype="text/csv",
            as_attachment=True,
            download_name="expense_translated.csv",
        )

    @app.route("/export/report/<session_id>")
    def export_report(session_id):
        """导出文本摘要报告"""
        if session_id not in _sessions:
            return jsonify({"error": "会话不存在或已过期"}), 404

        session_data = _sessions[session_id]
        result_df = session_data["result_df"]
        summarizer = Summarizer()

        # 生成报告
        report_text = summarizer.generate_summary_text(result_df)

        # 创建临时文件
        tmp_path = tempfile.mktemp(suffix=".txt")
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(report_text)

        return send_file(
            tmp_path,
            mimetype="text/plain",
            as_attachment=True,
            download_name="expense_summary_report.txt",
        )

    @app.route("/plain/<session_id>")
    def plain_view(session_id):
        """通俗视图 - 专门显示通俗化翻译结果"""
        if session_id not in _sessions:
            return jsonify({"error": "会话不存在或已过期"}), 404

        session_data = _sessions[session_id]
        translated_data = session_data["translated_data"]
        stats = session_data["stats"]

        return render_template_string(
            PLAIN_TEMPLATE,
            session_id=session_id,
            translated_data=translated_data,
            stats=stats,
        )

    return app


# 通俗视图专用模板（简洁版，无标签页切换）
PLAIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>通俗化翻译结果 - 住院费用清单</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Microsoft YaHei", sans-serif; background: #f5f7fa; color: #333; line-height: 1.6; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        header { background: linear-gradient(135deg, #1890ff, #096dd9); color: white; padding: 20px 0; text-align: center; border-radius: 8px; margin-bottom: 20px; }
        header h1 { font-size: 22px; margin-bottom: 8px; }
        header p { opacity: 0.9; font-size: 13px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; margin-bottom: 20px; }
        .stat-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 15px; border-radius: 8px; text-align: center; }
        .stat-card.green { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
        .stat-card.orange { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }
        .stat-card h3 { font-size: 11px; opacity: 0.9; margin-bottom: 5px; }
        .stat-card .value { font-size: 20px; font-weight: bold; }
        .section { background: white; border-radius: 8px; padding: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin-bottom: 15px; }
        .section h2 { margin-bottom: 15px; color: #1890ff; font-size: 16px; border-bottom: 2px solid #1890ff; padding-bottom: 8px; }
        .table-wrapper { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th, td { padding: 10px 8px; text-align: left; border-bottom: 1px solid #f0f0f0; }
        th { background: #fafafa; font-weight: 600; color: #333; position: sticky; top: 0; }
        tr:hover { background: #f5f7fa; }
        .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; }
        .badge-exact { background: #d9f7be; color: #52c41a; }
        .badge-fuzzy { background: #ffe58f; color: #d48806; }
        .badge-fallback { background: #fff1f0; color: #ff4d4f; }
        .badge-unmatched { background: #ffedde; color: #ad6800; }
        .badge-empty { background: #f5f5f5; color: #999; }
        .badge-category_fallback { background: #e6f7ff; color: #1890ff; }
        .badge-llm { background: #fef3f3; color: #fa8c16; }
        .highlight-warning { background: #fff1f0 !important; }
        .highlight-warning td { color: #ff4d4f; font-weight: 500; }
        .back-link { display: inline-block; margin-bottom: 15px; color: #1890ff; text-decoration: none; font-size: 14px; }
        .back-link:hover { text-decoration: underline; }
        .unmatched-summary { background: #fff1f0; border: 1px solid #ffccc7; border-radius: 6px; padding: 15px; margin-bottom: 20px; }
        .unmatched-summary h3 { color: #ff4d4f; font-size: 14px; margin-bottom: 8px; }
        .unmatched-summary ul { margin: 0; padding-left: 20px; color: #ff4d4f; font-size: 13px; }
        .export-section { display: flex; gap: 10px; margin-top: 15px; flex-wrap: wrap; }
        .btn { padding: 8px 16px; background: #1890ff; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 13px; text-decoration: none; display: inline-block; }
        .btn:hover { background: #096dd9; }
        .btn-secondary { background: #52c41a; }
        .btn-secondary:hover { background: #3b8b00; }
        .legend { display: flex; gap: 15px; flex-wrap: wrap; margin-bottom: 15px; font-size: 12px; color: #666; }
        .legend-item { display: flex; align-items: center; gap: 5px; }
        .empty-state { text-align: center; padding: 60px 20px; color: #999; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📝 通俗化翻译结果</h1>
            <p>将HIS收费项目标准名称翻译为通俗中文</p>
        </header>

        <a class="back-link" href="/">&larr; 返回上传页面</a>

        {% if stats %}
        <div class="stats">
            <div class="stat-card">
                <h3>总记录数</h3>
                <div class="value">{{ stats.total_records }}</div>
            </div>
            <div class="stat-card green">
                <h3>总金额</h3>
                <div class="value">{{ "%.2f"|format(stats.total_amount) }} 元</div>
            </div>
            <div class="stat-card orange">
                <h3>平均置信度</h3>
                <div class="value">{{ "%.1f"|format(stats.confidence_average * 100) }}%</div>
            </div>
        </div>
        {% endif %}

        <div class="legend">
            <div class="legend-item"><span class="badge badge-exact">精确匹配</span> 高置信度规则匹配</div>
            <div class="legend-item"><span class="badge badge-fuzzy">模糊匹配</span> 关键词得分匹配</div>
            <div class="legend-item"><span class="badge badge-category_fallback">类别降级</span> 按类别归类</div>
            <div class="legend-item"><span class="badge badge-unmatched">未匹配</span> 需人工解释</div>
        </div>

        {# 统计未匹配项目 #}
        {% set unmatched_items = [] %}
        {% for row in translated_data %}
            {% if '需人工解释' in row.plain_description or '未分类' in row.plain_description %}
                {% set _ = unmatched_items.append(row) %}
            {% endif %}
        {% endfor %}

        {% if unmatched_items|length > 0 %}
        <div class="unmatched-summary">
            <h3>⚠️ 待人工解释项目（{{ unmatched_items|length }} 项）</h3>
            <ul>
            {% for item in unmatched_items[:10] %}
                <li><strong>{{ item.item_name }}</strong>：{{ item.plain_description }}</li>
            {% endfor %}
            {% if unmatched_items|length > 10 %}
                <li>... 还有 {{ unmatched_items|length - 10 }} 项</li>
            {% endif %}
            </ul>
        </div>
        {% endif %}

        <div class="section">
            <h2>💰 通俗化翻译明细</h2>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>序号</th>
                            <th>原始项目名称</th>
                            <th>通俗说明</th>
                            <th>类别</th>
                            <th>金额</th>
                            <th>匹配类型</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for row in translated_data %}
                        <tr class="{% if '需人工解释' in row.plain_description or '未分类' in row.plain_description %}highlight-warning{% endif %}">
                            <td>{{ loop.index }}</td>
                            <td>{{ row.item_name }}</td>
                            <td>{{ row.plain_description }}</td>
                            <td>{{ row.detected_category }}</td>
                            <td>{{ "%.2f"|format(row.total_price) }} 元</td>
                            <td><span class="badge badge-{{ row.match_type }}">{{ row.match_type }}</span></td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="export-section">
            <a href="/export/csv/{{ session_id }}"><button class="btn btn-secondary">📥 导出CSV</button></a>
            <a href="/export/report/{{ session_id }}"><button class="btn btn-secondary">📥 导出报告</button></a>
            <a href="/?session_id={{ session_id }}"><button class="btn">📋 返回原始视图</button></a>
        </div>
    </div>
</body>
</html>
"""


# 便捷入口
if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=True)
