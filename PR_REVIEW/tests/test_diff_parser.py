"""Tests for diff_parser."""
from analyzers.diff_parser import parse_unified_diff, detect_language, filter_reviewable_files, FileDiff


def test_detect_cpp():
    assert detect_language("main.cpp") == "cpp"


def test_detect_c():
    assert detect_language("main.c") == "c"


def test_detect_header():
    assert detect_language("main.h") == "header"


def test_parse_simple_addition():
    diff = """diff --git a/test.cpp b/test.cpp
@@ -1,3 +1,4 @@
 int main() {
+    int x = 5;
     return 0;
 }"""
    files = parse_unified_diff(diff)
    assert len(files) == 1
    assert files[0].filename == "test.cpp"
    assert len(files[0].added_lines) == 1
    assert files[0].added_lines[0].line_number == 2


def test_filter_reviewable():
    files = [
        FileDiff("a.cpp", "cpp", [], [], ""),
        FileDiff("b.py", "other", [], [], ""),
        FileDiff("c.h", "header", [], [], "")
    ]
    result = filter_reviewable_files(files)
    assert len(result) == 2
