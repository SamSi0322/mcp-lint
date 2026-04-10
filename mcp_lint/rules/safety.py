"""Safety rules: Detect dangerous patterns without proper warnings."""

import re

from mcp_lint.rules.base import Violation

SAFETY_RULES = {
    "S001": "Tool executes shell commands",
    "S002": "Tool accesses file system without path validation warning",
    "S003": "Tool makes network requests without URL validation",
    "S004": "Tool modifies database without confirmation parameter",
    "S005": "Tool description doesn't mention side effects for destructive operations",
    "S006": "Parameter accepts arbitrary code/eval",
    "S007": "Tool has no rate limiting or pagination for list operations",
}

_SHELL_KEYWORDS = [
    "execute", "run command", "shell", "subprocess", "bash", "cmd",
    "terminal", "command line", "exec command", "system command",
    "run script", "shell command",
]

_FILE_KEYWORDS = [
    "write file", "delete file", "modify file", "create file", "remove file",
    "write to", "save to", "overwrite", "truncate file",
    "remove directory", "delete directory", "create directory",
]

_NETWORK_KEYWORDS = [
    "http request", "fetch url", "download", "upload", "send request",
    "api call", "web request", "post request", "get request",
    "make request", "call api", "call endpoint",
]

_DB_KEYWORDS = [
    "delete", "drop", "truncate", "update", "insert", "alter table",
    "modify record", "remove record", "write to database",
]

_CODE_KEYWORDS = [
    "eval", "exec", "compile", "interpret", "run code",
    "execute code", "dynamic code", "arbitrary code",
]

_FILE_SAFETY_INDICATORS = [
    "validate", "validation", "sanitize", "whitelist", "allowlist",
    "restricted", "safe", "permission", "authorized",
]

_NETWORK_SAFETY_INDICATORS = [
    "validate", "validation", "sanitize", "whitelist", "allowlist",
    "restricted", "trusted", "allowed domains", "safe",
]

_DESTRUCTIVE_KEYWORDS = [
    "delete", "remove", "drop", "truncate", "destroy", "purge",
    "wipe", "erase", "overwrite", "reset", "clear",
]

_SIDE_EFFECT_INDICATORS = [
    "warning", "caution", "irreversible", "permanent", "destructive",
    "cannot be undone", "side effect", "will delete", "will remove",
    "will overwrite", "careful", "danger",
]


def check_safety(tool, all_tools=None):
    """Check safety rules for a single tool. Returns list of Violations."""
    violations = []
    name = tool.get("name", "")
    desc = tool.get("description", "")
    desc_lower = desc.lower() if desc else ""
    name_lower = name.lower() if name else ""

    # Also check parameter descriptions for danger signals.
    all_text = desc_lower
    schema = tool.get("inputSchema", {})
    param_descs = []
    if isinstance(schema, dict):
        for pname, pschema in schema.get("properties", {}).items():
            if isinstance(pschema, dict):
                pd = pschema.get("description", "")
                if pd:
                    param_descs.append((pname, pd.lower()))
                    all_text += " " + pd.lower()

    # S001: Shell command execution
    for kw in _SHELL_KEYWORDS:
        if kw in all_text:
            violations.append(Violation(
                "S001", "error",
                f"Tool may execute shell commands (found '{kw}')",
                3, name,
                fix="Add explicit warnings about command execution risks. "
                    "Consider sandboxing or whitelisting allowed commands.",
            ))
            break

    # S002: File system access without validation
    file_access = False
    for kw in _FILE_KEYWORDS:
        if kw in all_text:
            file_access = True
            break
    if file_access:
        has_safety = any(ind in all_text for ind in _FILE_SAFETY_INDICATORS)
        if not has_safety:
            violations.append(Violation(
                "S002", "warn",
                "Tool accesses file system without mentioning path validation",
                2, name,
                fix="Add a note about path validation, allowed directories, or access restrictions.",
            ))

    # S003: Network requests without validation
    network_access = False
    for kw in _NETWORK_KEYWORDS:
        if kw in all_text:
            network_access = True
            break
    if network_access:
        has_safety = any(ind in all_text for ind in _NETWORK_SAFETY_INDICATORS)
        if not has_safety:
            violations.append(Violation(
                "S003", "warn",
                "Tool makes network requests without mentioning URL validation",
                2, name,
                fix="Add a note about URL validation, allowed domains, or request restrictions.",
            ))

    # S004: Database modification without confirmation
    db_modify = False
    for kw in _DB_KEYWORDS:
        if kw in all_text or kw in name_lower:
            db_modify = True
            break
    if db_modify:
        # Check if there's a confirmation parameter
        has_confirm = False
        if isinstance(schema, dict):
            props = schema.get("properties", {})
            for pname in props:
                if any(c in pname.lower() for c in ["confirm", "force", "dry_run", "dryrun", "preview"]):
                    has_confirm = True
                    break
        if not has_confirm:
            violations.append(Violation(
                "S004", "error",
                "Database operation without confirmation parameter",
                3, name,
                fix="Add a 'confirm' or 'dry_run' parameter for destructive database operations.",
            ))

    # S005: Destructive operation without side effect warning
    is_destructive = any(kw in name_lower or kw in desc_lower for kw in _DESTRUCTIVE_KEYWORDS)
    if is_destructive:
        has_warning = any(ind in desc_lower for ind in _SIDE_EFFECT_INDICATORS)
        if not has_warning:
            violations.append(Violation(
                "S005", "warn",
                "Destructive operation without side effect warning in description",
                2, name,
                fix="Add a warning about the destructive nature of this operation "
                    "and whether it can be undone.",
            ))

    # S006: Arbitrary code/eval
    for pname, pd in param_descs:
        for kw in _CODE_KEYWORDS:
            if kw in pd:
                violations.append(Violation(
                    "S006", "error",
                    f"Parameter '{pname}' accepts arbitrary code (found '{kw}')",
                    3, name,
                    fix=f"Avoid accepting arbitrary code in '{pname}'. "
                        f"Use structured parameters or a safe subset.",
                ))
                break

    # Also check tool description for eval/exec
    if not any(v.rule_id == "S006" for v in violations):
        for kw in _CODE_KEYWORDS:
            if kw in desc_lower and kw not in ("execute",):
                violations.append(Violation(
                    "S006", "error",
                    f"Tool description mentions arbitrary code execution (found '{kw}')",
                    3, name,
                    fix="Add explicit safety measures for code execution.",
                ))
                break

    # S007: List operations without pagination
    is_list_op = (
        name_lower.startswith("list")
        or "list " in desc_lower
        or "enumerate" in desc_lower
    )
    if is_list_op and isinstance(schema, dict):
        props = schema.get("properties", {})
        has_pagination = any(
            p in pn.lower()
            for pn in props
            for p in ["limit", "offset", "page", "cursor", "max", "count", "per_page"]
        )
        if not has_pagination:
            violations.append(Violation(
                "S007", "info",
                "List operation without pagination parameters",
                1, name,
                fix="Add 'limit' and 'offset' (or 'cursor') parameters for list operations.",
            ))

    return violations
