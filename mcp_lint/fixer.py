"""Auto-fix suggestion generation for MCP tool definitions."""


def get_fix_suggestions(results):
    """Generate grouped fix suggestions from lint results.

    Args:
        results: dict from lint_tools() — tool_name -> violations.

    Returns:
        A list of suggestion dicts sorted by impact (most tools affected first).
    """
    # Group violations by rule_id and fix message.
    fix_groups = {}
    for name, violations in results.items():
        if name == "_all":
            continue
        for v in violations:
            if v.fix:
                key = v.rule_id
                if key not in fix_groups:
                    fix_groups[key] = {
                        "rule_id": v.rule_id,
                        "severity": v.severity,
                        "fix": v.fix,
                        "message": v.message,
                        "tools_affected": set(),
                    }
                fix_groups[key]["tools_affected"].add(name)

    suggestions = []
    for key, group in fix_groups.items():
        suggestions.append({
            "rule_id": group["rule_id"],
            "severity": group["severity"],
            "fix": group["fix"],
            "message": group["message"],
            "tools_affected": sorted(group["tools_affected"]),
            "count": len(group["tools_affected"]),
        })

    # Sort by severity (error first), then by count (most affected first).
    severity_order = {"error": 0, "warn": 1, "info": 2}
    suggestions.sort(key=lambda s: (severity_order.get(s["severity"], 9), -s["count"]))

    return suggestions


def format_fix_suggestions(suggestions, max_suggestions=10):
    """Format fix suggestions as a human-readable string.

    Returns a multi-line string.
    """
    if not suggestions:
        return "  No fix suggestions -- all looks good!"

    lines = ["", "  Top issues to fix:"]
    for i, s in enumerate(suggestions[:max_suggestions], 1):
        affected = ", ".join(s["tools_affected"])
        lines.append(
            f"  {i}. [{s['rule_id']}] {s['fix']}"
        )
        lines.append(
            f"     ({s['count']} tool{'s' if s['count'] != 1 else ''} affected: {affected})"
        )

    return "\n".join(lines)
