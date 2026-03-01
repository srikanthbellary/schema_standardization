"""
main.py - Main script for the schema standardization project
"""
import os
import time
import argparse
from typing import Dict, List, Any
from collections import Counter

# Import configuration
import config

# Import modules
from src.data_processing.csv_reader import LargeCSVReader
from src.data_processing.json_extractor import JSONExtractor
from src.schema_generation.category_analyzer import CategoryAnalyzer
from src.utils.helpers import save_json

def main():
    """
    Main function to run the schema standardization pipeline.
    """
    start_time = time.time()
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Standardize schemas for retail product data.')
    parser.add_argument('--input', type=str, help='Path to input CSV file')
    parser.add_argument('--output', type=str, help='Path to output directory')
    parser.add_argument('--json-column', type=str, help='Name of column containing JSON data')
    args = parser.parse_args()
    
    # Override config with command line arguments if provided
    input_file = args.input or config.INPUT_FILE_PATH
    output_dir = args.output or config.SCHEMA_DIR
    json_column = args.json_column or config.JSON_COLUMN_NAME
    
    print(f"Starting schema standardization process...")
    print(f"Input file: {input_file}")
    print(f"Output directory: {output_dir}")
    print(f"JSON column: {json_column}")
    
    # Initialize the CSV reader
    try:
        csv_reader = LargeCSVReader(input_file, config.CHUNK_SIZE)
        print(f"CSV file loaded successfully.")
    except FileNotFoundError:
        print(f"Error: Input file not found at {input_file}")
        print(f"Please place your input CSV file at this location or specify a different path with --input")
        return
    
    # Initialize the JSON extractor
    json_extractor = JSONExtractor(json_column)
    
    # Initialize the category analyzer
    category_analyzer = CategoryAnalyzer(config.SAMPLE_LIMIT_PER_CATEGORY)
    
    # Track statistics
    total_rows = 0
    processed_rows = 0
    error_rows = 0
    extracted_json_count = 0
    category_counter = Counter()
    missing_category_count = 0
    
    print(f"Processing CSV file in chunks of {config.CHUNK_SIZE} rows...")
    
    # Process the first chunk to get a sense of the data
    first_chunk = None
    for chunk in csv_reader.read_chunks():
        first_chunk = chunk
        break
    
    if first_chunk:
        print(f"Sample column names: {list(first_chunk[0].keys())}")
        print(f"First row sample: {first_chunk[0]}")
    
    # Process the CSV file in chunks
    for i, chunk in enumerate(csv_reader.read_chunks()):
        chunk_start_time = time.time()
        chunk_size = len(chunk)
        total_rows += chunk_size
        
        print(f"Processing chunk {i+1} ({chunk_size} rows)...")
        
        # Process each row in the chunk
        chunk_processed = 0
        chunk_errors = 0
        chunk_missing_category = 0
        
        for row in chunk:
            try:
                # Extract JSON data
                json_data = json_extractor.extract_json(row)
                
                if not json_data:
                    error_rows += 1
                    chunk_errors += 1
                    continue
                
                extracted_json_count += 1
                
                # Extract category
                category = json_extractor.extract_category(
                    row, 
                    json_data, 
                    config.CATEGORY_FIELD, 
                    config.FALLBACK_CATEGORY_FIELDS
                )
                
                if not category:
                    missing_category_count += 1
                    chunk_missing_category += 1
                    continue
                
                # Track category frequency
                category_counter[category] += 1
                
                # Extract attributes
                attributes = json_extractor.extract_attributes(json_data)
                
                if not attributes:
                    error_rows += 1
                    chunk_errors += 1
                    continue
                
                # Add to category analyzer
                category_analyzer.add_product(category, attributes)
                processed_rows += 1
                chunk_processed += 1
                
            except Exception as e:
                error_rows += 1
                chunk_errors += 1
                print(f"Error processing row: {str(e)[:100]}...")
                continue
        
        chunk_end_time = time.time()
        chunk_duration = chunk_end_time - chunk_start_time
        
        print(f"Chunk {i+1} processed in {chunk_duration:.2f} seconds")
        print(f"  - Processed: {chunk_processed} rows")
        print(f"  - Errors: {chunk_errors} rows")
        print(f"  - Missing category: {chunk_missing_category} rows")
        
        # Show current progress after each chunk
        if total_rows > 0:
            print(f"Overall progress: {processed_rows}/{total_rows} rows processed ({processed_rows/total_rows*100:.1f}%)")
            print(f"Unique categories found so far: {len(category_counter)}")
    
    # Generate schemas for each category
    print(f"\nGenerating standardized schemas for {len(category_analyzer.categories)} categories...")
    category_analyzer.save_category_schemas(output_dir)
    
    # Generate a summary of all categories
    categories_summary = []
    
    print("Top 20 categories by frequency:")
    for category, count in category_counter.most_common(20):
        schema = category_analyzer.build_category_schema(category)
        
        # Add to summary
        categories_summary.append({
            "category": category,
            "product_count": count,
            "sample_size": len(category_analyzer.category_samples.get(category, [])),
            "attribute_count": len(schema.get("attributes", {})),
        })
        
        print(f"  - {category}: {count} products, {len(schema.get('attributes', {}))} attributes")
    
    save_json(categories_summary, os.path.join(output_dir, "categories_summary.json"))
    
    # Save all category counts
    category_stats = {
        "categories": {category: count for category, count in category_counter.most_common()},
        "total_products": sum(category_counter.values()),
        "total_categories": len(category_counter)
    }
    save_json(category_stats, os.path.join(output_dir, "category_statistics.json"))
    
    # Print summary statistics
    end_time = time.time()
    total_duration = end_time - start_time
    
    print("\nSchema standardization complete!")
    print(f"Total rows processed: {total_rows}")
    print(f"Successfully processed rows: {processed_rows}")
    print(f"Rows with JSON extracted: {extracted_json_count}")
    print(f"Rows missing category: {missing_category_count}")
    print(f"Error rows: {error_rows}")
    print(f"Unique categories identified: {len(category_analyzer.categories)}")
    print(f"Schemas generated in: {output_dir}")
    print(f"Total processing time: {total_duration:.2f} seconds")

if __name__ == "__main__":
    main()
