"""
SmartSort_Win - Main Entry Point
A context-aware file organizer for Windows.
"""

import sys
from pathlib import Path

from analyzer import analyze_folder
from mover import move_files


def organize(folder_path: Path, dry_run: bool = False) -> None:
    """
    Complete workflow: analyze folder and move files.

    Args:
        folder_path: Path to folder to organize
        dry_run: If True, show what would happen without moving files
    """
    print("=" * 60)
    print("SmartSort_Win - Context-Aware File Organizer")
    print("=" * 60)
    print()

    # Step 1: Analyze folder and create plan
    print("[Step 1/2] Analyzing folder contents...")
    print()
    plan_file = folder_path / "plan.json"
    analyze_folder(folder_path, plan_file)

    print()

    # Step 2: Execute the plan
    print("[Step 2/2] Organizing files...")
    print()
    move_files(plan_file, dry_run=dry_run)

    if not dry_run:
        # Clean up plan file after successful execution
        plan_file.unlink()
        print(f"\nPlan file cleaned up.")

    print()
    print("=" * 60)
    print("Organization complete!")
    print("=" * 60)


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("SmartSort_Win - Context-Aware File Organizer")
        print()
        print("Usage:")
        print("  python smartsort.py <folder_path> [--dry-run]")
        print()
        print("Examples:")
        print("  python smartsort.py ./Downloads")
        print("  python smartsort.py ./test_folder --dry-run")
        print()
        print("To undo organization:")
        print("  python undo.py <folder_path>/undo_log.json")
        sys.exit(1)

    folder_path = Path(sys.argv[1])
    dry_run = "--dry-run" in sys.argv

    if not folder_path.exists():
        print(f"Error: Folder not found: {folder_path}")
        sys.exit(1)

    if not folder_path.is_dir():
        print(f"Error: Not a directory: {folder_path}")
        sys.exit(1)

    try:
        organize(folder_path, dry_run=dry_run)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
