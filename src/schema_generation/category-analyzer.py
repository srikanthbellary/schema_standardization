"""
category_analyzer.py - Module for analyzing product categories and their attributes
"""
from collections import defaultdict, Counter
from typing import Dict, List, Set, Any, Optional, Tuple
import re
import json

class CategoryAnalyzer:
    """
    A class for analyzing product categories and their attributes
    to identify patterns and build standardized schemas.
    """
    
    def __init__(self, sample_limit: int = 500):
        """
        Initialize the category analyzer.
        
        Args:
            sample_limit: Maximum number of products to sample per category
        """
        self.sample_limit = sample_limit
        self.categories = set()
        self.category_samples = defaultdict(list)
        self.category_attributes = defaultdict(set)
        self.attribute_frequencies = defaultdict(Counter)
        self.attribute_types = defaultdict(Counter)
    
    def add_product(self, category: str, attributes: Dict[str, Any]):
        """
        Add a product to the analysis.
        
        Args:
            category: The product category
            attributes: The product attributes as a dictionary
        """
        if not category or not attributes:
            return
        
        # Normalize category name
        category = self._normalize_category(category)
        
        # Add to known categories
        self.categories.add(category)
        
        # Add to samples if we're still collecting
        if len(self.category_samples[category]) < self.sample_limit:
            self.category_samples[category].append(attributes)
        
        # Track attribute names for this category
        for attr_name, attr_value in attributes.items():
            # Normalize attribute name
            norm_attr_name = self._normalize_attribute_name(attr_name)
            
            # Add to known attributes for this category
            self.category_attributes[category].add(norm_attr_name)
            
            # Increment frequency counter
            self.attribute_frequencies[category][norm_attr_name] += 1
            
            # Track attribute value types
            value_type = self._determine_value_type(attr_value)
            self.attribute_types[category][norm_attr_name + ":" + value_type] += 1
    
    def _normalize_category(self, category: str) -> str:
        """
        Normalize a category string for consistent analysis.
        
        Args:
            category: The category string to normalize
            
        Returns:
            Normalized category string
        """
        # Convert to lowercase
        category = category.lower()
        
        # Replace multiple spaces with a single space
        category = re.sub(r'\s+', ' ', category)
        
        # Remove special characters
        category = re.sub(r'[^\w\s]', '', category)
        
        # Remove leading/trailing whitespace
        category = category.strip()
        
        return category
    
    def _normalize_attribute_name(self, attr_name: str) -> str:
        """
        Normalize an attribute name for consistent analysis.
        
        Args:
            attr_name: The attribute name to normalize
            
        Returns:
            Normalized attribute name
        """
        # Convert to lowercase
        attr_name = str(attr_name).lower()
        
        # Replace underscores with spaces
        attr_name = attr_name.replace('_', ' ')
        
        # Remove special characters
        attr_name = re.sub(r'[^\w\s]', '', attr_name)
        
        # Replace multiple spaces with a single space
        attr_name = re.sub(r'\s+', ' ', attr_name)
        
        # Remove leading/trailing whitespace
        attr_name = attr_name.strip()
        
        return attr_name
    
    def _determine_value_type(self, value: Any) -> str:
        """
        Determine the data type of an attribute value.
        
        Args:
            value: The attribute value
            
        Returns:
            String representing the value type
        """
        if value is None:
            return 'null'
        
        if isinstance(value, bool):
            return 'boolean'
        
        if isinstance(value, int):
            return 'integer'
        
        if isinstance(value, float):
            return 'number'
        
        if isinstance(value, str):
            # Try to determine if string can be parsed as something else
            if value.lower() in ('true', 'false', 'yes', 'no', 'y', 'n'):
                return 'boolean'
            
            if value.strip() == '':
                return 'empty_string'
            
            # Check if it's a numeric string
            try:
                float(value)
                if '.' in value:
                    return 'number_string'
                else:
                    return 'integer_string'
            except ValueError:
                pass
            
            return 'string'
        
        if isinstance(value, list):
            return 'array'
        
        if isinstance(value, dict):
            return 'object'
        
        return 'unknown'
    
    def get_common_attributes(self, category: str, min_frequency: float = 0.1) -> List[str]:
        """
        Get the common attributes for a category.
        
        Args:
            category: The category to analyze
            min_frequency: Minimum frequency (0-1) for an attribute to be considered common
            
        Returns:
            List of common attribute names
        """
        if category not in self.category_samples or not self.category_samples[category]:
            return []
        
        total_samples = len(self.category_samples[category])
        min_count = max(2, int(total_samples * min_frequency))
        
        return [
            attr for attr, count in self.attribute_frequencies[category].items()
            if count >= min_count
        ]
    
    def get_attribute_type(self, category: str, attribute: str) -> str:
        """
        Get the most common data type for an attribute in a category.
        
        Args:
            category: The category to analyze
            attribute: The attribute name
            
        Returns:
            Most common data type for the attribute
        """
        if category not in self.attribute_types:
            return 'unknown'
            
        # Get all type counts for this attribute
        type_counts = [
            (key.split(':')[1], count)
            for key, count in self.attribute_types[category].items()
            if key.startswith(attribute + ':')
        ]
        
        if not type_counts:
            return 'unknown'
        
        # Return the most common type
        return max(type_counts, key=lambda x: x[1])[0]
    
    def build_category_schema(self, category: str) -> Dict[str, Any]:
        """
        Build a standardized schema for a category.
        
        Args:
            category: The category to build a schema for
            
        Returns:
            Schema definition as a dictionary
        """
        if category not in self.category_attributes:
            return {}
        
        common_attrs = self.get_common_attributes(category)
        schema = {
            "category": category,
            "attributes": {}
        }
        
        for attr in common_attrs:
            attr_type = self.get_attribute_type(category, attr)
            required = self.attribute_frequencies[category][attr] / len(self.category_samples[category]) > 0.7
            
            schema["attributes"][attr] = {
                "type": attr_type,
                "required": required,
                "frequency": self.attribute_frequencies[category][attr] / len(self.category_samples[category])
            }
        
        return schema
    
    def save_category_schemas(self, output_dir: str) -> None:
        """
        Save category schemas to JSON files.
        
        Args:
            output_dir: Directory to save the schema files
        """
        import os
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        for category in self.categories:
            schema = self.build_category_schema(category)
            
            # Skip categories with no schema
            if not schema or not schema.get("attributes"):
                continue
            
            # Create filename from category
            filename = re.sub(r'[^\w]', '_', category) + "_schema.json"
            file_path = os.path.join(output_dir, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(schema, f, indent=2)
