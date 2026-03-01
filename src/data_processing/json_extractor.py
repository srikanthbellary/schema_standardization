"""
json_extractor.py - Module for extracting and parsing embedded JSON from CSV rows
"""
import json
import re
from typing import Dict, Any, Optional, List

class JSONExtractor:
    """
    A class for extracting and parsing embedded JSON from CSV rows,
    specifically tailored for the processed_item_queue format.
    """
    
    def __init__(self, json_column_name: str):
        """
        Initialize the JSON extractor.
        
        Args:
            json_column_name: The name of the column containing JSON data
        """
        self.json_column_name = json_column_name
    
    def extract_json(self, row: Dict[str, str]) -> Optional[Dict[str, Any]]:
        """
        Extract and parse JSON data from a row.
        
        Args:
            row: A dictionary representing a CSV row
            
        Returns:
            Parsed JSON data as a dictionary, or None if extraction fails
        """
        if self.json_column_name not in row:
            return None
        
        json_str = row[self.json_column_name]
        if not json_str or json_str.strip() in ('', '{}', 'null', 'NaN'):
            return None
        
        # The JSON is actually a list with one dictionary
        try:
            # First, fix the formatting issues specific to the data
            # Convert 'NaN' to null
            json_str = json_str.replace('NaN', 'null')
            
            # Handle the specific format of the data (list with one dict)
            if json_str.startswith('[{') and json_str.endswith('}]'):
                # Extract just the dictionary part
                dict_str = json_str[1:-1].strip()
                if dict_str.startswith('{') and dict_str.endswith('}'):
                    # Fix the single quotes and escaped double quotes
                    dict_str = self._fix_quotes(dict_str)
                    return json.loads(dict_str)
            
            # If not in expected format, try direct parsing
            return json.loads(json_str)
            
        except json.JSONDecodeError:
            # Handle common issues with web-scraped JSON
            return self._handle_malformed_json(json_str)
    
    def _fix_quotes(self, json_str: str) -> str:
        """
        Fix issues with quotes in the JSON string.
        
        Args:
            json_str: JSON string to fix
            
        Returns:
            Fixed JSON string
        """
        # Replace '" with "
        json_str = json_str.replace('\'"', '"')
        
        # Replace "' with "
        json_str = json_str.replace('"\'', '"')
        
        # Fix patterns like '{'"key"': '"value"'}
        # First, fix the key part
        json_str = re.sub(r"'\"([^\"]+)\"':", r'"\1":', json_str)
        
        # Then, fix the value part if it's a string
        json_str = re.sub(r': \'\"([^\"]+)\"\'', r': "\1"', json_str)
        
        return json_str
    
    def _handle_malformed_json(self, json_str: str) -> Optional[Dict[str, Any]]:
        """
        Attempt to fix and parse malformed JSON strings.
        
        Args:
            json_str: The potentially malformed JSON string
            
        Returns:
            Parsed JSON data as a dictionary, or None if parsing fails
        """
        try:
            # For the specific format in processed_item_queue
            if json_str.startswith('[{') and json_str.endswith('}]'):
                # Extract just the object part and fix quotes
                content = json_str[2:-2]
                
                # Use regex to find all key-value pairs
                pattern = r'\'\"([^\"]+)\"\': ?\'\"([^\"]*)\"\''
                matches = re.findall(pattern, content)
                
                result = {}
                for key, value in matches:
                    # Clean the value - remove null and convert to appropriate type
                    if value.lower() == 'null':
                        result[key] = None
                    else:
                        result[key] = value
                
                return result
            
            return None
            
        except Exception:
            # If all attempts fail, return None
            return None
    
    def extract_category(self, row: Dict[str, str], json_data: Optional[Dict[str, Any]],
                        category_field: str = 'keycat', 
                        fallback_fields: List[str] = None) -> Optional[str]:
        """
        Extract the product category from a row, trying CSV fields first,
        then JSON data if needed.
        
        Args:
            row: A dictionary representing a CSV row
            json_data: Parsed JSON data from the row
            category_field: The primary field name for category in CSV
            fallback_fields: Alternative field names to try in JSON
            
        Returns:
            The category as a string, or None if not found
        """
        if fallback_fields is None:
            fallback_fields = ['Department', 'product_type', 'Category']
        
        # First try to get category directly from CSV row (keycat column)
        if category_field in row and row[category_field] and row[category_field] not in ('', 'null', 'NaN'):
            return row[category_field]
        
        # Then try to get category from JSON data using fallback fields
        if json_data:
            for field in fallback_fields:
                if field in json_data and json_data[field]:
                    return str(json_data[field])
        
        return None
    
    def extract_attributes(self, json_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract all product attributes from JSON data.
        For this particular format, we use the entire JSON object as attributes.
        
        Args:
            json_data: Parsed JSON data from a row
            
        Returns:
            Dictionary of product attributes
        """
        if not json_data:
            return {}
        
        # Filter out some common non-attribute fields
        non_attribute_fields = [
            'image url1', 'image url2', 'image url3', 'image url4', 
            'image url5', 'image url6', 'image url7', 'buyUrl', 'ASIN'
        ]
        
        return {k: v for k, v in json_data.items() if k not in non_attribute_fields}
