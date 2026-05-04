"""
oe_scanner.py
Scans the working directory for OExxx folders.
"""

import os
import re
from pathlib import Path


def scan_oe_folders(root_path: str) -> list[dict]:
    """
    Scans root_path for folders matching OExxx pattern (e.g., OE001, OE212).

    Args:
        root_path: Path to scan for OE folders

    Returns:
        List of dicts with 'name' and 'path' for each OE folder found,
        sorted by OE number.
    """
    oe_pattern = re.compile(r'^OE\d{3}$')
    oe_folders = []

    root = Path(root_path)

    if not root.exists():
        raise FileNotFoundError(f"Root path does not exist: {root_path}")

    if not root.is_dir():
        raise NotADirectoryError(f"Root path is not a directory: {root_path}")

    for item in root.iterdir():
        if item.is_dir() and oe_pattern.match(item.name):
            oe_folders.append({
                'name': item.name,
                'path': str(item.resolve())
            })

    # Sort by OE number
    oe_folders.sort(key=lambda x: x['name'])

    return oe_folders


def get_folder_contents(oe_path: str) -> list[str]:
    """
    Lists all files in an OE folder.

    Args:
        oe_path: Path to the OE folder

    Returns:
        List of filenames in the folder
    """
    folder = Path(oe_path)

    if not folder.exists():
        return []

    return [f.name for f in folder.iterdir() if f.is_file()]
