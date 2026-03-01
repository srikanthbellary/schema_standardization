"""
analyze_categories.py - Quick script to analyze categories in the dataset
"""
import os
import time
import argparse
from collections import Counter
from typing import Dict, List, Any, Set

# Import configuration
import config

# Import modules
from src.data_processing.csv_reader import LargeCSVReader
from src.data_processing.json_extractor import JSONExtractor
from src.utils.helpers import save_json

def main():
    """
    Analyze categories in the dataset and generate a report.
    """
    start_time = time.time()
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Analyze categories in retail product data.')
    parser.add_argument('--input', type=str, help='Path to input CSV file')
    parser.add_argument('--output', type=str, help='Path to output directory')
    parser.add_argument('--limit', type=int, default=None, help='Limit the number of rows to process')
    args = parser.parse_args()
    
    # Override config with command line arguments if provided
    input_file = args.input or config.INPUT_FILE_PATH
    output_dir = args.output or config.OUTPUT_DIR
    row_limit = args.limit
    
    print(f"Starting category analysis...")
    print(f"Input file: {input_file}")
    print(f"Output directory: {output_dir}")
    if row_limit:
        print(f"Processing limited to {row_limit} rows")
    
    # Initialize the CSV reader
    try:
        csv_reader = LargeCSVReader(input_file, config.CHUNK_SIZE)
        print(f"CSV file loaded successfully.")
    except FileNotFoundError:
        print(f"Error: Input file not found at {input_file}")
        return
    
    # Initialize the JSON extractor
    json_extractor = JSONExtractor(config.JSON_COLUMN_NAME)
    
    # Track category statistics
    category_counter = Counter()
    json_categories = Counter()
    csv_categories = Counter()
    fallback_categories = Counter()
    rows_processed = 0
    
    # Process the CSV file in chunks
    for chunk in csv_reader.read_chunks():
        for row in chunk:
            try:
                rows_processed += 1
                
                # Check for limit
                if row_limit and rows_processed > row_limit:
                    break
                
                # Track direct CSV category
                if config.CATEGORY_FIELD in row and row[config.CATEGORY_FIELD] and row[config.CATEGORY_FIELD] not in ('', 'null', 'NaN'):
                    csv_categories[row[config.CATEGORY_FIELD]] += 1
                
                # Extract JSON data
                json_data = json_extractor.extract_json(row)
                if not json_data:
                    continue
                
                # Check each fallback field
                category_found = False
                for field in config.FALLBACK_CATEGORY_FIELDS:
                    if field in json_data and json_data[field]:
                        fallback_categories[field] += 1
                        json_categories[str(json_data[field])] += 1
                        category_found = True
                
                # Get the final category using our normal process
                category = json_extractor.extract_category(
                    row, 
                    json_data, 
                    config.CATEGORY_FIELD, 
                    config.FALLBACK_CATEGORY_FIELDS
                )
                
                if category:
                    category_counter[category] += 1
            
            except Exception as e:
                continue
        
        # Print progress
        print(f"Processed {rows_processed} rows, found {len(category_counter)} unique categories")
        
        # Check for limit after each chunk
        if row_limit and rows_processed >= row_limit:
            print(f"Reached row limit of {row_limit}")
            break
    
    # Generate the report
    report = {
        "total_rows_processed": rows_processed,
        "unique_categories": len(category_counter),
        "top_categories": category_counter.most_common(50),
        "category_sources": {
            "csv_keycat": len(csv_categories),
            "json_fields": {field: count for field, count in fallback_categories.items()},
        },
        "category_distribution": {
            "categories_with_1_product": sum(1 for count in category_counter.values() if count == 1),
            "categories_with_2_5_products": sum(1 for count in category_counter.values() if 2 <= count <= 5),
            "categories_with_6_20_products": sum(1 for count in category_counter.values() if 6 <= count <= 20),
            "categories_with_21_100_products": sum(1 for count in category_counter.values() if 21 <= count <= 100),
            "categories_with_over_100_products": sum(1 for count in category_counter.values() if count > 100),
        }
    }
    
    # Save the report
    os.makedirs(output_dir, exist_ok=True)
    save_json(report, os.path.join(output_dir, "category_analysis.json"))
    
    # Print summary
    print("\nCategory Analysis Complete!")
    print(f"Total rows processed: {rows_processed}")
    print(f"Unique categories found: {len(category_counter)}")
    print(f"Top 10 categories:")
    for category, count in category_counter.most_common(10):
        print(f"  - {category}: {count} products")
    
    print(f"\nCategory sources:")
    print(f"  - Direct from keycat column: {len(csv_categories)}")
    for field, count in fallback_categories.items():
        print(f"  - From JSON {field} field: {count}")
    
    print(f"\nCategory distribution:")
    for label, count in report["category_distribution"].items():
        print(f"  - {label}: {count}")
    
    print(f"\nFull report saved to: {os.path.join(output_dir, 'category_analysis.json')}")
    
    end_time = time.time()
    print(f"Analysis completed in {end_time - start_time:.2f} seconds")

if __name__ == "__main__":
    main()
