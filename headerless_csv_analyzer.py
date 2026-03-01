"""
headerless_csv_analyzer.py - Analyzes a CSV file without headers using the provided schema
"""
import os
import sys
import time
import json
import csv
import argparse
from collections import Counter, defaultdict

# Define the column names from the DDL schema
COLUMN_NAMES = [
    "id", "item_queue_id", "upc", "sku", "keycat", "poiid", 
    "keyval", "keyval_training", "site", "retailer_name", 
    "country_name", "data_source", "processed_time", 
    "match_status", "match_status_details", "status_update_time", 
    "scraping_method"
]

def main():
    """
    Analyze categories in a headerless CSV dataset using the provided schema.
    """
    start_time = time.time()
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Analyze categories in headerless CSV data.')
    parser.add_argument('--input', type=str, required=True, help='Path to input CSV file')
    parser.add_argument('--output', type=str, default='output', help='Path to output directory')
    parser.add_argument('--limit', type=int, default=None, help='Limit the number of rows to process')
    args = parser.parse_args()
    
    input_file = args.input
    output_dir = args.output
    row_limit = args.limit
    
    print(f"Starting analysis of headerless CSV...")
    print(f"Input file: {input_file}")
    print(f"Output directory: {output_dir}")
    if row_limit:
        print(f"Processing limited to {row_limit} rows")
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Define column indices
    keycat_index = COLUMN_NAMES.index("keycat")
    keyval_index = COLUMN_NAMES.index("keyval")
    
    # Statistics
    stats = {
        "total_rows": 0,
        "rows_with_keycat": 0,
        "rows_with_empty_keycat": 0,
        "rows_with_keycat_null": 0,
        "rows_with_keyval": 0,
        "unique_keycats": set(),
    }
    
    # Sample collection
    samples = {
        "with_keycat": [],
        "without_keycat": []
    }
    
    try:
        with open(input_file, 'r', encoding='utf-8', errors='replace') as f:
            # Create a CSV reader without header
            reader = csv.reader(f)
            
            # Process rows
            for i, row in enumerate(reader):
                if row_limit and i >= row_limit:
                    print(f"Reached row limit of {row_limit}")
                    break
                
                stats["total_rows"] += 1
                
                # Ensure row has enough columns
                if len(row) < len(COLUMN_NAMES):
                    row.extend([''] * (len(COLUMN_NAMES) - len(row)))
                
                # Check keycat value
                keycat_value = row[keycat_index] if keycat_index < len(row) else ""
                
                if keycat_value and keycat_value.lower() not in ('nan', 'null', 'none'):
                    stats["rows_with_keycat"] += 1
                    stats["unique_keycats"].add(keycat_value)
                    
                    # Collect sample row with keycat
                    if len(samples["with_keycat"]) < 5:
                        sample_row = dict(zip(COLUMN_NAMES, row))
                        # Truncate the JSON for readability
                        sample_row["keyval"] = sample_row["keyval"][:200] + "..." if sample_row["keyval"] else ""
                        samples["with_keycat"].append({
                            "row_number": i + 1,
                            "sample": sample_row 
                        })
                elif not keycat_value or keycat_value.strip() == "":
                    stats["rows_with_empty_keycat"] += 1
                elif keycat_value.lower() in ('nan', 'null', 'none'):
                    stats["rows_with_keycat_null"] += 1
                
                # Check if keyval exists
                keyval_value = row[keyval_index] if keyval_index < len(row) else ""
                if keyval_value and keyval_value.strip() not in ('', '[]', '{}', 'null', 'nan'):
                    stats["rows_with_keyval"] += 1
                
                # Collect sample row without keycat
                if not keycat_value or keycat_value.lower() in ('nan', 'null', 'none'):
                    if len(samples["without_keycat"]) < 5:
                        sample_row = dict(zip(COLUMN_NAMES, row))
                        # Truncate the JSON for readability
                        sample_row["keyval"] = sample_row["keyval"][:200] + "..." if sample_row["keyval"] else ""
                        samples["without_keycat"].append({
                            "row_number": i + 1,
                            "sample": sample_row
                        })
                
                # Print progress
                if i % 10000 == 0 and i > 0:
                    print(f"Processed {i} rows, found {len(stats['unique_keycats'])} unique keycat values")
    
    except FileNotFoundError:
        print(f"Error: File not found at {input_file}")
        return
    except Exception as e:
        print(f"Error processing file: {str(e)}")
        return
    
    # Prepare report
    report = {
        "summary": {
            "total_rows_processed": stats["total_rows"],
            "rows_with_keycat": stats["rows_with_keycat"],
            "rows_with_empty_keycat": stats["rows_with_empty_keycat"],
            "rows_with_keycat_null": stats["rows_with_keycat_null"],
            "rows_with_keyval": stats["rows_with_keyval"],
            "unique_keycats": len(stats["unique_keycats"])
        },
        "top_keycat_values": sorted(list(stats["unique_keycats"]))[:50],
        "samples": samples
    }
    
    # Save the report
    report_path = os.path.join(output_dir, "headerless_csv_analysis.json")
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    print("\nHeaderless CSV Analysis Complete!")
    print(f"Total rows processed: {stats['total_rows']}")
    print(f"Rows with keycat values: {stats['rows_with_keycat']} ({stats['rows_with_keycat']/stats['total_rows']*100:.1f}%)")
    print(f"Rows with empty keycat: {stats['rows_with_empty_keycat']} ({stats['rows_with_empty_keycat']/stats['total_rows']*100:.1f}%)")
    print(f"Rows with null-like keycat: {stats['rows_with_keycat_null']} ({stats['rows_with_keycat_null']/stats['total_rows']*100:.1f}%)")
    print(f"Rows with keyval data: {stats['rows_with_keyval']} ({stats['rows_with_keyval']/stats['total_rows']*100:.1f}%)")
    print(f"Unique keycat values: {len(stats['unique_keycats'])}")
    
    if stats["unique_keycats"]:
        print("\nSample keycat values:")
        for value in sorted(list(stats["unique_keycats"]))[:10]:
            print(f"  - {value}")
    
    print(f"\nDetailed report saved to: {report_path}")
    
    end_time = time.time()
    print(f"Analysis completed in {end_time - start_time:.2f} seconds")

if __name__ == "__main__":
    main()
