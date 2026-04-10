"""Consistency rules: Do naming conventions follow patterns?"""

import re

from mcp_lint.rules.base import Violation

CONSISTENCY_RULES = {
    "N001": "Tool name not snake_case",
    "N002": "Tool name uses abbreviations",
    "N003": "Parameter names inconsistent (mix of camelCase and snake_case)",
    "N004": "Inconsistent naming across tools (some use prefix, others don't)",
    "N005": "Tool name too long (>40 chars) or too short (<3 chars)",
}

_COMMON_ABBREVIATIONS = {
    "msg", "usr", "btn", "cfg", "env", "db", "req", "res", "err",
    "info", "auth", "admin", "impl", "util", "tmp", "str", "num",
    "bool", "obj", "arr", "fn", "cb", "ctx", "opts", "args", "params",
    "enc", "dec", "fmt", "val", "idx", "len", "cnt", "ptr", "src",
    "dst", "prev", "curr", "max", "min", "avg",
}

# Abbreviations that are also common standalone words -- don't flag these.
_SAFE_ABBREVIATIONS = {
    "info", "auth", "admin", "env", "max", "min", "avg", "err",
}

_SNAKE_CASE_RE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
_CAMEL_CASE_RE = re.compile(r"[a-z][A-Z]")

_MAX_NAME_LEN = 40
_MIN_NAME_LEN = 3


def _is_snake_case(name):
    return bool(_SNAKE_CASE_RE.match(name))


def _has_camel_case(name):
    return bool(_CAMEL_CASE_RE.search(name))


def check_consistency(tool, all_tools=None):
    """Check consistency rules for a single tool. Returns list of Violations."""
    violations = []
    name = tool.get("name", "")

    if not name:
        return violations

    # N001: Not snake_case
    if not _is_snake_case(name):
        violations.append(Violation(
            "N001", "warn",
            f"Tool name '{name}' is not snake_case",
            2, name,
            fix=f"Rename to snake_case: '{_to_snake_case(name)}'",
        ))

    # N002: Uses abbreviations
    parts = name.lower().split("_")
    abbrevs_found = []
    for part in parts:
        if part in _COMMON_ABBREVIATIONS and part not in _SAFE_ABBREVIATIONS:
            abbrevs_found.append(part)
    if abbrevs_found:
        violations.append(Violation(
            "N002", "warn",
            f"Tool name uses abbreviations: {', '.join(abbrevs_found)}",
            2, name,
            fix="Use full words instead of abbreviations for clarity.",
        ))

    # N005: Name too long or too short
    if len(name) > _MAX_NAME_LEN:
        violations.append(Violation(
            "N005", "warn",
            f"Tool name is {len(name)} chars (max recommended: {_MAX_NAME_LEN})",
            2, name,
            fix=f"Shorten the tool name to under {_MAX_NAME_LEN} characters.",
        ))
    elif len(name) < _MIN_NAME_LEN:
        violations.append(Violation(
            "N005", "warn",
            f"Tool name is {len(name)} chars (min recommended: {_MIN_NAME_LEN})",
            2, name,
            fix=f"Use a more descriptive name (at least {_MIN_NAME_LEN} characters).",
        ))

    # N003: Mixed naming in parameters
    schema = tool.get("inputSchema", {})
    if isinstance(schema, dict):
        properties = schema.get("properties", {})
        if len(properties) >= 2:
            snake_params = []
            camel_params = []
            for pname in properties:
                if _is_snake_case(pname):
                    snake_params.append(pname)
                elif _has_camel_case(pname):
                    camel_params.append(pname)
            if snake_params and camel_params:
                violations.append(Violation(
                    "N003", "warn",
                    f"Parameter names mix camelCase ({', '.join(camel_params[:2])}) "
                    f"and snake_case ({', '.join(snake_params[:2])})",
                    2, name,
                    fix="Pick one naming convention for all parameters (snake_case recommended).",
                ))

    # N004: Inconsistent naming across tools
    if all_tools and len(all_tools) >= 2:
        prefixed = []
        unprefixed = []
        common_prefixes = {"get_", "set_", "create_", "delete_", "update_", "list_",
                           "search_", "find_", "send_", "read_", "write_", "run_"}
        for t in all_tools:
            tname = t.get("name", "")
            has_prefix = any(tname.startswith(p) for p in common_prefixes)
            if has_prefix:
                prefixed.append(tname)
            else:
                unprefixed.append(tname)
        # Flag if some tools use common prefixes and others don't
        if prefixed and unprefixed and name in unprefixed:
            violations.append(Violation(
                "N004", "info",
                f"Some tools use verb prefixes ({', '.join(prefixed[:2])}) "
                f"but '{name}' does not",
                1, name,
                fix="Consider using consistent verb prefixes across all tools.",
            ))

    return violations


def _to_snake_case(name):
    """Convert a name to snake_case."""
    # Insert underscore before uppercase letters
    s1 = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1)
    return s2.lower().replace("-", "_").replace(" ", "_")
