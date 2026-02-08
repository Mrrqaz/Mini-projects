"""
SmartSort_Win - Analyzer Module
Analyzes file content to determine appropriate destination folders.
Uses pathlib for Windows-safe path handling.
"""

import json
from pathlib import Path
from typing import Optional


# Content-based classification rules
KEYWORD_RULES = {
    "Finance": ["invoice", "receipt", "payment", "bill", "tax", "financial", "budget", "expense"],
    "Work": ["meeting", "agenda", "project", "deadline", "report", "presentation", "memo", "schedule"],
    "Personal": ["diary", "personal", "family", "vacation", "birthday", "wedding"],
    "Code": ["function", "class", "import", "def ", "return", "const ", "let ", "var "],
    "Notes": ["note", "todo", "reminder", "idea", "brainstorm"],
}

# Extension-based classification (fallback)
EXTENSION_RULES = {
    "Images": [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".webp", ".ico"],
    "Documents": [".pdf", ".doc", ".docx", ".odt", ".rtf"],
    "Spreadsheets": [".xls", ".xlsx", ".csv", ".ods"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma"],
    "Video": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code": [".py", ".js", ".ts", ".java", ".cpp", ".c", ".h", ".cs", ".go", ".rs"],
    "Data": [".json", ".xml", ".yaml", ".yml", ".toml"],
}


def read_file_content(file_path: Path, max_bytes: int = 1024) -> Optional[str]:
    """
    Read the first max_bytes of a text file for content analysis.
    Returns None if file cannot be read as text.
    """
    try:
        with file_path.open("r", encoding="utf-8", errors="ignore") as f:
            return f.read(max_bytes).lower()
    except (OSError, UnicodeDecodeError):
        return None


def classify_by_content(content: str) -> Optional[str]:
    """
    Classify file based on content keywords.
    Returns the destination folder name or None if no match.
    """
    for folder, keywords in KEYWORD_RULES.items():
        for keyword in keywords:
            if keyword.lower() in content:
                return folder
    return None


def classify_by_extension(file_path: Path) -> str:
    """
    Classify file based on extension.
    Returns 'Docs' for text files, or appropriate category.
    """
    ext = file_path.suffix.lower()

    for folder, extensions in EXTENSION_RULES.items():
        if ext in extensions:
            return folder

    # Default categories for common text extensions
    if ext in [".txt", ".md", ".rst", ".log"]:
        return "Docs"

    return "Other"


def analyze_file(file_path: Path) -> str:
    """
    Analyze a single file and determine its destination folder.
    Prioritizes content-based classification over extension-based.
    """
    # Try content-based classification for text-readable files
    content = read_file_content(file_path)
    if content:
        content_category = classify_by_content(content)
        if content_category:
            return content_category

    # Fall back to extension-based classification
    return classify_by_extension(file_path)


def analyze_folder(source_folder: Path, output_file: Path = None) -> dict:
    """
    Analyze all files in a folder and generate a move plan.

    Args:
        source_folder: Path to the folder to analyze
        output_file: Optional path for the plan.json output

    Returns:
        Dictionary mapping source paths to destination folders
    """
    if not source_folder.exists():
        raise FileNotFoundError(f"Source folder not found: {source_folder}")

    if not source_folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {source_folder}")

    plan = {
        "source_folder": str(source_folder.resolve()),
        "files": []
    }

    # Analyze each file in the folder (non-recursive for safety)
    for item in source_folder.iterdir():
        if item.is_file():
            destination = analyze_file(item)
            plan["files"].append({
                "source": str(item.resolve()),
                "filename": item.name,
                "destination_folder": destination
            })

    # Sort files by destination for readability
    plan["files"].sort(key=lambda x: (x["destination_folder"], x["filename"]))

    # Write plan to file if output path specified
    if output_file is None:
        output_file = source_folder / "plan.json"

    with output_file.open("w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2)

    print(f"Analysis complete. Plan saved to: {output_file}")
    print(f"Total files analyzed: {len(plan['files'])}")

    # Print summary by destination
    destinations = {}
    for file_info in plan["files"]:
        dest = file_info["destination_folder"]
        destinations[dest] = destinations.get(dest, 0) + 1

    print("\nDestination summary:")
    for dest, count in sorted(destinations.items()):
        print(f"  {dest}: {count} file(s)")

    return plan


def main():
    """Main entry point for analyzer."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python analyzer.py <folder_path> [output_file]")
        print("Example: python analyzer.py ./test_folder ./plan.json")
        sys.exit(1)

    source_folder = Path(sys.argv[1])
    output_file = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    try:
        analyze_folder(source_folder, output_file)
    except (FileNotFoundError, NotADirectoryError) as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
