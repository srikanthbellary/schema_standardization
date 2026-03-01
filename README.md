# Schema Standardization

A powerful tool for analyzing retail product data and automatically generating standardized JSON schemas based on product categories. This project extracts structured data from large CSV files containing embedded JSON, analyzes attribute patterns, and produces validated schema definitions for downstream data processing.

## Overview

The Schema Standardization project is designed to:

1. **Process Large Datasets** - Efficiently handle large CSV files with embedded JSON data using chunked processing (configurable batch sizes).

2. **Extract Product Information** - Automatically extract product data, categories, and attributes from complex data structures.

3. **Analyze Attribute Patterns** - Identify common attributes across products within the same category and track their data types and frequencies.

4. **Generate Schemas** - Automatically create JSON schema files for each product category based on the analyzed attributes.

5. **Track Statistics** - Provide detailed statistics about the processed data including category distribution, attribute frequency, and data quality metrics.

## Key Features

- **Chunked Processing**: Processes CSV files in configurable chunks to handle large datasets efficiently
- **JSON Extraction**: Extracts and parses JSON data embedded within CSV columns
- **Category Analysis**: Automatically identifies product categories and groups products by category
- **Attribute Frequency Tracking**: Tracks which attributes appear in each category and how frequently
- **Type Detection**: Automatically determines attribute types (string, integer, float, boolean, etc.)
- **Comprehensive Statistics**: Generates detailed reports on categories, attributes, and data quality
- **Configurable Pipeline**: Easy-to-customize configuration for different data sources

## Installation and Setup

### Prerequisites

- Python 3.8 or higher
- pip package manager

### 1. Clone the repository

```bash
git clone https://github.com/srikanthbellary/schema_standardization.git
cd schema_standardization
```

### 2. Create and activate a virtual environment

**On Windows:**
```bash
python -m venv schema_env
schema_env\Scripts\activate
```

**On macOS/Linux:**
```bash
python -m venv schema_env
source schema_env/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Verify installation

```bash
python main.py --help
```

## Configuration

Edit `config.py` to customize the pipeline for your data:

```python
# Input/output paths
INPUT_FILE_PATH = 'input/processed_item_queue.csv'  # Path to your input CSV
OUTPUT_DIR = 'output'                                # Output directory for schemas
SCHEMA_DIR = 'output/schemas'                        # Subdirectory for schema files

# Data processing settings
CHUNK_SIZE = 10000                          # Number of rows to process per batch
JSON_COLUMN_NAME = 'product_data'          # Name of CSV column with JSON data
CATEGORY_FIELD = 'category'                # Primary category field
FALLBACK_CATEGORY_FIELDS = [               # Alternative category fields
    'keycat', 'product_type', 'department', 'product_category'
]

# Schema generation settings
SAMPLE_LIMIT_PER_CATEGORY = 500            # Maximum sample size per category
MIN_ATTRIBUTE_FREQUENCY = 0.1              # Min frequency for attribute inclusion (0-1)
ATTRIBUTE_REQUIRED_THRESHOLD = 0.7         # Frequency threshold for "required" attributes
```

## Usage

### Basic Usage

Run the schema standardization pipeline with default configuration:

```bash
python main.py
```

### With Custom Paths

Override configuration options via command line:

```bash
python main.py --input data/my_products.csv --output results --json-column product_attributes
```

### Command Line Options

```
--input INPUT               Path to input CSV file (default: from config.py)
--output OUTPUT             Path to output directory (default: from config.py)
--json-column JSON_COLUMN   Name of column containing JSON data (default: from config.py)
```

## Output Files

The pipeline generates several output files in the output directory:

### Schemas
- **`output/schemas/<category>_schema.json`** - JSON schema for each product category

### Analysis Reports
- **`output/category_analysis.json`** - Category frequency and statistics
- **`output/category_statistics.json`** - Top categories and product counts
- **`output/headerless_csv_analysis.json`** - Analysis of the input data structure
- **`output/schema_generation_summary.json`** - Summary of generation process

## Project Structure

```
schema_standardization/
├── main.py                          # Main pipeline script
├── config.py                        # Configuration settings
├── requirements.txt                 # Python dependencies
├── .gitignore                       # Git ignore rules
├── README.md                        # This file
│
├── input/                           # Input data directory (Git ignored)
│   └── processed_item_queue.csv    # Your input CSV file
│
├── output/                          # Generated output (Git ignored)
│   ├── schemas/                    # Generated schema files
│   ├── category_analysis.json
│   ├── category_statistics.json
│   └── schema_generation_summary.json
│
└── src/                            # Source code
    ├── data_processing/
    │   ├── csv_reader.py           # Large CSV file reader with chunking
    │   ├── json_extractor.py       # JSON extraction and parsing
    │   └── __init__.py
    │
    ├── schema_generation/
    │   ├── category_analyzer.py    # Category analysis and schema building
    │   └── __init__.py
    │
    └── utils/
        ├── helpers.py              # Utility functions (JSON save, etc.)
        └── __init__.py
