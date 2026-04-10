"""Rule registry for mcp-lint."""

from mcp_lint.rules.base import Violation

from mcp_lint.rules.clarity import CLARITY_RULES, check_clarity
from mcp_lint.rules.completeness import COMPLETENESS_RULES, check_completeness
from mcp_lint.rules.conciseness import CONCISENESS_RULES, check_conciseness
from mcp_lint.rules.consistency import CONSISTENCY_RULES, check_consistency
from mcp_lint.rules.safety import SAFETY_RULES, check_safety
from mcp_lint.rules.schema import SCHEMA_RULES, check_schema

ALL_RULES = {
    **CLARITY_RULES,
    **COMPLETENESS_RULES,
    **CONCISENESS_RULES,
    **CONSISTENCY_RULES,
    **SAFETY_RULES,
    **SCHEMA_RULES,
}

CATEGORY_CHECKERS = {
    "clarity": check_clarity,
    "completeness": check_completeness,
    "conciseness": check_conciseness,
    "consistency": check_consistency,
    "safety": check_safety,
    "schema": check_schema,
}

ALL_CATEGORIES = list(CATEGORY_CHECKERS.keys())
