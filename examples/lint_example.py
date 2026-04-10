"""Programmatic usage example for mcp-lint."""

import json
import os
import sys

# Add parent dir to path so we can import mcp_lint without installing.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_lint.loader import load_tools
from mcp_lint.linter import lint_tools
from mcp_lint.scorer import score_tools
from mcp_lint.reporter import report_text, report_json
from mcp_lint.fixer import get_fix_suggestions


def main():
    # Load tools from the examples directory.
    examples_dir = os.path.dirname(os.path.abspath(__file__))

    print("=== Linting good_tools.json ===\n")
    good_tools = load_tools(os.path.join(examples_dir, "good_tools.json"))
    results = lint_tools(good_tools)
    scores = score_tools(results)
    print(report_text(good_tools, results, scores, source_name="good_tools.json"))

    print("\n=== Linting bad_tools.json ===\n")
    bad_tools = load_tools(os.path.join(examples_dir, "bad_tools.json"))
    results = lint_tools(bad_tools)
    scores = score_tools(results)
    print(report_text(bad_tools, results, scores, source_name="bad_tools.json",
                      show_fixes=True))

    print("\n=== JSON output for bad_tools.json ===\n")
    print(report_json(bad_tools, results, scores, source_name="bad_tools.json"))

    print("\n=== Fix suggestions ===\n")
    suggestions = get_fix_suggestions(results)
    for s in suggestions:
        print(f"  [{s['rule_id']}] {s['fix']}")
        print(f"    Affects: {', '.join(s['tools_affected'])}")


if __name__ == "__main__":
    main()
