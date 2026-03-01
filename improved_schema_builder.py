"""
improved_schema_builder.py - Generate standardized schemas from headerless CSV with embedded JSON
using the specialized extraction approach from special_csv_processor.py
"""
import os
import re
import json
import logging
import argparse
from collections import Counter, defaultdict
from tqdm import tqdm

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def clean_attribute_name(name):
    """Clean and normalize an attribute name"""
    if not name:
        return ""
        
    # Convert to lowercase
    name = str(name).lower()
    
    # Remove special characters but keep spaces
    name = re.sub(r'[^\w\s]', ' ', name)
    
    # Replace underscores with spaces
    name = name.replace('_', ' ')
    
    # Remove extra whitespace
    name = re.sub(r'\s+', ' ', name).strip()
    
    return name

def extract_json_from_line(line):
    """
    Extract and fix JSON from a line of CSV
    
    Parameters:
    -----------
    line : str
        Line from CSV file
    
    Returns:
    --------
    tuple
        (json_data, category, upc, sku, retailer, country)
    """
    # Find the JSON part - it's likely to be between "[{" and "}]"
    json_part = ""
    category = ""
    upc = ""
    sku = ""
    retailer = ""
    country = ""
    
    # Find the parts that are likely to contain the JSON
    # In the samples provided, JSON starts with "[{" and ends with "}]"
    json_start = line.find('[{')
    if json_start >= 0:
        # Look for the ending
        json_end = line.find('}]', json_start)
        if json_end >= 0:
            # Extract the JSON part
            json_part = line[json_start:json_end+2]
            
            # The rest of the line might contain other fields
            before_json = line[:json_start].strip()
            after_json = line[json_end+2:].strip()
            
            # Split the before part by commas (carefully)
            before_parts = []
            current = ""
            in_quotes = False
            
            for char in before_json:
                if char == '"':
                    in_quotes = not in_quotes
                if char == ',' and not in_quotes:
                    before_parts.append(current.strip())
                    current = ""
                else:
                    current += char
            
            if current:
                before_parts.append(current.strip())
            
            # Extract UPC, SKU, category
            if len(before_parts) >= 5:  # Assuming standard format
                upc = before_parts[2].strip('"') if before_parts[2] else ""
                sku = before_parts[3].strip('"') if before_parts[3] else ""
                category = before_parts[4].strip('"') if before_parts[4] else ""
            
            # Split the after part by commas
            after_parts = []
            current = ""
            in_quotes = False
            
            for char in after_json:
                if char == '"':
                    in_quotes = not in_quotes
                if char == ',' and not in_quotes:
                    after_parts.append(current.strip())
                    current = ""
                else:
                    current += char
            
            if current:
                after_parts.append(current.strip())
            
            # Extract retailer and country
            if len(after_parts) >= 3:  # Assuming standard format
                retailer = after_parts[1].strip('"') if after_parts[1] else ""
                country = after_parts[2].strip('"') if after_parts[2] else ""
    
    # Clean up the JSON part - it has extra quoting
    if json_part:
        # Replace single-quoted double quotes with just double quotes
        json_part = json_part.replace('\'"', '"').replace('"\'', '"')
        
        # Replace escaped quotes
        json_part = json_part.replace('\\"', '"')
        
        # Replace special PostgreSQL export artifacts
        json_part = json_part.replace("'{", "{").replace("}'", "}")
    
    return (json_part, category, upc, sku, retailer, country)

def parse_json(json_str):
    """
    Parse the JSON string using multiple methods
    
    Parameters:
    -----------
    json_str : str
        JSON string
    
    Returns:
    --------
    dict
        Parsed JSON data
    """
    if not json_str:
        return None
    
    try:
        # Try standard parsing
        data = json.loads(json_str)
        
        # If it's a list, return the first item
        if isinstance(data, list) and len(data) > 0:
            return data[0]
        return data
    except json.JSONDecodeError:
        # If standard parsing fails, try regex approach
        try:
            result = {}
            
            # Extract key-value pairs with regex
            # Pattern for string values: '"key"': '"value"'
            string_pattern = r'\'\"([^\"]+)\"\'\s*:\s*\'\"([^\"]*)\"\''
            for match in re.finditer(string_pattern, json_str):
                key, value = match.groups()
                result[key] = value
            
            # Pattern for null values: '"key"': null
            null_pattern = r'\'\"([^\"]+)\"\'\s*:\s*null'
            for match in re.finditer(null_pattern, json_str):
                key = match.group(1)
                result[key] = None
            
            # Pattern for numeric values: '"key"': 123
            numeric_pattern = r'\'\"([^\"]+)\"\'\s*:\s*(-?\d+(?:\.\d+)?)'
            for match in re.finditer(numeric_pattern, json_str):
                key, value = match.groups()
                # Convert to appropriate type
                if '.' in value:
                    result[key] = float(value)
                else:
                    result[key] = int(value)
            
            # Return result if we found any key-value pairs
            if result:
                return result
            
            return None
        except Exception:
            # If all else fails, return None
            return None

