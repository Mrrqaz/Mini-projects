"""
SmartSort_Win - Undo Module
Reverses file moves using undo_log.json.
Uses pathlib for Windows-safe path handling.
"""

import json
import shutil
import hashlib
from pathlib import Path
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


def load_undo_log(undo_log_file: Path) -> dict:
    """Load and validate the undo log from JSON."""
    if not undo_log_file.exists():
        raise FileNotFoundError(f"Undo log not found: {undo_log_file}")

    with undo_log_file.open("r", encoding="utf-8") as f:
        undo_log = json.load(f)

    if "moves" not in undo_log:
        raise ValueError("Invalid undo log: missing 'moves' key")

    return undo_log


def verify_file_integrity(file_path: Path, expected_hash: str) -> bool:
    """Verify file integrity using hash comparison."""
    if not file_path.exists():
        return False
    actual_hash = calculate_file_hash(file_path)
    return actual_hash == expected_hash


def undo_moves(undo_log_file: Path, verify: bool = True, dry_run: bool = False) -> dict:
    """
    Reverse all file moves recorded in the undo log.

    Args:
        undo_log_file: Path to the undo_log.json file
        verify: If True, verify file integrity before moving
        dry_run: If True, simulate undo without actually moving files

    Returns:
        Summary of undo operations
    """
    undo_log = load_undo_log(undo_log_file)
    source_folder = Path(undo_log["source_folder"])

    summary = {
        "restored": 0,
        "skipped": 0,
        "errors": 0,
        "details": []
    }

    print(f"{'[DRY RUN] ' if dry_run else ''}Starting undo operation...")
    print(f"Original timestamp: {undo_log.get('timestamp', 'Unknown')}")
    print(f"Moves to reverse: {len(undo_log['moves'])}")
    print("-" * 50)

    # Process moves in reverse order (LIFO)
    for move in reversed(undo_log["moves"]):
        original_path = Path(move["original_path"])
        new_path = Path(move["new_path"])
        expected_hash = move.get("hash")

        # Check if file exists at new location
        if not new_path.exists():
            print(f"  SKIP: File not found at destination - {new_path.name}")
            summary["skipped"] += 1
            summary["details"].append({
                "file": str(new_path),
                "status": "skipped",
                "reason": "File not found at destination"
            })
            continue

        # Verify file integrity if hash is available and verification enabled
        if verify and expected_hash:
            if not verify_file_integrity(new_path, expected_hash):
                print(f"  WARN: Hash mismatch for {new_path.name} - file may have been modified")
                # Still proceed but note the warning

        # Check if original location already has a file
        if original_path.exists():
            print(f"  SKIP: Original location occupied - {original_path.name}")
            summary["skipped"] += 1
            summary["details"].append({
                "file": str(new_path),
                "status": "skipped",
                "reason": "Original location already has a file"
            })
            continue

        try:
            if not dry_run:
                # Ensure parent directory exists (should already, but be safe)
                original_path.parent.mkdir(parents=True, exist_ok=True)

                # Move file back to original location
                shutil.move(str(new_path), str(original_path))

            print(f"  {'WOULD RESTORE' if dry_run else 'RESTORED'}: {new_path.name} -> {original_path.parent.name}/")
            summary["restored"] += 1
            summary["details"].append({
                "file": str(new_path),
                "status": "restored",
                "original": str(original_path)
            })

        except (OSError, shutil.Error) as e:
            print(f"  ERROR: {new_path.name} - {e}")
            summary["errors"] += 1
            summary["details"].append({
                "file": str(new_path),
                "status": "error",
                "error": str(e)
            })

    print("-" * 50)
    print(f"{'[DRY RUN] ' if dry_run else ''}Undo complete!")
    print(f"  Restored: {summary['restored']}")
    print(f"  Skipped: {summary['skipped']}")
    print(f"  Errors: {summary['errors']}")

    # Clean up empty destination folders
    if not dry_run and summary["restored"] > 0:
        cleanup_count = cleanup_empty_folders(source_folder)
        if cleanup_count > 0:
            print(f"  Cleaned up {cleanup_count} empty folder(s)")

    # Optionally remove undo log after successful undo
    if not dry_run and summary["restored"] > 0 and summary["errors"] == 0:
        undo_log_file.unlink()
        print(f"\nUndo log removed: {undo_log_file}")

    return summary


def cleanup_empty_folders(folder: Path) -> int:
    """
    Remove empty subdirectories created during organization.
    Returns count of removed directories.
    """
    removed = 0

    for item in folder.iterdir():
        if item.is_dir():
            # Check if directory is empty
            try:
                next(item.iterdir())
            except StopIteration:
                # Directory is empty, remove it
                item.rmdir()
                removed += 1

    return removed


def main():
    """Main entry point for undo."""
    import sys

    # Default to looking for undo_log.json in current directory or specified folder
    if len(sys.argv) < 2:
        # Try current directory
        undo_log_file = Path.cwd() / "undo_log.json"
        if not undo_log_file.exists():
            print("Usage: python undo.py <undo_log_file> [--dry-run] [--no-verify]")
            print("Example: python undo.py ./test_folder/undo_log.json")
            print("         python undo.py ./test_folder/undo_log.json --dry-run")
            sys.exit(1)
    else:
        undo_log_file = Path(sys.argv[1])

    dry_run = "--dry-run" in sys.argv
    verify = "--no-verify" not in sys.argv

    try:
        undo_moves(undo_log_file, verify=verify, dry_run=dry_run)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
