"""Conciseness rules: Is the description free of filler and redundancy?"""

import re

from mcp_lint.rules.base import Violation

CONCISENESS_RULES = {
    "B001": "Description contains filler phrases",
    "B002": "Description is excessively long",
    "B003": "Parameter description repeats the parameter name",
    "B004": "Redundant type information in description",
    "B005": "Description contains marketing language",
}

_FILLER_PHRASES = [
    "this tool allows you to",
    "this tool lets you",
    "this function",
    "use this to",
    "you can use this tool to",
    "you can use this to",
    "can be used to",
    "is used for",
    "allows you to",
    "lets you",
    "in order to",
    "for the purpose of",
    "please note that",
    "important:",
    "note:",
    "basically",
    "simply",
    "essentially",
    "actually",
    "various",
    "multiple",
    "different kinds of",
]

_MARKETING_WORDS = [
    "powerful",
    "comprehensive",
    "state-of-the-art",
    "cutting-edge",
    "revolutionary",
    "next-generation",
    "best-in-class",
    "world-class",
    "enterprise-grade",
    "robust",
    "seamless",
    "blazing fast",
    "lightning fast",
    "incredibly",
    "amazing",
    "awesome",
    "fantastic",
    "ultimate",
    "advanced",
    "innovative",
]

_TYPE_REDUNDANCY_PATTERNS = [
    r"string (?:type )?(?:parameter|value|field|argument|input)",
    r"(?:a |the )?number (?:type )?(?:parameter|value|field|argument|input)",
    r"(?:a |the )?boolean (?:type )?(?:parameter|value|field|argument|input)",
    r"(?:a |the )?integer (?:type )?(?:parameter|value|field|argument|input)",
    r"(?:a |the )?array (?:type )?(?:parameter|value|field|argument|input)",
    r"(?:a |the )?object (?:type )?(?:parameter|value|field|argument|input)",
    r"type (?:is |of )(?:string|number|boolean|integer|array|object)",
]

_MAX_WORDS = 100


def check_conciseness(tool, all_tools=None):
    """Check conciseness rules for a single tool. Returns list of Violations."""
    violations = []
    name = tool.get("name", "")
    desc = tool.get("description", "")

    if desc:
        desc_lower = desc.lower()

        # B001: Filler phrases
        found_fillers = []
        for phrase in _FILLER_PHRASES:
            if phrase in desc_lower:
                found_fillers.append(phrase)
        if found_fillers:
            display = ", ".join(repr(f) for f in found_fillers[:3])
            more = f" (+{len(found_fillers)-3} more)" if len(found_fillers) > 3 else ""
            violations.append(Violation(
                "B001", "warn",
                f"Description contains filler: {display}{more}",
                2, name,
                fix="Remove filler phrases and start with a direct action verb.",
            ))

        # B002: Excessively long
        word_count = len(desc.split())
        if word_count > _MAX_WORDS:
            violations.append(Violation(
                "B002", "warn",
                f"Description is {word_count} words (max recommended: {_MAX_WORDS})",
                2, name,
                fix=f"Shorten the description to under {_MAX_WORDS} words. "
                    f"Focus on what the tool does and what it returns.",
            ))

        # B005: Marketing language
        found_marketing = []
        for word in _MARKETING_WORDS:
            if word in desc_lower:
                found_marketing.append(word)
        if found_marketing:
            display = ", ".join(repr(w) for w in found_marketing[:3])
            violations.append(Violation(
                "B005", "warn",
                f"Description contains marketing language: {display}",
                2, name,
                fix="Remove marketing buzzwords. Describe what the tool actually does.",
            ))

    # Check parameter descriptions
    schema = tool.get("inputSchema", {})
    if isinstance(schema, dict):
        properties = schema.get("properties", {})
        for param_name, param_schema in properties.items():
            if not isinstance(param_schema, dict):
                continue
            param_desc = param_schema.get("description", "")
            if not param_desc:
                continue

            param_desc_lower = param_desc.lower()

            # B003: Param description repeats param name
            # e.g., param "file_path" with desc "The file path"
            name_words = set(param_name.lower().replace("_", " ").split())
            desc_content = set(
                w for w in param_desc_lower.split()
                if w not in ("the", "a", "an", "of", "to", "for", "is")
            )
            # Only flag when the description is short AND essentially just the
            # param name (overlap covers all name words AND most content words).
            if len(param_desc.split()) <= 4 and desc_content:
                overlap = name_words & desc_content
                if (
                    overlap
                    and len(overlap) >= len(name_words)
                    and len(overlap) >= len(desc_content) * 0.75
                ):
                    violations.append(Violation(
                        "B003", "warn",
                        f"Parameter '{param_name}' description just repeats the name: "
                        f"{param_desc!r}",
                        2, name,
                        fix=f"Provide a more descriptive explanation for '{param_name}'.",
                    ))

            # B004: Redundant type info
            for pattern in _TYPE_REDUNDANCY_PATTERNS:
                if re.search(pattern, param_desc_lower):
                    violations.append(Violation(
                        "B004", "info",
                        f"Parameter '{param_name}' description has redundant type information",
                        1, name,
                        fix=f"Remove type references from '{param_name}' description — "
                            f"the type is already in the schema.",
                    ))
                    break

    return violations