def extract_json_category(json_data):
    """
    Try to extract category information from JSON data
    
    Parameters:
    -----------
    json_data : dict
        Parsed JSON data
    
    Returns:
    --------
    str
        Category name or empty string
    """
    if not json_data or not isinstance(json_data, dict):
        return ""
    
    # Try different fields that might contain category information
    category_fields = ['Department', 'product_type', 'Category', 'category', 
                      'Target Audience', 'primaryBrand', 'productClassification']
    
    for field in category_fields:
        if field in json_data and json_data[field]:
            return str(json_data[field])
    
    return ""

class CategorySchemaBuilder:
    """Builds standardized schemas for each category"""
    
    def __init__(self, sample_limit=500):
        self.sample_limit = sample_limit
        self.categories = {}
        self.attribute_counts = defaultdict(lambda: defaultdict(int))
        self.attribute_types = defaultdict(lambda: defaultdict(Counter))
        
    def add_product(self, category, attributes):
        """Add a product to the analysis"""
        if not category or not attributes:
            return
            
        # Initialize category if new
        if category not in self.categories:
            self.categories[category] = []
            
        # Add to samples if under limit
        if len(self.categories[category]) < self.sample_limit:
            self.categories[category].append(attributes)
            
        # Track attribute counts and types
        for attr_name, attr_value in attributes.items():
            clean_name = clean_attribute_name(attr_name)
            if clean_name:
                self.attribute_counts[category][clean_name] += 1
                value_type = self._get_value_type(attr_value)
                self.attribute_types[category][clean_name][value_type] += 1
    
    def _get_value_type(self, value):
        """Determine the type of a value"""
        if value is None:
            return 'null'
        if isinstance(value, bool):
            return 'boolean'
        if isinstance(value, int):
            return 'integer'
        if isinstance(value, float):
            return 'number'
        if isinstance(value, str):
            # Check if string can be parsed as something else
            try:
                if value.lower() in ('true', 'false', 'yes', 'no'):
                    return 'boolean_string'
                elif '.' in value and value.replace('.', '', 1).isdigit():
                    return 'number_string'
                elif value.isdigit():
                    return 'integer_string'
                else:
                    return 'string'
            except Exception:
                return 'string'
        if isinstance(value, list):
            return 'array'
        if isinstance(value, dict):
            return 'object'
        return 'unknown'
    
    def build_schema(self, category, min_frequency=0.1):
        """Build schema for a category"""
        if category not in self.categories or not self.categories[category]:
            return None
            
        total_samples = len(self.categories[category])
        min_count = max(2, int(total_samples * min_frequency))
        
        schema = {
            "category": category,
            "sample_size": total_samples,
            "attributes": {}
        }
        
        for attr_name, count in self.attribute_counts[category].items():
            if count >= min_count:
                # Determine most common type
                type_counts = self.attribute_types[category][attr_name]
                if type_counts:
                    most_common_type = type_counts.most_common(1)[0][0]
                    
                    schema["attributes"][attr_name] = {
                        "type": most_common_type,
                        "required": count / total_samples > 0.7,
                        "frequency": count / total_samples
                    }
                
        return schema
    
    def get_category_stats(self):
        """Get statistics about the categories"""
        return {
            "total_categories": len(self.categories),
            "categories": {
                category: {
                    "sample_size": len(samples),
                    "attribute_count": len(self.attribute_counts[category])
                }
                for category, samples in self.categories.items()
            }
        }

