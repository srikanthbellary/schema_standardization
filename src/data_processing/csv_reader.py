"""
csv_reader.py - Module for efficiently reading large CSV files in chunks
"""
import csv
import os
from typing import Dict, Iterator, List, Optional

class LargeCSVReader:
    """
    A class for reading large CSV files in chunks to avoid memory issues.
    """
    
    def __init__(self, file_path: str, chunk_size: int = 10000):
        """
        Initialize the CSV reader.
        
        Args:
            file_path: Path to the CSV file
            chunk_size: Number of rows to read in each chunk
        """
        self.file_path = file_path
        self.chunk_size = chunk_size
        
        # Validate file existence
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"CSV file not found: {file_path}")
    
    def read_chunks(self) -> Iterator[List[Dict]]:
        """
        Read the CSV file in chunks and yield each chunk as a list of dictionaries.
        
        Yields:
            A list of dictionaries, where each dictionary represents a row in the CSV
        """
        with open(self.file_path, 'r', encoding='utf-8') as csv_file:
            reader = csv.DictReader(csv_file)
            
            chunk = []
            for i, row in enumerate(reader):
                chunk.append(row)
                
                # When chunk is full, yield it and start a new chunk
                if (i + 1) % self.chunk_size == 0:
                    yield chunk
                    chunk = []
            
            # Yield the last chunk if it has any rows
            if chunk:
                yield chunk
    
    def get_headers(self) -> List[str]:
        """
        Get the headers/column names from the CSV file.
        
        Returns:
            A list of column names
        """
        with open(self.file_path, 'r', encoding='utf-8') as csv_file:
            reader = csv.reader(csv_file)
            headers = next(reader)
        return headers
