"""
config.py - Configuration settings for the schema standardization project
"""
import os

# Project base directory (parent directory of this file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Input/output paths
INPUT_FILE_PATH = os.path.join(BASE_DIR, 'input', 'processed_item_queue.csv')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
SCHEMA_DIR = os.path.join(OUTPUT_DIR, 'schemas')

# Data processing settings
CHUNK_SIZE = 10000  # Number of rows to process at once
JSON_COLUMN_NAME = 'product_data'  # Name of the column containing JSON data
CATEGORY_FIELD = 'category'  # Primary field for category information
FALLBACK_CATEGORY_FIELDS = ['keycat', 'product_type', 'department', 'product_category']

# Schema generation settings
SAMPLE_LIMIT_PER_CATEGORY = 500  # Maximum sample size per category
MIN_ATTRIBUTE_FREQUENCY = 0.1  # Minimum frequency for attribute inclusion (0-1)
ATTRIBUTE_REQUIRED_THRESHOLD = 0.7  # Frequency threshold for marking attribute as required

# Create output directories if they don't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(SCHEMA_DIR, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'input'), exist_ok=True)
