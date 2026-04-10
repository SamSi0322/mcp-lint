"""Core linting engine for mcp-lint."""

from mcp_lint.rules import CATEGORY_CHECKERS, ALL_CATEGORIES


def lint_tool(tool, categories=None, all_tools=None):
    """Lint a single MCP tool definition.

    Args:
        tool: A dict representing an MCP tool definition.
        categories: Optional list of category names to check.
                   If None, all categories are checked.
        all_tools: Optional list of all tools (for cross-tool checks).

    Returns:
        A list of Violation objects.
    """
    if categories is None:
        categories = ALL_CATEGORIES

    violations = []
    for cat in categories:
        checker = CATEGORY_CHECKERS.get(cat)
        if checker:
            results = checker(tool, all_tools=all_tools)
            for v in results:
                if not v.tool_name:
                    v.tool_name = tool.get("name", "<unnamed>")
            violations.extend(results)

    return violations


def lint_tools(tools, categories=None):
    """Lint multiple MCP tool definitions.

    Args:
        tools: A list of tool dicts.
        categories: Optional list of category names to check.

    Returns:
        A dict mapping tool name -> list of Violations,
        plus an "_all" key with all violations.
    """
    results = {}
    all_violations = []

    for tool in tools:
        name = tool.get("name", "<unnamed>")
        violations = lint_tool(tool, categories=categories, all_tools=tools)
        results[name] = violations
        all_violations.extend(violations)

    results["_all"] = all_violations
    return results
