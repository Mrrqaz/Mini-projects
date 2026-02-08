"""
SmartSort_Win - Mover Module
Safely moves files according to plan.json and creates undo_log.json.
Uses pathlib for Windows-safe path handling.
"""

import json
import shutil
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional


def calculate_file_hash(file_path: Path, chunk_size: int = 8192) -> str:
    """
    Calculate SHA-256 hash of a file for integrity verification.
    """
    sha256_hash = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()


def load_plan(plan_file: Path) -> dict:
    """Load and validate the move plan from JSON."""
    if not plan_file.exists():
        raise FileNotFoundError(f"Plan file not found: {plan_file}")

    with plan_file.open("r", encoding="utf-8") as f:
        plan = json.load(f)

    if "files" not in plan:
        raise ValueError("Invalid plan file: missing 'files' key")

    return plan


def move_files(plan_file: Path, dry_run: bool = False) -> dict:
    """
    Execute the move plan, creating destination folders as needed.

    Args:
        plan_file: Path to the plan.json file
        dry_run: If True, simulate moves without actually moving files

    Returns:
        Undo log dictionary
    """
    plan = load_plan(plan_file)
    source_folder = Path(plan["source_folder"])

    undo_log = {
        "timestamp": datetime.now().isoformat(),
        "source_folder": str(source_folder),
        "dry_run": dry_run,
        "moves": [],
        "errors": []
    }

    print(f"{'[DRY RUN] ' if dry_run else ''}Starting file organization...")
    print(f"Source folder: {source_folder}")
    print(f"Files to process: {len(plan['files'])}")
    print("-" * 50)

    successful_moves = 0
    skipped = 0
    errors = 0

    for file_info in plan["files"]:
        source_path = Path(file_info["source"])
        dest_folder = file_info["destination_folder"]
        filename = file_info["filename"]

        # Create destination folder path
        dest_dir = source_folder / dest_folder
        dest_path = dest_dir / filename

        # Check if source file still exists
        if not source_path.exists():
            print(f"  SKIP: Source not found - {filename}")
            undo_log["errors"].append({
                "file": str(source_path),
                "error": "Source file not found"
            })
            skipped += 1
            continue

        # Handle filename conflicts
        if dest_path.exists():
            # Add number suffix to avoid overwrite
            counter = 1
            stem = dest_path.stem
            suffix = dest_path.suffix
            while dest_path.exists():
                dest_path = dest_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            print(f"  RENAME: {filename} -> {dest_path.name} (conflict)")

        try:
            # Calculate hash before move for integrity verification
            file_hash = calculate_file_hash(source_path)

            if not dry_run:
                # Create destination directory if needed
                dest_dir.mkdir(parents=True, exist_ok=True)

                # Move the file
                shutil.move(str(source_path), str(dest_path))

            # Record the move for undo
            move_record = {
                "original_path": str(source_path),
                "new_path": str(dest_path),
                "hash": file_hash,
                "destination_folder": dest_folder
            }
            undo_log["moves"].append(move_record)

            print(f"  {'WOULD MOVE' if dry_run else 'MOVED'}: {filename} -> {dest_folder}/")
            successful_moves += 1

        except (OSError, shutil.Error) as e:
            print(f"  ERROR: {filename} - {e}")
            undo_log["errors"].append({
                "file": str(source_path),
                "error": str(e)
            })
            errors += 1

    print("-" * 50)
    print(f"{'[DRY RUN] ' if dry_run else ''}Organization complete!")
    print(f"  Moved: {successful_moves}")
    print(f"  Skipped: {skipped}")
    print(f"  Errors: {errors}")

    # Save undo log
    undo_log_path = source_folder / "undo_log.json"
    if not dry_run:
        with undo_log_path.open("w", encoding="utf-8") as f:
            json.dump(undo_log, f, indent=2)
        print(f"\nUndo log saved to: {undo_log_path}")
        print("Run 'python undo.py' to reverse these changes.")

    return undo_log


def main():
    """Main entry point for mover."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python mover.py <plan_file> [--dry-run]")
        print("Example: python mover.py ./test_folder/plan.json")
        print("         python mover.py ./test_folder/plan.json --dry-run")
        sys.exit(1)

    plan_file = Path(sys.argv[1])
    dry_run = "--dry-run" in sys.argv

    try:
        move_files(plan_file, dry_run=dry_run)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
