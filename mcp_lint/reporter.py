"""Output formatting for mcp-lint results."""

import json

from mcp_lint import __version__
from mcp_lint.fixer import get_fix_suggestions, format_fix_suggestions


def report_text(tools, results, scores, source_name="tools.json", verbose=False,
                show_fixes=False, score_only=False):
    """Generate a human-readable text report.

    Args:
        tools: list of tool dicts.
        results: dict from lint_tools().
        scores: dict from score_tools().
        source_name: display name for the source file.
        verbose: if True, show all details.
        show_fixes: if True, append fix suggestions.
        score_only: if True, show only the score line.

    Returns:
        A string with the full report.
    """
    overall = scores.get("overall", {})

    if score_only:
        return f"{overall.get('score', 0)}/100 [{overall.get('grade', '?')}]"

    lines = [
        f"mcp-lint v{__version__} -- MCP Tool Quality Linter",
        "=" * 43,
        "",
        f"Linting: {source_name} ({len(tools)} tool{'s' if len(tools) != 1 else ''})",
        "",
    ]

    for tool in tools:
        name = tool.get("name", "<unnamed>")
        tool_score = scores.get(name, {})
        score_val = tool_score.get("score", 0)
        grade = tool_score.get("grade", "?")
        violations = results.get(name, [])

        # Tool header with dotted line to score
        header = f"  {name} "
        dots = "." * max(2, 50 - len(header))
        lines.append(f"{header}{dots} {score_val}/100 [{grade}]")

        if violations:
            for v in violations:
                sev_tag = _severity_tag(v.severity)
                lines.append(f"    {v.rule_id} [{sev_tag}] {v.message}")
                if verbose and v.fix:
                    lines.append(f"      Fix: {v.fix}")
        else:
            lines.append("    No issues found!")

        lines.append("")

    # Summary
    lines.append("=" * 43)
    lines.append(
        f"Overall Score: {overall.get('score', 0)}/100 [{overall.get('grade', '?')}]"
    )
    lines.append(
        f"  Errors: {overall.get('errors', 0)} | "
        f"Warnings: {overall.get('warnings', 0)} | "
        f"Info: {overall.get('infos', 0)}"
    )

    if show_fixes:
        suggestions = get_fix_suggestions(results)
        lines.append(format_fix_suggestions(suggestions))

    lines.append("")
    return "\n".join(lines)


def report_json(tools, results, scores, source_name="tools.json"):
    """Generate a JSON report.

    Returns a JSON string.
    """
    output = {
        "version": __version__,
        "source": source_name,
        "tool_count": len(tools),
        "tools": {},
        "overall": scores.get("overall", {}),
    }

    for tool in tools:
        name = tool.get("name", "<unnamed>")
        tool_violations = results.get(name, [])
        tool_score = scores.get(name, {})
        output["tools"][name] = {
            "score": tool_score,
            "violations": [v.to_dict() for v in tool_violations],
        }

    return json.dumps(output, indent=2)


def _severity_tag(severity):
    if severity == "error":
        return "error"
    elif severity == "warn":
        return "warn"
    else:
        return "info"
