# 住院费用清单通俗化翻译器

将 HIS 收费项目标准名称（如「西药费-抗菌药物-注射用头孢呋辛钠」）翻译为患者可读的通俗中文（如「消炎吊针费用-抗生素-头孢类」）。

## 功能

- **规则映射**：内置 98 条常见收费项目映射规则，支持精确匹配和模糊匹配
- **LLM 辅助翻译**：可选集成 OpenAI/Claude API，对未匹配项目进行智能翻译
- **降级策略**：规则优先 → LLM 翻译 → 标记「需人工解释」
- **多视图输出**：原始视图、通俗视图、对比视图
- **CLI 工具**：`import`、`translate`、`report`、`serve` 四个子命令
- **Web 界面**：Flask 应用，支持上传、翻译、对比、导出

## 技术栈

- Python 3.10+
- Click（CLI）
- Flask（Web）
- Pandas（数据处理）
- Ruff（代码规范）
- 规则引擎 + LLM 辅助（可选）

## 安装

### 环境要求

- Python 3.10 或更高版本
- pip 包管理器

### 步骤

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd expense-breakdown-summarizer
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **（可选）配置 LLM API**
   ```bash
   cp .env.example .env
   # 编辑 .env，填入您的 API key
   ```

## CLI 用法

### 全局选项

- `--version`：显示版本号
- `--help`：显示帮助信息

### import 子命令

导入费用数据 CSV，验证格式，输出导入结果摘要。

```bash
python -m src.cli import <输入文件>
```

**参数：**
- `输入文件`：CSV/Excel 文件路径

**示例：**
```bash
python -m src.cli import data/samples/sample_charges.csv
```

**输出示例：**
```
成功导入 19 条记录，总金额：1167.60 元
类别分布：西药费(1) 检查费(3) 手术费(1) ...
```

### translate 子命令

对输入的 CSV/Excel 文件进行通俗化翻译，输出含通俗说明的新 CSV。

```bash
python -m src.cli translate <输入文件> [选项]
```

**参数：**
- `输入文件`：CSV/Excel 文件路径

**选项：**
- `-o, --output <文件>`：指定输出文件路径（默认：控制台输出前 10 条）
- `--use-llm`：启用 LLM 翻译（需配置 API key）
- `--no-llm`：禁用 LLM 翻译，仅使用规则匹配（默认）

**示例：**
```bash
# 仅规则翻译，输出到文件
python -m src.cli translate data/samples/sample_charges.csv --output data/output/translated.csv --no-llm

# 启用 LLM 翻译
python -m src.cli translate data/samples/sample_charges.csv --output data/output/translated.csv --use-llm
```

**输出文件包含以下额外列：**
- `plain_description`：通俗说明
- `detected_category`：检测到的类别
- `confidence`：匹配置信度（0-100%）
- `match_type`：匹配类型（exact/fuzzy/category/unmatched）
- `translation_source`：翻译来源（rule/llm/manual）

### report 子命令

生成费用摘要文本报告。

```bash
python -m src.cli report <输入文件> [选项]
```

**参数：**
- `输入文件`：CSV/Excel 文件路径

**选项：**
- `-o, --output <文件>`：指定输出文件路径（默认：控制台输出）
- `--use-llm`：启用 LLM 翻译生成报告

**示例：**
```bash
python -m src.cli report data/samples/sample_charges.csv --output summary.txt
```

**报告格式：**
```
========================================
住院费用清单摘要报告
========================================
总记录数：19
总费用：1167.60 元
平均置信度：100.00%
LLM翻译项数：0

----------------------------------------
类别汇总（按金额降序）
----------------------------------------
西药费         560.00 元  ████████░░  47.96%
检查费         290.00 元  ████░░░░░░  24.84%
材料费         150.00 元  ██░░░░░░░░  12.85%
...

----------------------------------------
匹配类型统计
----------------------------------------
精确匹配       19 条  100.00%

----------------------------------------
待人工解释项目
----------------------------------------
（无）
```

### serve 子命令

启动 Flask Web 应用。

```bash
python -m src.cli serve [选项]
```

**选项：**
- `-h, --host <地址>`：绑定地址（默认：127.0.0.1）
- `-p, --port <端口>`：监听端口（默认：5000）

**示例：**
```bash
python -m src.cli serve --port 5001
```

启动后访问 http://localhost:5001

## Web 界面

### 上传文件

访问首页 http://localhost:5000，点击「选择 CSV 文件」上传住院费用清单。

**支持的输入格式：**

