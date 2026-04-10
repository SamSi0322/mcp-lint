"""Completeness rules: Are all parameters documented with types and descriptions?"""

from mcp_lint.rules.base import Violation

COMPLETENESS_RULES = {
    "D001": "Parameter missing description",
    "D002": "Parameter missing type",
    "D003": "Required field not set on inputSchema",
    "D004": "Optional parameter has no default documented",
    "D005": "Enum parameter has no description of what values mean",
    "D006": "No inputSchema defined",
}


def check_completeness(tool, all_tools=None):
    """Check completeness rules for a single tool. Returns list of Violations."""
    violations = []
    name = tool.get("name", "")
    schema = tool.get("inputSchema")

    # D006: No inputSchema
    if schema is None:
        violations.append(Violation(
            "D006", "info",
            "No inputSchema defined — tool takes no parameters?",
            1, name,
            fix="Add an inputSchema even if the tool has no parameters: "
                '{"type": "object", "properties": {}}',
        ))
        return violations

    if not isinstance(schema, dict):
        violations.append(Violation(
            "D006", "error",
            "inputSchema is not a JSON object",
            3, name,
            fix="inputSchema must be a JSON object with 'type', 'properties', etc.",
        ))
        return violations

    properties = schema.get("properties", {})
    required_fields = set(schema.get("required", []))

    # D003: No required field set
    if properties and not schema.get("required"):
        violations.append(Violation(
            "D003", "warn",
            "No 'required' field set on inputSchema — are all parameters optional?",
            2, name,
            fix="Add a 'required' array listing parameters that must be provided.",
        ))

    for param_name, param_schema in properties.items():
        if not isinstance(param_schema, dict):
            continue

        # D001: Missing description
        if not param_schema.get("description"):
            violations.append(Violation(
                "D001", "warn",
                f"Parameter '{param_name}' has no description",
                2, name,
                fix=f"Add a 'description' to parameter '{param_name}' explaining what it does.",
            ))

        # D002: Missing type
        if not param_schema.get("type"):
            violations.append(Violation(
                "D002", "warn",
                f"Parameter '{param_name}' has no type defined",
                2, name,
                fix=f"Add a 'type' to parameter '{param_name}' (e.g. 'string', 'number', 'boolean').",
            ))

        # D004: Optional param without default documented
        if param_name not in required_fields and required_fields:
            desc = param_schema.get("description", "").lower()
            has_default_info = any(
                kw in desc for kw in ["default", "defaults to", "if not provided", "optional"]
            )
            if not has_default_info and "default" not in param_schema:
                violations.append(Violation(
                    "D004", "info",
                    f"Optional parameter '{param_name}' — default value not documented",
                    1, name,
                    fix=f"Document the default value for '{param_name}' in its description "
                        f"or add a 'default' field.",
                ))

        # D005: Enum without descriptions
        if param_schema.get("enum") and not param_schema.get("description"):
            violations.append(Violation(
                "D005", "info",
                f"Enum parameter '{param_name}' has no description of what values mean",
                1, name,
                fix=f"Add a description to '{param_name}' explaining what each enum value does.",
            ))

    return violations
