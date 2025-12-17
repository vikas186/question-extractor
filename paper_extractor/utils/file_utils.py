"""
File utilities for managing directories, JSON files, and paths.
"""

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
import shutil


def create_directory(path: str, clean: bool = False) -> Path:
    """
    Create a directory if it doesn't exist.
    
    Args:
        path: Directory path to create
        clean: If True, remove existing directory and recreate
        
    Returns:
        Path object of the created directory
    """
    dir_path = Path(path)
    
    if clean and dir_path.exists():
        shutil.rmtree(dir_path)
    
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def clean_directory(path: str, pattern: str = "*") -> None:
    """
    Remove all files matching pattern from directory.
    
    Args:
        path: Directory path to clean
        pattern: Glob pattern for files to remove (default: all files)
    """
    dir_path = Path(path)
    if dir_path.exists():
        for file in dir_path.glob(pattern):
            if file.is_file():
                file.unlink()


def save_json(data: Dict[str, Any], filepath: str, indent: int = 2) -> None:
    """
    Save dictionary as JSON file.
    
    Args:
        data: Dictionary to save
        filepath: Output file path
        indent: JSON indentation level
    """
    file_path = Path(filepath)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def load_json(filepath: str) -> Dict[str, Any]:
    """
    Load JSON file as dictionary.
    
    Args:
        filepath: Path to JSON file
        
    Returns:
        Loaded dictionary
        
    Raises:
        FileNotFoundError: If file doesn't exist
        json.JSONDecodeError: If file is not valid JSON
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_unique_id() -> str:
    """
    Generate a unique UUID string.
    
    Returns:
        UUID string
    """
    return str(uuid.uuid4())


def get_safe_filename(filename: str) -> str:
    """
    Convert string to safe filename by removing special characters.
    
    Args:
        filename: Original filename
        
    Returns:
        Safe filename string
    """
    # Remove or replace problematic characters
    safe_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
    return ''.join(c if c in safe_chars else '_' for c in filename)


def ensure_path_exists(filepath: str) -> Path:
    """
    Ensure parent directories exist for a file path.
    
    Args:
        filepath: File path to check
        
    Returns:
        Path object
    """
    file_path = Path(filepath)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path


def get_files_in_directory(directory: str, extension: Optional[str] = None) -> List[Path]:
    """
    Get all files in directory with optional extension filter.
    
    Args:
        directory: Directory to search
        extension: Optional file extension filter (e.g., '.png')
        
    Returns:
        List of Path objects
    """
    dir_path = Path(directory)
    if not dir_path.exists():
        return []
    
    if extension:
        pattern = f"*{extension}" if not extension.startswith('*') else extension
        return sorted(dir_path.glob(pattern))
    
    return sorted([f for f in dir_path.iterdir() if f.is_file()])


def normalize_path(path: str) -> str:
    """
    Normalize path for cross-platform compatibility.
    
    Args:
        path: Path string
        
    Returns:
        Normalized path string
    """
    return str(Path(path).resolve())


def get_relative_path(path: str, base_path: str) -> str:
    """
    Get relative path from base path.
    
    Args:
        path: Target path
        base_path: Base path
        
    Returns:
        Relative path string
    """
    return str(Path(path).relative_to(base_path))

