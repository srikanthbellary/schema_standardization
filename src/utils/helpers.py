"""
helpers.py - Utility functions for the schema standardization project
"""
import re
import os
import json
from typing import Dict, Any, List, Set, Union, Optional

def normalize_text(text: str) -> str:
    """
    Normalize text by converting to lowercase, removing special characters,
    and standardizing whitespace.
    
    Args:
        text: The text to normalize
        
    Returns:
        Normalized text string
    """
    if not isinstance(text, str):
        text = str(text)
    
    # Convert to lowercase
    text = text.lower()
    
    # Replace underscores with spaces
    text = text.replace('_', ' ')
    
    # Remove special characters
    text = re.sub(r'[^\w\s]', '', text)
    
    # Replace multiple spaces with a single space
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text

def detect_data_type(value: Any) -> str:
    """
    Detect the data type of a value.
    
    Args:
        value: The value to detect the type of
        
    Returns:
        String representing the data type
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
        value = value.strip()
        if value == '':
            return 'empty_string'
            
        # Check if it's a boolean string
        if value.lower() in ('true', 'false', 'yes', 'no', 'y', 'n'):
            return 'boolean_string'
        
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

def ensure_directory(directory_path: str) -> None:
    """
    Ensure a directory exists, creating it if necessary.
    
    Args:
        directory_path: Path to the directory
    """
    if not os.path.exists(directory_path):
        os.makedirs(directory_path)

def save_json(data: Any, file_path: str, indent: int = 2) -> None:
    """
    Save data to a JSON file.
    
    Args:
        data: The data to save
        file_path: Path to the output file
        indent: Indentation level for the JSON file
    """
    # Create directory if it doesn't exist
    ensure_directory(os.path.dirname(file_path))
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent)

def load_json(file_path: str) -> Any:
    """
    Load data from a JSON file.
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        Loaded data
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def safe_attribute_name(name: str) -> str:
    """
    Convert an attribute name to a safe format for use as a variable or file name.
    
    Args:
        name: The attribute name
        
    Returns:
        Safe attribute name
    """
    # Replace spaces with underscores
    name = name.replace(' ', '_')
    
    # Remove any characters that aren't alphanumeric or underscore
    name = re.sub(r'[^\w]', '', name)
    
    # Ensure name doesn't start with a number
    if name and name[0].isdigit():
        name = 'attr_' + name
    
    return name

def get_attribute_similarity(attr1: str, attr2: str) -> float:
    """
    Calculate a simple similarity score between two attribute names.
    
    Args:
        attr1: First attribute name
        attr2: Second attribute name
        
    Returns:
        Similarity score between 0 and 1
    """
    # Normalize both attributes
    attr1 = normalize_text(attr1)
    attr2 = normalize_text(attr2)
    
    # If they're identical after normalization, return 1
    if attr1 == attr2:
        return 1.0
    
    # Simple character-based similarity
    # Convert to sets of characters for a simple overlap calculation
    set1 = set(attr1)
    set2 = set(attr2)
    
    # Jaccard similarity: intersection / union
    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    
    return intersection / union if union > 0 else 0.0