CSV 文件需包含以下字段：
- `item_name`（必填）：收费项目名称
- `total_price`（必填）：总金额
- `patient_id`（可选）：患者ID
- `date`（可选）：日期
- `item_code`（可选）：项目代码
- `category`（可选）：原始类别
- `unit_price`（可选）：单价
- `quantity`（可选）：数量

**示例 CSV：**
```csv
patient_id,date,item_code,item_name,category,unit_price,quantity,total_price
P001,2024-01-15,C001,西药费-抗菌药物-注射用头孢呋辛钠,西药费,56.00,10,560.00
P001,2024-01-15,C002,CT平扫,检查费,290.00,1,290.00
```

### 视图说明

上传后提供三个视图：

1. **原始视图**：显示原始费用明细表格，支持分页浏览
2. **通俗视图**：显示通俗化翻译结果，高亮未分类项目
3. **对比视图**：左右双列对比原始名称和通俗说明

### 导出功能

在主页或通俗视图页面可导出：
- **CSV 导出**：下载含通俗说明的翻译结果
- **报告导出**：下载文本格式摘要报告

## LLM API 配置

### 支持的 API

- **OpenAI**：GPT-3.5 / GPT-4
- **Anthropic Claude**：Claude 3 / Claude 3.5

### 配置步骤

1. 复制环境变量模板：
   ```bash
   cp .env.example .env
   ```

2. 编辑 `.env` 文件：
   ```bash
   # OpenAI 配置
   OPENAI_API_KEY=sk-xxxxx
   OPENAI_BASE_URL=https://api.openai.com/v1

   # Anthropic Claude 配置
   ANTHROPIC_API_KEY=sk-ant-xxxxx
   ```

3. 使用 `--use-llm` 参数启用 LLM 翻译：
   ```bash
   python -m src.cli translate data/samples/sample_charges.csv --use-llm
   ```

### 降级说明

- 无 API key 时自动降级为 mock 模式
- 未匹配项目返回「需人工解释」
- Web 界面默认使用规则匹配

## 示例

### 输入 vs 输出对比

| 原始项目名称 | 通俗说明 |
|------------|---------|
| 西药费-抗菌药物-注射用头孢呋辛钠 | 消炎吊针-抗生素-头孢类 |
| 诊疗费-三级护理 | 护理费用-普通级 |
| 检查费-彩色多普勒超声心动图 | 心脏彩超检查费 |
| 手术费-全身麻醉 | 手术费用-全麻 |
| 材料费-一次性注射器 | 一次性医疗耗材-注射器 |

### 运行示例

```bash
# 1. 导入数据
python -m src.cli import data/samples/sample_charges.csv
# 输出：成功导入 19 条记录，总金额：1167.60 元

# 2. 翻译数据
python -m src.cli translate data/samples/sample_charges.csv --output translated.csv --no-llm
# 输出：成功翻译 19 条记录，平均置信度：100.00%，精确匹配：19 条

# 3. 生成报告
python -m src.cli report data/samples/sample_charges.csv --output summary.txt
# 输出：报告已保存到 summary.txt

# 4. 启动 Web
python -m src.cli serve --port 5000
# 输出：* Running on http://127.0.0.1:5000
```

## 项目结构

```
expense-breakdown-summarizer/
├── bin/                    # CLI 入口脚本（Windows 直接运行）
├── data/
│   ├── samples/           # 示例数据
│   └── output/           # 输出目录
├── docs/                   # 文档
│   └── mapping_guide.md   # 映射表扩展指南
├── src/
│   ├── __init__.py
│   ├── cli.py             # Click CLI 主入口
│   ├── summarizer.py      # 主翻译引擎
│   ├── web.py             # Flask Web 应用
│   ├── data/              # 数据加载模块
│   │   └── load_charges.py
│   ├── mapping/           # 规则映射模块
│   │   ├── mapping_table.json  # 映射表（98条）
│   │   ├── category_rules.py   # 类别归类规则
│   │   └── rule_engine.py      # 规则匹配引擎
│   ├── llm/               # LLM 翻译模块
│   │   └── translator.py
│   └── tests/             # 单元测试
├── .env.example           # 环境变量模板
├── .gitignore
├── package.json
├── pyproject.toml
├── requirements.txt
└── README.md
```

## 映射表扩展

内置映射表覆盖 12 个类别：

- 西药费（抗生素、止痛药、护胃药等）
- 中药费（中成药、中草药）
- 诊疗费（护理费、手术费等）
- 检查费（检验费、影像检查费）
- 手术费
- 材料费
- 护理费
- 床位费
- 输血费
- 康复费
- 其他费用

详细扩展方法请参考 [docs/mapping_guide.md](docs/mapping_guide.md)。

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
