# Hospital Expense Breakdown Summarizer

Translates standard HIS charge item names (e.g., "Western Medicine-Antibiotics- Cefuroxime Sodium for Injection") into patient-readable plain Chinese (e.g., "Anti-inflammatory IV-Antibiotics-Cephalosporin").

## Features

- **Rule Mapping**: Built-in 98 common charge item mapping rules, supporting exact and fuzzy matching
- **LLM-Assisted Translation**: Optional integration with OpenAI/Claude API for intelligent translation of unmatched items
- **Fallback Strategy**: Rules first → LLM translation → Mark as "requires manual explanation"
- **Multi-View Output**: Original view, plain view, comparison view
- **CLI Tool**: Four subcommands: `import`, `translate`, `report`, `serve`
- **Web Interface**: Flask application supporting upload, translation, comparison, and export

## Tech Stack

- Python 3.10+
- Click (CLI)
- Flask (Web)
- Pandas (Data Processing)
- Ruff (Code Linting)
- Rule Engine + LLM Assistance (optional)

## Installation

### Requirements

- Python 3.10 or higher
- pip package manager

### Steps

1. **Clone the project**
   ```bash
   git clone <repository-url>
   cd expense-breakdown-summarizer
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **(Optional) Configure LLM API**
   ```bash
   cp .env.example .env
   # Edit .env and add your API key
   ```

## CLI Usage

### Global Options

- `--version`: Show version number
- `--help`: Show help information

### import Subcommand

Import expense data CSV, validate format, output import summary.

```bash
python -m src.cli import <input_file>
```

**Parameters:**
- `input_file`: CSV/Excel file path

**Example:**
```bash
python -m src.cli import data/samples/sample_charges.csv
```

**Sample Output:**
```
Successfully imported 19 records, total amount: 1167.60 yuan
Category distribution: Western Medicine(1) Examination Fee(3) Surgery Fee(1) ...
```

### translate Subcommand

Translate input CSV/Excel file into plain language, output new CSV with plain descriptions.

```bash
python -m src.cli translate <input_file> [options]
```

**Parameters:**
- `input_file`: CSV/Excel file path

**Options:**
- `-o, --output <file>`: Specify output file path (default: console output first 10 items)
- `--use-llm`: Enable LLM translation (requires API key configuration)
- `--no-llm`: Disable LLM translation, rules only (default)

**Examples:**
```bash
# Rule-only translation, output to file
python -m src.cli translate data/samples/sample_charges.csv --output data/output/translated.csv --no-llm

# Enable LLM translation
python -m src.cli translate data/samples/sample_charges.csv --output data/output/translated.csv --use-llm
```

**Output file contains additional columns:**
- `plain_description`: Plain language description
- `detected_category`: Detected category
- `confidence`: Match confidence (0-100%)
- `match_type`: Match type (exact/fuzzy/category/unmatched)
- `translation_source`: Translation source (rule/llm/manual)

### report Subcommand

Generate expense summary text report.

```bash
python -m src.cli report <input_file> [options]
```

**Parameters:**
- `input_file`: CSV/Excel file path

**Options:**
- `-o, --output <file>`: Specify output file path (default: console output)
- `--use-llm`: Enable LLM translation for report generation

**Example:**
```bash
python -m src.cli report data/samples/sample_charges.csv --output summary.txt
```

**Report Format:**
```
========================================
Hospital Expense Breakdown Summary Report
========================================
Total records: 19
Total expense: 1167.60 yuan
Average confidence: 100.00%
LLM translated items: 0

----------------------------------------
Category Summary (by amount, descending)
----------------------------------------
Western Medicine      560.00 yuan  ████████░░  47.96%
Examination Fee      290.00 yuan  ████░░░░░░  24.84%
Materials Fee        150.00 yuan  ██░░░░░░░░  12.85%
...

----------------------------------------
Match Type Statistics
----------------------------------------
Exact match          19 items  100.00%

