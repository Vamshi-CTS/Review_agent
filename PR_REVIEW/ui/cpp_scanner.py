"""
Scan entire C/C++ codebases.
"""
import os
from pathlib import Path
from analyzers.pattern_detector import detect_patterns
from analyzers.diff_parser import ChangedLine


class CppScanner:
    C_CPP_EXTENSIONS = {'.cpp', '.cc', '.cxx', '.c', '.h', '.hpp', '.hxx'}
    SKIP_DIRS = {'.git', 'build', 'dist', 'venv', '__pycache__', 'cmake-build-debug'}
    
    def __init__(self, root_path):
        self.root_path = Path(root_path)
        if not self.root_path.exists():
            raise ValueError(f"Path does not exist: {root_path}")
        if not self.root_path.is_dir():
            raise ValueError(f"Not a directory: {root_path}")
    
    def find_cpp_files(self):
        files = []
        for root, dirs, file_list in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if d not in self.SKIP_DIRS]
            for f in file_list:
                if f.endswith(tuple(self.C_CPP_EXTENSIONS)):
                    files.append(Path(root) / f)
        return sorted(files)
    
    def scan_file(self, file_path):
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
        except Exception as e:
            return {"path": str(file_path), "filename": file_path.name, 
                    "findings": [], "lines": 0, "error": str(e)}
        
        lines = content.split('\n')
        changed = []
        for i, line in enumerate(lines):
            if line.strip():
                changed.append(ChangedLine(
                    file=str(file_path.relative_to(self.root_path)),
                    line_number=i + 1,
                    content=line,
                    change_type="existing"
                ))
        
        findings = detect_patterns(changed)
        return {
            "path": str(file_path.relative_to(self.root_path)),
            "filename": file_path.name,
            "findings": findings,
            "lines": len(lines),
            "size_bytes": file_path.stat().st_size
        }
    
    def scan_repository(self):
        files = self.find_cpp_files()
        if not files:
            return {
                "root": str(self.root_path),
                "files_scanned": 0,
                "files": [],
                "summary": {
                    "total_files": 0, "total_lines": 0, "total_findings": 0,
                    "critical": 0, "high": 0, "medium": 0, "low": 0
                },
                "error": "No C/C++ files found"
            }
        
        file_results = []
        all_findings = []
        total_lines = 0
        
        for fp in files:
            result = self.scan_file(fp)
            file_results.append(result)
            all_findings.extend(result["findings"])
            total_lines += result["lines"]
        
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for f in all_findings:
            sev = f.get("severity", "medium")
            counts[sev] = counts.get(sev, 0) + 1
        
        return {
            "root": str(self.root_path),
            "files_scanned": len(files),
            "files": file_results,
            "summary": {
                "total_files": len(files),
                "total_lines": total_lines,
                "total_findings": len(all_findings),
                "critical": counts["critical"],
                "high": counts["high"],
                "medium": counts["medium"],
                "low": counts["low"],
                "files_with_issues": sum(1 for f in file_results if f["findings"])
            }
        }
