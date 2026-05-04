#!/usr/bin/env python3
"""
script_generation_etude.py
Main orchestrator for the generation_etude pipeline.

Scans OE folders, classifies PDFs, extracts metadata,
and generates donnees_etude.json in the template folder.

Usage:
    cd /path/to/OE/folders
    python /path/to/script_generation_etude.py [--dry-run]
"""

import os
import sys
import argparse
import yaml
from pathlib import Path

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

# Add modules to path
SCRIPT_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(SCRIPT_DIR))

from modules_py.oe_scanner import scan_oe_folders, get_folder_contents
from modules_py.pdf_classifier import (
    classify_pdfs,
    get_selected_documents,
    VersionAnomalyError
)
from modules_py.metadata_extractor import (
    load_keywords_config,
    extract_metadata
)
from modules_py.etude_generator import (
    create_oe_entry,
    generate_etude_json,
    write_etude_json
)


def load_pipeline_config() -> dict:
    """Loads the pipeline configuration."""
    config_path = SCRIPT_DIR / "generation_pipeline.yaml"
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def run_pipeline(dry_run: bool = False, verbose: bool = False) -> None:
    """
    Runs the generation_etude pipeline.

    Args:
        dry_run: If True, only shows what would be done without reading PDFs
        verbose: If True, shows detailed output for each OE
    """
    # Get working directory (where OE folders are)
    root_path = os.getcwd()
    print(f"[1/5] Scanning for OE folders in: {root_path}")

    # Load config
    config = load_pipeline_config()
    pipeline_version = config['pipeline']['version']
    output_folder = config['output']['folder']
    output_filename = config['output']['filename']
    keywords_config_path = SCRIPT_DIR / config['keywords_config']

    # Load keywords config
    keywords_config = load_keywords_config(str(keywords_config_path))
    print(f"      Loaded keywords config: {len(keywords_config)} fields")

    # Scan for OE folders
    oe_folders = scan_oe_folders(root_path)
    print(f"[2/5] Found {len(oe_folders)} OE folders")

    if not oe_folders:
        print("      No OE folders found. Exiting.")
        return

    for oe in oe_folders:
        print(f"      - {oe['name']}")

    # Process each OE folder
    print("[3/5] Processing OE folders...")
    oe_entries = {}
    errors = []

    # Setup progress bar
    if HAS_TQDM:
        oe_iterator = tqdm(oe_folders, desc="Processing", unit="OE", ncols=80)
    else:
        oe_iterator = oe_folders
        print("      (Install tqdm for progress bars: pip install tqdm)")

    for oe in oe_iterator:
        oe_name = oe['name']
        oe_path = oe['path']

        # Update progress bar description
        if HAS_TQDM and not verbose:
            oe_iterator.set_postfix_str(oe_name)

        def log(msg: str):
            """Helper to print respecting tqdm."""
            if HAS_TQDM and not verbose:
                tqdm.write(msg)
            else:
                print(msg)

        if verbose:
            log(f"\n--- {oe_name} ---")

        # Get folder contents
        filenames = get_folder_contents(oe_path)

        # Classify PDFs
        classified = classify_pdfs(oe_path, filenames)

        if verbose:
            log(f"  Found {len(classified['all_pdfs'])} matching PDFs")

        # Select best versions
        try:
            selected = get_selected_documents(classified, oe_name)
        except VersionAnomalyError as e:
            errors.append(str(e))
            log(f"ERROR in {oe_name}: {e}")
            continue

        note_info = selected['note']
        courrier_info = selected['courrier']

        if verbose:
            if note_info:
                log(f"  Note: {note_info.filename} (v{note_info.version}, {note_info.indice})")
            else:
                log(f"  Note: NOT FOUND")
            if courrier_info:
                log(f"  Courrier: {courrier_info.filename} (v{courrier_info.version}, {courrier_info.indice})")
            else:
                log(f"  Courrier: NOT FOUND")

        # Extract metadata (skip in dry-run mode)
        if dry_run:
            metadata = {field: None for field in keywords_config.keys()}
            warnings = []
            if verbose:
                log(f"  Metadata: [SKIPPED - dry run]")
        else:
            note_path = note_info.filepath if note_info else None
            courrier_path = courrier_info.filepath if courrier_info else None

            metadata, warnings = extract_metadata(
                note_path,
                courrier_path,
                keywords_config
            )

            for w in warnings:
                log(f"WARNING in {oe_name}: {w}")

            if verbose:
                for field, value in metadata.items():
                    status = value if value else "null"
                    log(f"  {field}: {status}")

        # Create OE entry
        oe_entries[oe_name] = create_oe_entry(oe_name, selected, metadata, warnings)

    # Handle errors
    if errors:
        print("\n[!] Errors encountered:")
        for err in errors:
            print(f"    - {err}")
        print("\nFix these errors and run again.")
        sys.exit(1)

    # Generate output
    print(f"[5/5] Generating output...")
    output_data = generate_etude_json(oe_entries, pipeline_version)

    output_path = Path(root_path) / output_folder / output_filename
    write_etude_json(output_data, str(output_path))

    print("\n" + "=" * 50)
    print("Pipeline completed successfully!")
    print(f"Output: {output_path}")
    print(f"OE folders processed: {len(oe_entries)}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate donnees_etude.json from OE folders"
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help="Show what would be done without reading PDFs"
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help="Show detailed output for each OE folder"
    )

    args = parser.parse_args()

    try:
        run_pipeline(dry_run=args.dry_run, verbose=args.verbose)
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