----------------------------------------
Items Requiring Manual Explanation
----------------------------------------
(None)
```

### serve Subcommand

Start Flask Web application.

```bash
python -m src.cli serve [options]
```

**Options:**
- `-h, --host <address>`: Bind address (default: 127.0.0.1)
- `-p, --port <port>`: Listen port (default: 5000)

**Example:**
```bash
python -m src.cli serve --port 5001
```

Access http://localhost:5001 after startup

## Web Interface

### File Upload

Access the homepage at http://localhost:5000, click "Select CSV File" to upload hospital expense breakdown.

**Supported Input Format:**

CSV file must contain the following fields:
- `item_name` (required): Charge item name
- `total_price` (required): Total amount
- `patient_id` (optional): Patient ID
- `date` (optional): Date
- `item_code` (optional): Item code
- `category` (optional): Original category
- `unit_price` (optional): Unit price
- `quantity` (optional): Quantity

**Sample CSV:**
```csv
patient_id,date,item_code,item_name,category,unit_price,quantity,total_price
P001,2024-01-15,C001,Western Medicine-Antibiotics-Cefuroxime Sodium for Injection,Western Medicine,56.00,10,560.00
P001,2024-01-15,C002,CT Plain Scan,Examination Fee,290.00,1,290.00
```

### View Descriptions

After upload, three views are available:

1. **Original View**: Display original expense details table with pagination
2. **Plain View**: Display plain language translation results, highlight unclassified items
3. **Comparison View**: Side-by-side comparison of original names and plain descriptions

### Export Functions

From the homepage or plain view page, you can export:
- **CSV Export**: Download translation results with plain descriptions
- **Report Export**: Download text-format summary report

## LLM API Configuration

### Supported APIs

- **OpenAI**: GPT-3.5 / GPT-4
- **Anthropic Claude**: Claude 3 / Claude 3.5

### Configuration Steps

1. Copy environment variable template:
   ```bash
   cp .env.example .env
   ```

2. Edit the `.env` file:
   ```bash
   # OpenAI Configuration
   OPENAI_API_KEY=sk-xxxxx
   OPENAI_BASE_URL=https://api.openai.com/v1

   # Anthropic Claude Configuration
   ANTHROPIC_API_KEY=sk-ant-xxxxx
   ```

3. Use `--use-llm` parameter to enable LLM translation:
   ```bash
   python -m src.cli translate data/samples/sample_charges.csv --use-llm
   ```

### Fallback Behavior

- Without API key: automatically falls back to mock mode
- Unmatched items return "Requires manual explanation"
- Web interface uses rule matching by default

## Examples

### Input vs Output Comparison

| Original Item Name | Plain Description |
|------------|---------|
| Western Medicine-Antibiotics-Cefuroxime Sodium for Injection | Anti-inflammatory IV-Antibiotics-Cephalosporin |
| Medical Service-Grade III Nursing | Nursing Fee-General Grade |
| Examination Fee-Echocardiography | Heart Color Doppler Examination Fee |
| Surgery Fee-General Anesthesia | Surgery Fee-General Anesthesia |
| Materials Fee-Disposable Syringe | Disposable Medical Consumable-Syringe |

### Running Examples

```bash
# 1. Import data
python -m src.cli import data/samples/sample_charges.csv
# Output: Successfully imported 19 records, total amount: 1167.60 yuan

# 2. Translate data
python -m src.cli translate data/samples/sample_charges.csv --output translated.csv --no-llm
# Output: Successfully translated 19 records, average confidence: 100.00%, exact match: 19 items

# 3. Generate report
python -m src.cli report data/samples/sample_charges.csv --output summary.txt
# Output: Report saved to summary.txt

# 4. Start Web
python -m src.cli serve --port 5000
# Output: * Running on http://127.0.0.1:5000
```

## Project Structure

```
expense-breakdown-summarizer/
├── bin/                    # CLI entry script (Windows direct run)
├── data/
│   ├── samples/           # Sample data
│   └── output/           # Output directory
├── docs/                   # Documentation
│   └── mapping_guide.md   # Mapping table extension guide
├── src/
│   ├── __init__.py
│   ├── cli.py             # Click CLI main entry
│   ├── summarizer.py      # Main translation engine
│   ├── web.py             # Flask Web application
│   ├── data/              # Data loading module
│   │   └── load_charges.py
│   ├── mapping/           # Rule mapping module
│   │   ├── mapping_table.json  # Mapping table (98 items)
│   │   ├── category_rules.py   # Category classification rules
│   │   └── rule_engine.py      # Rule matching engine
│   ├── llm/               # LLM translation module
│   │   └── translator.py
│   └── tests/             # Unit tests
├── .env.example           # Environment variable template
├── .gitignore
├── package.json
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Mapping Table Extension

Built-in mapping table covers 12 categories:

- Western Medicine (antibiotics, painkillers, stomach medications, etc.)
- Chinese Medicine (patent medicine, herbal medicine)
- Medical Service (nursing fees, surgery fees, etc.)
- Examination Fee (lab fees, imaging fees)
- Surgery Fee
- Materials Fee
- Nursing Fee
- Bed Fee
- Blood Transfusion Fee
- Rehabilitation Fee
- Other Expenses

For detailed extension methods, see [docs/mapping_guide.md](docs/mapping_guide.md).

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
