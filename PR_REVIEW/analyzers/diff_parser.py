"""
Parse unified diffs and extract only the changed lines
for focused review.
"""
from dataclasses import dataclass
from typing import Dict, List, Set
import re


@dataclass
class ChangedLine:
    file: str
    line_number: int
    content: str
    change_type: str  # "added" | "modified"


@dataclass
class FileDiff:
    filename: str
    language: str  # "c" | "cpp" | "header" | "other"
    added_lines: List[ChangedLine]
    removed_lines: List[ChangedLine]
    full_patch: str


def detect_language(filename: str) -> str:
    if filename.endswith((".cpp", ".cc", ".cxx")):
        return "cpp"
    if filename.endswith(".c"):
        return "c"
    if filename.endswith((".h", ".hpp", ".hxx")):
        return "header"
    return "other"


def parse_unified_diff(diff_text: str) -> List[FileDiff]:
    """Parse GitHub-style unified diff into structured FileDiff objects."""
    files = []
    current_file = None
    current_line_no = 0
    added_lines = []
    removed_lines = []
    full_patch_lines = []

    for line in diff_text.split("\n"):
        if line.startswith("diff --git"):
            # Save previous file
            if current_file:
                files.append(FileDiff(
                    filename=current_file,
                    language=detect_language(current_file),
                    added_lines=added_lines,
                    removed_lines=removed_lines,
                    full_patch="\n".join(full_patch_lines)
                ))
            # Extract filename
            match = re.search(r"b/(.+)$", line)
            current_file = match.group(1) if match else "unknown"
            added_lines = []
            removed_lines = []
            full_patch_lines = []
        elif line.startswith("@@"):
            # Parse hunk header: @@ -old_start,old_count +new_start,new_count @@
            match = re.search(r"\+(\d+)", line)
            if match:
                current_line_no = int(match.group(1))
        elif line.startswith("+") and not line.startswith("+++"):
            added_lines.append(ChangedLine(
                file=current_file,
                line_number=current_line_no,
                content=line[1:],
                change_type="added"
            ))
            full_patch_lines.append(line)
            current_line_no += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed_lines.append(ChangedLine(
                file=current_file,
                line_number=current_line_no,
                content=line[1:],
                change_type="removed"
            ))
            full_patch_lines.append(line)
        elif line.startswith(" "):
            full_patch_lines.append(line)
            current_line_no += 1

    # Save last file
    if current_file:
        files.append(FileDiff(
            filename=current_file,
            language=detect_language(current_file),
            added_lines=added_lines,
            removed_lines=removed_lines,
            full_patch="\n".join(full_patch_lines)
        ))

    return files


def filter_reviewable_files(files: List[FileDiff]) -> List[FileDiff]:
    """Keep only C/C++ files for review."""
    return [f for f in files if f.language in ("c", "cpp", "header")]