```

## Input Data Format

The tool expects a CSV file with at least the following structure:

```csv
column1, column2, ..., category_column, ..., json_column
value1,  value2,  ..., Electronics,    ..., [{"attr1": "value1", "attr2": 123}]
```

Where:
- `json_column` contains valid JSON data (usually a list of objects)
- `category_column` contains category information
- Other columns are passed through

## Output Schema Format

Generated schemas follow this structure:

```json
{
  "category": "Electronics",
  "sample_size": 450,
  "attributes": {
    "product_name": {
      "type": "string",
      "frequency": 0.98,
      "samples": ["iPhone 14", "Samsung Galaxy", ...]
    },
    "price": {
      "type": "number",
      "frequency": 0.95,
      "samples": [999.99, 599.99, ...]
    },
    ...
  }
}
```

## Key Modules

### csv_reader.py
Efficiently reads large CSV files in configurable chunks:
```python
from src.data_processing.csv_reader import LargeCSVReader

reader = LargeCSVReader('data.csv', chunk_size=10000)
for chunk in reader.read_chunks():
    process(chunk)
```

### json_extractor.py
Extracts and parses JSON from CSV columns:
```python
from src.data_processing.json_extractor import JSONExtractor

extractor = JSONExtractor(column_name='product_data')
json_data = extractor.extract_json(row)
category = extractor.extract_category(row, json_data, category_field)
```

### category_analyzer.py
Analyzes products by category and builds schemas:
```python
from src.schema_generation.category_analyzer import CategoryAnalyzer

analyzer = CategoryAnalyzer(sample_limit=500)
analyzer.add_product(category, attributes)
analyzer.save_category_schemas(output_dir)
```

## Requirements

All dependencies are listed in `requirements.txt`. Main packages include:

- **pandas** - Data manipulation and CSV processing
- **numpy** - Numerical operations
- **tqdm** - Progress bars

Install all requirements with:
```bash
pip install -r requirements.txt
```

## Performance Considerations

- **Chunk Size**: Adjust `CHUNK_SIZE` in config based on available memory. Larger chunks are faster but use more RAM.
- **Sample Limit**: Increase `SAMPLE_LIMIT_PER_CATEGORY` if you want more comprehensive statistics (uses more memory).
- **Frequency Threshold**: Adjust `MIN_ATTRIBUTE_FREQUENCY` to filter out rare attributes and reduce schema complexity.

## Troubleshooting

### Input File Not Found
```
Error: Input file not found at input/processed_item_queue.csv
```
**Solution**: Place your CSV file at the configured path or use `--input` to specify a custom location.

### JSON Column Not Found
Ensure the `json_column` configuration matches an actual column name in your CSV file. You can verify columns by checking the "Sample column names" output at startup.

### Out of Memory
If processing large files causes memory issues:
1. Reduce `CHUNK_SIZE` in config.py
2. Reduce `SAMPLE_LIMIT_PER_CATEGORY`
3. Split your input CSV into smaller files and process separately

### Missing Categories
Check the `CATEGORY_FIELD` and `FALLBACK_CATEGORY_FIELDS` in config.py to ensure they match your data structure.

## Integration with Enhanced Schema Application

This project generates schemas that can be used with the [**enhanced-schema-application**](https://github.com/srikanthbellary/enhanced-schema-application) project for data standardization and validation.

1. Generate schemas using this project: `python main.py`
2. Copy the generated schemas from `output/schemas/` to the enhanced application
3. Run the enhanced application to apply schemas to product data

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improved-analysis`)
3. Make your changes with descriptive commits
4. Ensure your code follows the project style
5. Push to your branch (`git push origin feature/improved-analysis`)
6. Open a Pull Request

## Support

For issues, questions, or suggestions:
1. Check existing issues in the repository
2. Review the troubleshooting section above
3. Create a detailed issue with sample data (without sensitive information)

## License

This project is part of the Retail Data Processing suite. See LICENSE file for details.

---

**Need schemas for your retail product data?** This tool automates the schema generation process, saving time and ensuring consistency across your data pipeline!