def main():
    """Process CSV file to build standardized schemas"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Build standardized schemas from CSV with embedded JSON.')
    parser.add_argument('--input', type=str, required=True, help='Path to input CSV file')
    parser.add_argument('--output', type=str, default='output', help='Path to output directory')
    parser.add_argument('--limit', type=int, default=None, help='Limit the number of rows to process')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose output')
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    input_file = args.input
    output_dir = args.output
    row_limit = args.limit
    
    logger.info(f"Starting schema generation from CSV: {input_file}")
    
    # Create output directory if it doesn't exist
    schema_dir = os.path.join(output_dir, "schemas")
    os.makedirs(schema_dir, exist_ok=True)
    
    # Initialize schema builder
    schema_builder = CategorySchemaBuilder()
    
    # Statistics
    stats = {
        "total_rows": 0,
        "processed_rows": 0,
        "rows_with_csv_category": 0,
        "rows_with_json_category": 0,
        "rows_with_json_error": 0,
        "unique_categories": set()
    }
    
    try:
        with open(input_file, 'r', encoding='utf-8', errors='replace') as f:
            # Get file size for progress indication
            f.seek(0, os.SEEK_END)
            file_size = f.tell()
            f.seek(0)
            
            # Process each line
            for line_num, line in enumerate(tqdm(f, desc="Processing CSV", unit="lines")):
                stats["total_rows"] += 1
                
                # Check for row limit
                if row_limit and line_num >= row_limit:
                    logger.info(f"Reached row limit of {row_limit}")
                    break
                
                try:
                    # Extract JSON and metadata from line
                    json_str, csv_category, upc, sku, retailer, country = extract_json_from_line(line)
                    
                    # Parse the JSON
                    if json_str:
                        json_data = parse_json(json_str)
                        
                        if json_data:
                            # Determine category (from CSV or JSON)
                            category = None
                            
                            if csv_category and csv_category.lower() not in ('nan', 'null', 'none', ''):
                                category = csv_category
                                stats["rows_with_csv_category"] += 1
                            else:
                                # Try to extract from JSON
                                json_category = extract_json_category(json_data)
                                if json_category:
                                    category = json_category
                                    stats["rows_with_json_category"] += 1
                            
                            # If we have a category and JSON data, add to schema builder
                            if category:
                                # Filter out non-attribute fields
                                attributes = {
                                    k: v for k, v in json_data.items() 
                                    if k.lower() not in [
                                        'image url1', 'image url2', 'image url3', 'image url4', 
                                        'image url5', 'image url6', 'image url7', 'buyurl', 'asin'
                                    ]
                                }
                                
                                schema_builder.add_product(category, attributes)
                                stats["processed_rows"] += 1
                                stats["unique_categories"].add(category)
                    
                except Exception as e:
                    stats["rows_with_json_error"] += 1
                    if args.verbose:
                        logger.warning(f"Error processing line {line_num}: {str(e)}")
                
                # Print progress periodically
                if line_num % 100000 == 0 and line_num > 0:
                    categories_found = len(stats["unique_categories"])
                    logger.info(f"Processed {line_num} rows, found {categories_found} unique categories")
    
    except FileNotFoundError:
        logger.error(f"Error: File not found at {input_file}")
        return
    except Exception as e:
        logger.error(f"Error processing file: {str(e)}")
        return
    
    # Generate schemas for each category
    logger.info(f"\nGenerating schemas for {len(schema_builder.categories)} categories...")
    
    schemas_generated = 0
    for category in schema_builder.categories:
        schema = schema_builder.build_schema(category)
        
        if schema and schema["attributes"]:
            # Create safe filename
            safe_category = re.sub(r'[^\w\-]', '_', category)
            filename = f"{safe_category}_schema.json"
            
            # Save schema
            schema_path = os.path.join(schema_dir, filename)
            with open(schema_path, 'w', encoding='utf-8') as f:
                json.dump(schema, f, indent=2)
                
            schemas_generated += 1
            
            if args.verbose:
                logger.debug(f"Generated schema for '{category}' with {len(schema['attributes'])} attributes")
    
    # Generate summary report
    category_stats = schema_builder.get_category_stats()
    
    summary = {
        "processing_stats": {
            "total_rows": stats["total_rows"],
            "processed_rows": stats["processed_rows"],
            "rows_with_csv_category": stats["rows_with_csv_category"],
            "rows_with_json_category": stats["rows_with_json_category"],
            "rows_with_json_error": stats["rows_with_json_error"],
            "unique_categories": len(stats["unique_categories"])
        },
        "category_stats": category_stats,
        "top_categories": sorted(
            [(c, len(schema_builder.categories[c])) for c in schema_builder.categories],
            key=lambda x: x[1],
            reverse=True
        )[:20]
    }
    
    # Save summary
    summary_path = os.path.join(output_dir, "schema_generation_summary.json")
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2)
    
    # Print summary
    logger.info("\nSchema Generation Complete!")
    logger.info(f"Total rows processed: {stats['total_rows']}")
    logger.info(f"Rows with valid category and attributes: {stats['processed_rows']}")
    logger.info(f"Unique categories identified: {len(stats['unique_categories'])}")
    logger.info(f"Schemas generated: {schemas_generated}")
    
    logger.info("\nCategory sources:")
    logger.info(f"  - From CSV keycat column: {stats['rows_with_csv_category']}")
    logger.info(f"  - From JSON fields: {stats['rows_with_json_category']}")
    
    logger.info("\nTop 10 categories by sample size:")
    for category, count in sorted(
        [(c, len(schema_builder.categories[c])) for c in schema_builder.categories],
        key=lambda x: x[1],
        reverse=True
    )[:10]:
        logger.info(f"  - {category}: {count} products")
    
    logger.info(f"\nSchemas saved to: {schema_dir}")
    logger.info(f"Summary saved to: {summary_path}")

if __name__ == "__main__":
    main()
