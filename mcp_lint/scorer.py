"""Quality scoring for MCP tool definitions."""


def score_tool(violations):
    """Calculate a quality score for a single tool.

    Args:
        violations: list of Violation objects for this tool.

    Returns:
        A dict with 'score', 'grade', 'errors', 'warnings', 'infos'.
    """
    max_score = 100
    penalty = sum(v.weight for v in violations)
    score = max(0, max_score - penalty)
    grade = _grade(score)

    errors = sum(1 for v in violations if v.severity == "error")
    warnings = sum(1 for v in violations if v.severity == "warn")
    infos = sum(1 for v in violations if v.severity == "info")

    return {
        "score": score,
        "grade": grade,
        "errors": errors,
        "warnings": warnings,
        "infos": infos,
    }


def score_tools(results):
    """Calculate scores for all tools.

    Args:
        results: dict from lint_tools() — tool_name -> violations.

    Returns:
        A dict with per-tool scores and an 'overall' score.
    """
    scores = {}
    all_scores = []

    for name, violations in results.items():
        if name == "_all":
            continue
        tool_score = score_tool(violations)
        scores[name] = tool_score
        all_scores.append(tool_score["score"])

    if all_scores:
        overall_score = sum(all_scores) // len(all_scores)
    else:
        overall_score = 100

    all_violations = results.get("_all", [])
    total_errors = sum(1 for v in all_violations if v.severity == "error")
    total_warnings = sum(1 for v in all_violations if v.severity == "warn")
    total_infos = sum(1 for v in all_violations if v.severity == "info")

    scores["overall"] = {
        "score": overall_score,
        "grade": _grade(overall_score),
        "errors": total_errors,
        "warnings": total_warnings,
        "infos": total_infos,
    }

    return scores


def _grade(score):
    """Convert a numeric score to a letter grade."""
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"
