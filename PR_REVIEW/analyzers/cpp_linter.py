"""
Wrapper around cppcheck and clang-tidy for static analysis.
Results are merged into LLM findings.
"""
import subprocess
import json
import tempfile
import os
from typing import List, Dict
from dataclasses import dataclass


@dataclass
class StaticFinding:
    file: str
    line: int
    severity: str  # "error" | "warning" | "style" | "performance" | "information"
    message: str
    tool: str  # "cppcheck" | "clang-tidy"
    check_id: str = ""


SEVERITY_MAP = {
    "error": "critical",
    "warning": "high",
    "style": "medium",
    "performance": "high",
    "information": "low",
    "portability": "medium"
}


def run_cppcheck(file_path: str, file_content: str) -> List[StaticFinding]:
    """Run cppcheck on file content."""
    findings = []

    # Write content to temp file
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=os.path.splitext(file_path)[1], delete=False
    ) as f:
        f.write(file_content)
        tmp_path = f.name

    try:
        # Run cppcheck with JSON output
        result = subprocess.run(
            [
                "cppcheck",
                "--enable=all",
                "--inconclusive",
                "--quiet",
                "--template={file}:{line}:{severity}:{id}:{message}",
                tmp_path
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        for line in result.stdout.split("\n"):
            if not line.strip():
                continue
            try:
                parts = line.split(":", 4)
                if len(parts) < 5:
                    continue
                _, line_no, severity, check_id, message = parts
                findings.append(StaticFinding(
                    file=file_path,
                    line=int(line_no),
                    severity=SEVERITY_MAP.get(severity, "medium"),
                    message=message.strip(),
                    tool="cppcheck",
                    check_id=check_id
                ))
            except (ValueError, IndexError):
                continue
    finally:
        os.unlink(tmp_path)

    return findings


def run_clang_tidy(file_path: str, file_content: str) -> List[StaticFinding]:
    """Run clang-tidy on file content."""
    findings = []

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=os.path.splitext(file_path)[1], delete=False
    ) as f:
        f.write(file_content)
        tmp_path = f.name

    try:
        result = subprocess.run(
            [
                "clang-tidy",
                tmp_path,
                "--quiet",
                "-checks=*",
                "--", "-std=c++17"
            ],
            capture_output=True,
            text=True,
            timeout=60
        )

        # Parse clang-tidy YAML output (simplified)
        for line in (result.stdout + result.stderr).split("\n"):
            if ":" in line and ("warning:" in line or "error:" in line):
                try:
                    # Format: file:line:col: warning: message [check-name]
                    parts = line.split(":", 4)
                    if len(parts) < 5:
                        continue
                    _, line_no, _, level_msg = parts[0], parts[1], parts[2], parts[4]
                    if "warning:" in level_msg:
                        sev = "medium"
                        msg_part = level_msg.split("warning:")[1]
                    elif "error:" in level_msg:
                        sev = "critical"
                        msg_part = level_msg.split("error:")[1]
                    else:
                        continue
                    # Extract check name in brackets
                    check_id = ""
                    if "[" in msg_part and "]" in msg_part:
                        check_id = msg_part[msg_part.index("[")+1:msg_part.index("]")]

                    findings.append(StaticFinding(
                        file=file_path,
                        line=int(line_no),
                        severity=sev,
                        message=msg_part.split("[")[0].strip(),
                        tool="clang-tidy",
                        check_id=check_id
                    ))
                except (ValueError, IndexError):
                    continue
    finally:
        os.unlink(tmp_path)

    return findings


def analyze_file(file_path: str, file_content: str) -> List[StaticFinding]:
    """Run all static analyzers and merge results."""
    findings = []
    findings.extend(run_cppcheck(file_path, file_content))
    findings.extend(run_clang_tidy(file_path, file_content))
    return findings
