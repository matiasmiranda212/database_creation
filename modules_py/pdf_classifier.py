"""
pdf_classifier.py
Parses PDF filenames to extract type (note/courrier), version, and indice.
Handles version selection logic (highest version, BPE > BPO validation).
"""

import re
from pathlib import Path
from dataclasses import dataclass


@dataclass
class PDFInfo:
    """Parsed information from a PDF filename."""
    filename: str
    filepath: str
    oe_code: str
    doc_type: str  # 'note' or 'courrier'
    version: str   # Capital letter (A, B, C, ...)
    indice: str    # 'BPO' or 'BPE'


class VersionAnomalyError(Exception):
    """Raised when BPO version is higher than BPE version."""
    pass


# Pattern: ...OExxx...-[COU|NT]xxx-[A-Z]_[BPO|BPE].pdf
PDF_PATTERN = re.compile(
    r'.*OE(\d{3}).*-(COU|NT)\d*-([A-Z])_(BPO|BPE)\.pdf$',
    re.IGNORECASE
)


def parse_pdf_filename(filename: str, filepath: str) -> PDFInfo | None:
    """
    Parses a PDF filename to extract document information.

    Args:
        filename: The PDF filename
        filepath: Full path to the PDF

    Returns:
        PDFInfo object if filename matches pattern, None otherwise
    """
    match = PDF_PATTERN.match(filename)

    if not match:
        return None

    oe_code = f"OE{match.group(1)}"
    doc_type_code = match.group(2).upper()
    version = match.group(3).upper()
    indice = match.group(4).upper()

    doc_type = 'note' if doc_type_code == 'NT' else 'courrier'

    return PDFInfo(
        filename=filename,
        filepath=filepath,
        oe_code=oe_code,
        doc_type=doc_type,
        version=version,
        indice=indice
    )


def classify_pdfs(oe_path: str, filenames: list[str]) -> dict:
    """
    Classifies all PDFs in an OE folder.

    Args:
        oe_path: Path to the OE folder
        filenames: List of filenames in the folder

    Returns:
        Dict with classified PDFs:
        {
            'all_pdfs': [PDFInfo, ...],
            'note': [PDFInfo, ...],
            'courrier': [PDFInfo, ...]
        }
    """
    result = {
        'all_pdfs': [],
        'note': [],
        'courrier': []
    }

    for filename in filenames:
        if not filename.lower().endswith('.pdf'):
            continue

        filepath = str(Path(oe_path) / filename)
        pdf_info = parse_pdf_filename(filename, filepath)

        if pdf_info:
            result['all_pdfs'].append(pdf_info)
            result[pdf_info.doc_type].append(pdf_info)

    return result


def select_best_version(pdfs: list[PDFInfo], oe_name: str, doc_type: str) -> PDFInfo | None:
    """
    Selects the best version from a list of PDFs.
    Rules:
    - Select highest version letter
    - BPE must have version >= BPO (raise exception otherwise)

    Args:
        pdfs: List of PDFInfo for same document type
        oe_name: OE folder name (for error messages)
        doc_type: 'note' or 'courrier' (for error messages)

    Returns:
        Best PDFInfo or None if list is empty

    Raises:
        VersionAnomalyError: If BPO version > BPE version
    """
    if not pdfs:
        return None

    # Group by indice
    bpo_pdfs = [p for p in pdfs if p.indice == 'BPO']
    bpe_pdfs = [p for p in pdfs if p.indice == 'BPE']

    # Find max versions
    max_bpo = max((p.version for p in bpo_pdfs), default=None)
    max_bpe = max((p.version for p in bpe_pdfs), default=None)

    # Validate: BPO cannot have higher version than BPE
    if max_bpo and max_bpe and max_bpo > max_bpe:
        raise VersionAnomalyError(
            f"Anomaly in {oe_name}/{doc_type}: "
            f"BPO version ({max_bpo}) is higher than BPE version ({max_bpe}). "
            f"This should not happen - BPE should always be the latest."
        )

    # Select highest version overall (BPE preferred if same version)
    all_sorted = sorted(pdfs, key=lambda p: (p.version, p.indice == 'BPE'), reverse=True)

    return all_sorted[0]


def get_selected_documents(classified: dict, oe_name: str) -> dict:
    """
    Gets the selected (best) document for each type.

    Args:
        classified: Output from classify_pdfs()
        oe_name: OE folder name

    Returns:
        Dict with selected documents:
        {
            'note': PDFInfo | None,
            'courrier': PDFInfo | None,
            'documents_trouves': [filename, ...]
        }
    """
    return {
        'note': select_best_version(classified['note'], oe_name, 'note'),
        'courrier': select_best_version(classified['courrier'], oe_name, 'courrier'),
        'documents_trouves': [p.filename for p in classified['all_pdfs']]
    }
