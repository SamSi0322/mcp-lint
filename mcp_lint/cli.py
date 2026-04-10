"""Command-line interface for mcp-lint."""

import argparse
import os
import sys

from mcp_lint import __version__
from mcp_lint.loader import load_tools, load_config
from mcp_lint.linter import lint_tools
from mcp_lint.scorer import score_tools
from mcp_lint.reporter import report_text, report_json


def build_parser():
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="mcp-lint",
        description="ESLint for MCP servers. Lints MCP tool definitions for quality, "
                    "security, and protocol compliance.",
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Path to a JSON file containing MCP tool definitions",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"mcp-lint {__version__}",
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        help="Path to an MCP client config file (e.g. claude_desktop_config.json)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed output with fix suggestions per violation",
    )
    parser.add_argument(
        "--rules",
        metavar="CATEGORIES",
        help="Comma-separated list of rule categories to check "
             "(clarity, completeness, conciseness, consistency, safety, schema)",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Show fix suggestions",
    )
    parser.add_argument(
        "--score-only",
        action="store_true",
        help="Show only the overall score (for CI)",
    )
    parser.add_argument(
        "--min-score",
        type=int,
        metavar="N",
        help="Minimum acceptable score (exit 1 if below)",
    )
    return parser


def main(argv=None):
    """Main entry point for the CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.file and not args.config:
        parser.print_help()
        return 1

    # Parse categories
    categories = None
    if args.rules:
        categories = [c.strip() for c in args.rules.split(",")]

    # Load tools
    try:
        if args.config:
            server_tools = load_config(args.config)
            tools = []
            for server_name, server_tool_list in server_tools.items():
                tools.extend(server_tool_list)
            source_name = os.path.basename(args.config)
        else:
            tools = load_tools(args.file)
            source_name = os.path.basename(args.file)
    except (FileNotFoundError, ValueError, Exception) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if not tools:
        print("No tools found to lint.", file=sys.stderr)
        return 1

    # Lint
    results = lint_tools(tools, categories=categories)

    # Score
    scores = score_tools(results)

    # Report
    if args.format == "json":
        output = report_json(tools, results, scores, source_name=source_name)
    else:
        output = report_text(
            tools, results, scores,
            source_name=source_name,
            verbose=args.verbose,
            show_fixes=args.fix,
            score_only=args.score_only,
        )

    print(output)

    # Check minimum score
    overall_score = scores.get("overall", {}).get("score", 0)
    if args.min_score is not None and overall_score < args.min_score:
        if not args.score_only:
            print(
                f"\nScore {overall_score} is below minimum threshold {args.min_score}",
                file=sys.stderr,
            )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
