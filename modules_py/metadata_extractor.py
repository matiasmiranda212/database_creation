"""
metadata_extractor.py
Extracts metadata from PDFs using keyword search.
Inspired by engine_v1.py from the existing pipeline.
"""

import fitz  # PyMuPDF
import re
import unicodedata
import json
from pathlib import Path


def normalize_text(text: str) -> str:
    """
    Normalizes text for comparison:
    - Unicode normalization (remove accents)
    - Lowercase
    - Whitespace normalization
    """
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def load_keywords_config(config_path: str) -> dict:
    """
    Loads the metadata keywords configuration.

    Args:
        config_path: Path to metadata_keywords.json

    Returns:
        Dict with keyword configuration
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts all text from a PDF.

    Args:
        pdf_path: Path to the PDF file

    Returns:
        Concatenated text from all pages
    """
    try:
        doc = fitz.open(pdf_path)
        text_parts = []

        for page in doc:
            text_parts.append(page.get_text())

        doc.close()
        return " ".join(text_parts)

    except Exception as e:
        print(f"Warning: Could not read PDF {pdf_path}: {e}")
        return ""


def find_keyword_in_text(text: str, keywords: list[str]) -> str | None:
    """
    Searches for keywords in text.

    Args:
        text: Normalized text to search in
        keywords: List of keywords to search for

    Returns:
        First matching keyword or None
    """
    for keyword in keywords:
        norm_keyword = normalize_text(keyword)
        if norm_keyword in text:
            return keyword

    return None


def extract_metadata_from_pdf(pdf_path: str, keywords_config: dict) -> dict:
    """
    Extracts metadata from a single PDF.

    Args:
        pdf_path: Path to the PDF file
        keywords_config: Keywords configuration dict

    Returns:
        Dict with extracted metadata:
        {
            'etat_initial': 'angv' | None,
            'palier': '900' | None,
            ...
        }
    """
    raw_text = extract_text_from_pdf(pdf_path)
    norm_text = normalize_text(raw_text)

    result = {}

    for field_name, field_config in keywords_config.items():
        keywords = field_config.get('keywords', [])
        found = find_keyword_in_text(norm_text, keywords)
        result[field_name] = found

    return result


def extract_metadata(
    note_path: str | None,
    courrier_path: str | None,
    keywords_config: dict
) -> tuple[dict, list[str]]:
    """
    Extracts metadata from note and/or courrier PDFs.
    Merges results, warns on conflicts.

    Args:
        note_path: Path to note PDF (or None)
        courrier_path: Path to courrier PDF (or None)
        keywords_config: Keywords configuration dict

    Returns:
        Tuple of (metadata_dict, warnings_list)
    """
    warnings = []
    metadata = {field: None for field in keywords_config.keys()}

    note_metadata = {}
    courrier_metadata = {}

    if note_path:
        note_metadata = extract_metadata_from_pdf(note_path, keywords_config)

    if courrier_path:
        courrier_metadata = extract_metadata_from_pdf(courrier_path, keywords_config)

    # Merge results, check for conflicts
    for field in keywords_config.keys():
        note_val = note_metadata.get(field)
        courrier_val = courrier_metadata.get(field)

        if note_val and courrier_val and note_val != courrier_val:
            warnings.append(
                f"Conflict for '{field}': note='{note_val}', courrier='{courrier_val}'. "
                f"Using note value."
            )
            metadata[field] = note_val

        elif note_val:
            metadata[field] = note_val

        elif courrier_val:
            metadata[field] = courrier_val

        # else: remains None

    return metadata, warnings
