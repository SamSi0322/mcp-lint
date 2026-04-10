"""Clarity rules: Does the description clearly state what the tool does?"""

import re

from mcp_lint.rules.base import Violation

CLARITY_RULES = {
    "C001": "Missing tool description",
    "C002": "Description doesn't explain what the tool does (no verb)",
    "C003": "Description is ambiguous (uses vague phrases without action)",
    "C004": "Description doesn't mention return value/behavior",
    "C005": "Tool name doesn't match description action verb",
}

# Common action verbs that indicate the description states a purpose.
_ACTION_VERBS = {
    "read", "write", "create", "delete", "update", "get", "set", "list",
    "search", "find", "fetch", "send", "receive", "parse", "format",
    "convert", "generate", "build", "compile", "run", "execute", "start",
    "stop", "open", "close", "add", "remove", "insert", "append",
    "check", "validate", "verify", "test", "query", "filter", "sort",
    "count", "calculate", "compute", "transform", "process", "extract",
    "upload", "download", "move", "copy", "rename", "merge", "split",
    "encode", "decode", "encrypt", "decrypt", "hash", "sign",
    "connect", "disconnect", "subscribe", "unsubscribe", "publish",
    "log", "monitor", "track", "record", "save", "load", "export",
    "import", "install", "deploy", "configure", "initialize", "reset",
    "clear", "flush", "sync", "refresh", "return", "resolve", "reject",
    "notify", "alert", "broadcast", "scan", "analyze", "inspect",
    "approve", "deny", "grant", "revoke", "enable", "disable",
    "retrieve", "store", "modify", "replace", "patch", "put",
}

_VAGUE_PHRASES = [
    "this tool", "you can", "use this", "this function",
    "this is", "it is", "it can", "tool for",
    "a tool", "used for various", "general purpose",
    "multi-purpose", "multipurpose",
]

_RETURN_INDICATORS = [
    "return", "returns", "output", "outputs", "result",
    "produces", "yields", "gives", "provides", "responds",
    "response", "sends back", "emits",
]

# Mapping from name prefixes to expected description verbs.
_NAME_VERB_MAP = {
    "get": {"get", "retrieve", "fetch", "return", "read", "find", "look", "load", "list", "query"},
    "set": {"set", "update", "assign", "write", "change", "modify", "configure", "store"},
    "create": {"create", "make", "generate", "build", "add", "new", "insert", "produce"},
    "delete": {"delete", "remove", "destroy", "drop", "erase", "clear", "purge"},
    "update": {"update", "modify", "change", "edit", "patch", "alter", "revise", "set"},
    "list": {"list", "get", "retrieve", "fetch", "return", "enumerate", "show", "find", "query"},
    "search": {"search", "find", "query", "look", "scan", "filter", "match", "locate"},
    "send": {"send", "transmit", "dispatch", "deliver", "post", "push", "emit", "notify"},
    "read": {"read", "get", "retrieve", "fetch", "load", "return", "open", "access"},
    "write": {"write", "save", "store", "output", "create", "put", "record"},
    "run": {"run", "execute", "start", "launch", "invoke", "perform", "trigger"},
    "execute": {"execute", "run", "invoke", "perform", "launch", "trigger"},
}


def check_clarity(tool, all_tools=None):
    """Check clarity rules for a single tool. Returns list of Violations."""
    violations = []
    name = tool.get("name", "")
    desc = tool.get("description", "")

    # C001: Missing description
    if not desc or not desc.strip():
        violations.append(Violation(
            "C001", "error",
            "Missing tool description",
            3, name,
            fix="Add a description that clearly states what the tool does and what it returns.",
        ))
        return violations  # Can't check further without a description.

    desc_lower = desc.lower().strip()
    desc_words = re.findall(r"[a-z]+", desc_lower)

    # C002: No action verb
    has_verb = any(w in _ACTION_VERBS for w in desc_words)
    if not has_verb:
        violations.append(Violation(
            "C002", "warn",
            "Description doesn't explain what the tool does (no action verb found)",
            2, name,
            fix="Start the description with an action verb like 'Read', 'Create', 'Search', etc.",
        ))

    # C003: Vague/ambiguous description
    vague_found = []
    for phrase in _VAGUE_PHRASES:
        if phrase in desc_lower:
            vague_found.append(phrase)
    # Only flag if the description is primarily vague (short + vague, or multiple vague phrases)
    if vague_found and len(desc_words) < 15:
        violations.append(Violation(
            "C003", "warn",
            f"Description is ambiguous, uses vague phrases: {', '.join(repr(p) for p in vague_found[:3])}",
            2, name,
            fix="Remove vague phrases and directly state the tool's action and purpose.",
        ))

    # C004: No return value mentioned
    has_return_info = any(ind in desc_lower for ind in _RETURN_INDICATORS)
    if not has_return_info:
        violations.append(Violation(
            "C004", "info",
            "Description doesn't mention return value or behavior",
            1, name,
            fix="Add what the tool returns, e.g. 'Returns the file contents as a string.'",
        ))

    # C005: Name/description mismatch
    if name:
        name_prefix = name.lower().split("_")[0] if "_" in name else name.lower()
        if name_prefix in _NAME_VERB_MAP:
            expected_verbs = _NAME_VERB_MAP[name_prefix]
            if not any(v in desc_words for v in expected_verbs):
                violations.append(Violation(
                    "C005", "warn",
                    f"Tool name starts with '{name_prefix}' but description doesn't use a matching verb "
                    f"(expected one of: {', '.join(sorted(expected_verbs)[:5])})",
                    2, name,
                    fix=f"Align the description with the tool name: if the name says '{name_prefix}', "
                        f"the description should use a matching verb.",
                ))

    return violations
