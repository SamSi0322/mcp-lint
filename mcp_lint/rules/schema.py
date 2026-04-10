"""Schema quality rules: JSON Schema correctness and best practices."""

from mcp_lint.rules.base import Violation

SCHEMA_RULES = {
    "J001": "inputSchema is not a valid JSON Schema object",
    "J002": "Property type 'object' has no properties defined",
    "J003": "Array type has no items defined",
    "J004": "Enum has fewer than 2 values",
    "J005": "Enum has more than 20 values",
    "J006": "Deeply nested schema (>3 levels)",
    "J007": "Schema uses allOf/anyOf/oneOf (complex for LLMs)",
    "J008": "Property has no type defined",
}

_MAX_ENUM_VALUES = 20
_MAX_NESTING_DEPTH = 3


def check_schema(tool, all_tools=None):
    """Check schema quality rules for a single tool. Returns list of Violations."""
    violations = []
    name = tool.get("name", "")
    schema = tool.get("inputSchema")

    if schema is None:
        return violations  # D006 handles this.

    # J001: Not a valid schema object
    if not isinstance(schema, dict):
        violations.append(Violation(
            "J001", "error",
            "inputSchema is not a valid JSON Schema object",
            3, name,
            fix="inputSchema must be a JSON object with at least 'type' and 'properties'.",
        ))
        return violations

    if schema.get("type") not in (None, "object"):
        violations.append(Violation(
            "J001", "error",
            f"inputSchema type is '{schema.get('type')}', expected 'object'",
            3, name,
            fix="Set inputSchema type to 'object'.",
        ))

    properties = schema.get("properties", {})

    # Check for allOf/anyOf/oneOf at top level
    for combiner in ("allOf", "anyOf", "oneOf"):
        if combiner in schema:
            violations.append(Violation(
                "J007", "warn",
                f"Schema uses '{combiner}' — this can be complex for LLMs to understand",
                2, name,
                fix=f"Flatten the schema instead of using '{combiner}' for better LLM compatibility.",
            ))

    # Check each property
    for prop_name, prop_schema in properties.items():
        if not isinstance(prop_schema, dict):
            continue
        _check_property(prop_schema, prop_name, name, violations, depth=1)

    return violations


def _check_property(schema, path, tool_name, violations, depth):
    """Recursively check a property schema."""

    prop_type = schema.get("type")

    # J008: No type defined
    if prop_type is None and not any(k in schema for k in ("allOf", "anyOf", "oneOf", "enum", "$ref")):
        violations.append(Violation(
            "J008", "warn",
            f"Property '{path}' has no type defined",
            2, tool_name,
            fix=f"Add a 'type' to property '{path}'.",
        ))

    # J002: Object without properties
    if prop_type == "object" and "properties" not in schema:
        violations.append(Violation(
            "J002", "warn",
            f"Property '{path}' is type 'object' but has no properties defined",
            2, tool_name,
            fix=f"Define 'properties' for the object '{path}', or use a more specific type.",
        ))

    # J003: Array without items
    if prop_type == "array" and "items" not in schema:
        violations.append(Violation(
            "J003", "warn",
            f"Property '{path}' is type 'array' but has no 'items' defined",
            2, tool_name,
            fix=f"Define 'items' for the array '{path}' to specify element type.",
        ))

    # J004/J005: Enum size
    enum_values = schema.get("enum")
    if enum_values is not None:
        if isinstance(enum_values, list):
            if len(enum_values) < 2:
                violations.append(Violation(
                    "J004", "warn",
                    f"Property '{path}' enum has {len(enum_values)} value(s) — not useful",
                    2, tool_name,
                    fix=f"An enum with fewer than 2 values isn't useful. "
                        f"Use a constant or remove the enum.",
                ))
            elif len(enum_values) > _MAX_ENUM_VALUES:
                violations.append(Violation(
                    "J005", "warn",
                    f"Property '{path}' has {len(enum_values)} enum values "
                    f"(max recommended: {_MAX_ENUM_VALUES})",
                    2, tool_name,
                    fix=f"Consider using a description instead of a large enum, "
                        f"or split into categories.",
                ))

    # J006: Deep nesting
    if depth > _MAX_NESTING_DEPTH:
        violations.append(Violation(
            "J006", "warn",
            f"Schema nesting depth: {depth} at '{path}' (max recommended: {_MAX_NESTING_DEPTH})",
            2, tool_name,
            fix="Flatten the schema to reduce nesting depth for LLM compatibility.",
        ))

    # Check for combiners in nested properties
    for combiner in ("allOf", "anyOf", "oneOf"):
        if combiner in schema:
            violations.append(Violation(
                "J007", "warn",
                f"Property '{path}' uses '{combiner}' — complex for LLMs",
                2, tool_name,
                fix=f"Flatten '{path}' instead of using '{combiner}'.",
            ))

    # Recurse into nested properties
    if prop_type == "object" and "properties" in schema:
        for sub_name, sub_schema in schema["properties"].items():
            if isinstance(sub_schema, dict):
                _check_property(
                    sub_schema, f"{path}.{sub_name}", tool_name,
                    violations, depth + 1,
                )

    # Recurse into array items
    if prop_type == "array" and "items" in schema:
        items = schema["items"]
        if isinstance(items, dict):
            _check_property(
                items, f"{path}[]", tool_name,
                violations, depth + 1,
            )
