"""
etude_generator.py
Assembles the final donnees_etude.json from processed data.
"""

import json
from datetime import datetime
from pathlib import Path


def create_document_entry(pdf_info) -> dict:
    """
    Creates a document entry for note or courrier.

    Args:
        pdf_info: PDFInfo object or None

    Returns:
        Document entry dict
    """
    if pdf_info is None:
        return {
            'present': False,
            'titre': None,
            'version': None,
            'indice': None
        }

    return {
        'present': True,
        'titre': pdf_info.filename,
        'version': pdf_info.version,
        'indice': pdf_info.indice
    }


def create_oe_entry(
    oe_name: str,
    selected_docs: dict,
    metadata: dict,
    warnings: list[str]
) -> dict:
    """
    Creates a complete OE entry.

    Args:
        oe_name: OE folder name (e.g., 'OE212')
        selected_docs: Output from get_selected_documents()
        metadata: Extracted metadata dict
        warnings: List of warning messages

    Returns:
        Complete OE entry dict
    """
    note_info = selected_docs.get('note')
    courrier_info = selected_docs.get('courrier')

    entry = {
        'metadonnees': metadata,
        'note': create_document_entry(note_info),
        'courrier': create_document_entry(courrier_info),
        'documents_trouves': selected_docs.get('documents_trouves', []),
        'validation': {
            'note_manquante': note_info is None,
            'courrier_manquant': courrier_info is None,
            'warnings': warnings
        }
    }

    return entry


def generate_etude_json(
    oe_entries: dict,
    pipeline_version: str = "1.0"
) -> dict:
    """
    Generates the complete donnees_etude.json structure.

    Args:
        oe_entries: Dict mapping OE names to their entries
        pipeline_version: Pipeline version string

    Returns:
        Complete JSON structure
    """
    result = {
        'meta': {
            'pipeline': 'generation_etude',
            'version': pipeline_version,
            'timestamp': datetime.now().isoformat()
        }
    }

    # Add OE entries sorted by name
    for oe_name in sorted(oe_entries.keys()):
        result[oe_name] = oe_entries[oe_name]

    return result


def write_etude_json(data: dict, output_path: str) -> None:
    """
    Writes the donnees_etude.json file.

    Args:
        data: Complete JSON structure
        output_path: Path to output file
    """
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Output written to: {output_path}")
