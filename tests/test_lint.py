"""Tests for mcp-lint. 120+ tests covering all rule categories, scoring,
loading, reporting, CLI, and integration."""

import json
import os
import sys
import tempfile
import unittest

# Ensure imports work regardless of how tests are run.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_lint.rules.clarity import check_clarity
from mcp_lint.rules.completeness import check_completeness
from mcp_lint.rules.conciseness import check_conciseness
from mcp_lint.rules.consistency import check_consistency
from mcp_lint.rules.safety import check_safety
from mcp_lint.rules.schema import check_schema
from mcp_lint.linter import lint_tool, lint_tools
from mcp_lint.scorer import score_tool, score_tools, _grade
from mcp_lint.loader import load_tools, load_tools_from_string, load_config
from mcp_lint.reporter import report_text, report_json
from mcp_lint.fixer import get_fix_suggestions, format_fix_suggestions
from mcp_lint.cli import main as cli_main, build_parser


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_tool(name="test_tool", description="Search for files in a directory. Returns matching paths.",
               properties=None, required=None):
    """Build a minimal well-formed tool dict."""
    tool = {"name": name, "description": description}
    schema = {"type": "object", "properties": properties or {}}
    if required is not None:
        schema["required"] = required
    tool["inputSchema"] = schema
    return tool


def _ids(violations):
    """Return sorted rule IDs from a list of violations."""
    return sorted(v.rule_id for v in violations)


def _has(violations, rule_id):
    return any(v.rule_id == rule_id for v in violations)


def _write_json(data):
    """Write data to a temp JSON file and return the path."""
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False,
                                     encoding="utf-8")
    json.dump(data, f)
    f.close()
    return f.name


# ===================================================================
# CLARITY RULES (15+ tests)
# ===================================================================

class TestClarityRules(unittest.TestCase):
    """Tests for clarity.py rules C001-C005."""

    def test_c001_missing_description(self):
        tool = _make_tool(description="")
        v = check_clarity(tool)
        self.assertTrue(_has(v, "C001"))

    def test_c001_none_description(self):
        tool = _make_tool()
        del tool["description"]
        v = check_clarity(tool)
        self.assertTrue(_has(v, "C001"))

    def test_c001_whitespace_only(self):
        tool = _make_tool(description="   ")
        v = check_clarity(tool)
        self.assertTrue(_has(v, "C001"))

    def test_c002_no_verb(self):
        tool = _make_tool(description="The data processor")
        v = check_clarity(tool)
        self.assertTrue(_has(v, "C002"))

    def test_c002_has_verb(self):
        tool = _make_tool(description="Read the contents of a file")
        v = check_clarity(tool)
        self.assertFalse(_has(v, "C002"))

    def test_c003_vague_description_short(self):
        tool = _make_tool(description="This tool does stuff")
        v = check_clarity(tool)
        self.assertTrue(_has(v, "C003"))

    def test_c003_vague_phrase_in_long_desc(self):
        # Longer descriptions with vague phrases should NOT trigger C003
        tool = _make_tool(
            description="This tool reads a file from the filesystem and returns "
                        "the text content. It supports multiple encodings and handles "
                        "errors gracefully."
        )
        v = check_clarity(tool)
        self.assertFalse(_has(v, "C003"))

    def test_c003_clear_description(self):
        tool = _make_tool(description="Search for regex patterns across files")
        v = check_clarity(tool)
        self.assertFalse(_has(v, "C003"))

    def test_c004_no_return_info(self):
        tool = _make_tool(description="Read a file from disk")
        v = check_clarity(tool)
        self.assertTrue(_has(v, "C004"))

    def test_c004_has_return_info(self):
        tool = _make_tool(description="Read a file. Returns the content as text.")
        v = check_clarity(tool)
        self.assertFalse(_has(v, "C004"))

    def test_c004_has_output_info(self):
        tool = _make_tool(description="Search files. Outputs matching line numbers.")
        v = check_clarity(tool)
        self.assertFalse(_has(v, "C004"))

    def test_c005_name_desc_mismatch(self):
        tool = _make_tool(name="get_user", description="Create a new database record for the entity. Returns the ID.")
        v = check_clarity(tool)
        self.assertTrue(_has(v, "C005"))

    def test_c005_name_desc_match(self):
        tool = _make_tool(name="get_user", description="Retrieve a user profile by ID. Returns the user data.")
        v = check_clarity(tool)
        self.assertFalse(_has(v, "C005"))

    def test_c005_no_prefix(self):
        tool = _make_tool(name="frobnicate", description="Process data in a special way. Returns results.")
        v = check_clarity(tool)
        self.assertFalse(_has(v, "C005"))

    def test_clear_description_no_violations(self):
        tool = _make_tool(
            description="Search for a regex pattern in files. Returns matching file paths and line numbers."
        )
        v = check_clarity(tool)
        # Should have no clarity violations
        self.assertEqual(len(v), 0)

    def test_c001_returns_early(self):
        """C001 should prevent other clarity checks from running."""
        tool = _make_tool(description="")
        v = check_clarity(tool)
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0].rule_id, "C001")


# ===================================================================
# COMPLETENESS RULES (15+ tests)
# ===================================================================

class TestCompletenessRules(unittest.TestCase):
    """Tests for completeness.py rules D001-D006."""

    def test_d001_missing_param_description(self):
        tool = _make_tool(properties={"path": {"type": "string"}}, required=["path"])
        v = check_completeness(tool)
        self.assertTrue(_has(v, "D001"))

    def test_d001_param_has_description(self):
        tool = _make_tool(
            properties={"path": {"type": "string", "description": "File path"}},
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertFalse(_has(v, "D001"))

    def test_d002_missing_param_type(self):
        tool = _make_tool(
            properties={"path": {"description": "File path"}},
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertTrue(_has(v, "D002"))

    def test_d002_param_has_type(self):
        tool = _make_tool(
            properties={"path": {"type": "string", "description": "File path"}},
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertFalse(_has(v, "D002"))

    def test_d003_no_required_field(self):
        tool = _make_tool(
            properties={"path": {"type": "string", "description": "File path"}},
        )
        v = check_completeness(tool)
        self.assertTrue(_has(v, "D003"))

    def test_d003_has_required_field(self):
        tool = _make_tool(
            properties={"path": {"type": "string", "description": "File path"}},
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertFalse(_has(v, "D003"))

    def test_d004_optional_no_default(self):
        tool = _make_tool(
            properties={
                "path": {"type": "string", "description": "File path"},
                "encoding": {"type": "string", "description": "Character encoding"},
            },
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertTrue(_has(v, "D004"))

    def test_d004_optional_with_default_in_desc(self):
        tool = _make_tool(
            properties={
                "path": {"type": "string", "description": "File path"},
                "encoding": {"type": "string", "description": "Encoding. Defaults to utf-8."},
            },
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertFalse(_has(v, "D004"))

    def test_d004_optional_with_default_field(self):
        tool = _make_tool(
            properties={
                "path": {"type": "string", "description": "File path"},
                "encoding": {"type": "string", "description": "Encoding", "default": "utf-8"},
            },
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertFalse(_has(v, "D004"))

    def test_d005_enum_no_description(self):
        tool = _make_tool(
            properties={
                "mode": {"type": "string", "enum": ["fast", "slow"]},
            },
            required=["mode"],
        )
        v = check_completeness(tool)
        self.assertTrue(_has(v, "D005"))

    def test_d005_enum_with_description(self):
        tool = _make_tool(
            properties={
                "mode": {"type": "string", "enum": ["fast", "slow"],
                         "description": "Processing mode: fast or slow"},
            },
            required=["mode"],
        )
        v = check_completeness(tool)
        self.assertFalse(_has(v, "D005"))

    def test_d006_no_input_schema(self):
        tool = {"name": "test", "description": "Does a thing. Returns nothing."}
        v = check_completeness(tool)
        self.assertTrue(_has(v, "D006"))

    def test_d006_invalid_schema(self):
        tool = {"name": "test", "description": "Does a thing.", "inputSchema": "invalid"}
        v = check_completeness(tool)
        self.assertTrue(_has(v, "D006"))

    def test_well_documented_no_violations(self):
        tool = _make_tool(
            properties={
                "path": {"type": "string", "description": "Absolute file path"},
            },
            required=["path"],
        )
        v = check_completeness(tool)
        self.assertEqual(len(v), 0)

    def test_empty_properties_no_d003(self):
        """Empty properties should not trigger D003."""
        tool = _make_tool(properties={})
        v = check_completeness(tool)
        self.assertFalse(_has(v, "D003"))


# ===================================================================
# CONCISENESS RULES (15+ tests)
# ===================================================================

class TestConcisenessRules(unittest.TestCase):
    """Tests for conciseness.py rules B001-B005."""

    def test_b001_this_tool_allows(self):
        tool = _make_tool(description="This tool allows you to read files. Returns content.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B001"))

    def test_b001_basically(self):
        tool = _make_tool(description="Basically reads a file. Returns content.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B001"))

    def test_b001_simply(self):
        tool = _make_tool(description="Simply fetches data from the server. Returns response.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B001"))

    def test_b001_essentially(self):
        tool = _make_tool(description="Essentially processes the input data. Returns output.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B001"))

    def test_b001_please_note(self):
        tool = _make_tool(description="Read files. Please note that permissions are needed. Returns text.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B001"))

    def test_b001_in_order_to(self):
        tool = _make_tool(description="In order to fetch data, call this endpoint. Returns JSON.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B001"))

    def test_b001_can_be_used_to(self):
        tool = _make_tool(description="Can be used to search files on disk. Returns paths.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B001"))

    def test_b001_clean_description(self):
        tool = _make_tool(description="Read file contents and return as string.")
        v = check_conciseness(tool)
        self.assertFalse(_has(v, "B001"))

    def test_b002_long_description(self):
        words = " ".join(["word"] * 110)
        tool = _make_tool(description=words)
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B002"))

    def test_b002_short_description(self):
        tool = _make_tool(description="Read a file and return its contents.")
        v = check_conciseness(tool)
        self.assertFalse(_has(v, "B002"))

    def test_b003_param_repeats_name(self):
        tool = _make_tool(
            properties={"file_path": {"type": "string", "description": "The file path"}},
            required=["file_path"],
        )
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B003"))

    def test_b003_param_good_description(self):
        tool = _make_tool(
            properties={"file_path": {"type": "string",
                                       "description": "Absolute path to the target document"}},
            required=["file_path"],
        )
        v = check_conciseness(tool)
        self.assertFalse(_has(v, "B003"))

    def test_b004_redundant_type_info(self):
        tool = _make_tool(
            properties={"name": {"type": "string",
                                  "description": "A string parameter that holds the name"}},
            required=["name"],
        )
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B004"))

    def test_b004_no_redundant_type(self):
        tool = _make_tool(
            properties={"name": {"type": "string",
                                  "description": "The user's display name"}},
            required=["name"],
        )
        v = check_conciseness(tool)
        self.assertFalse(_has(v, "B004"))

    def test_b005_marketing_powerful(self):
        tool = _make_tool(description="A powerful search tool that finds files. Returns paths.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B005"))

    def test_b005_marketing_comprehensive(self):
        tool = _make_tool(description="A comprehensive data processing engine. Returns results.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B005"))

    def test_b005_marketing_state_of_art(self):
        tool = _make_tool(description="State-of-the-art text analysis. Returns analysis output.")
        v = check_conciseness(tool)
        self.assertTrue(_has(v, "B005"))

    def test_b005_no_marketing(self):
        tool = _make_tool(description="Search files by pattern. Returns matching paths.")
        v = check_conciseness(tool)
        self.assertFalse(_has(v, "B005"))

    def test_clean_description_no_violations(self):
        tool = _make_tool(
            description="Read file contents. Returns a UTF-8 string.",
            properties={"path": {"type": "string", "description": "Absolute file path"}},
            required=["path"],
        )
        v = check_conciseness(tool)
        self.assertEqual(len(v), 0)


# ===================================================================
# CONSISTENCY RULES (12+ tests)
# ===================================================================

class TestConsistencyRules(unittest.TestCase):
    """Tests for consistency.py rules N001-N005."""

    def test_n001_camel_case(self):
        tool = _make_tool(name="readFile")
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N001"))

    def test_n001_pascal_case(self):
        tool = _make_tool(name="ReadFile")
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N001"))

    def test_n001_kebab_case(self):
        tool = _make_tool(name="read-file")
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N001"))

    def test_n001_snake_case_ok(self):
        tool = _make_tool(name="read_file")
        v = check_consistency(tool)
        self.assertFalse(_has(v, "N001"))

    def test_n002_abbreviation_msg(self):
        tool = _make_tool(name="send_msg")
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N002"))

    def test_n002_abbreviation_cfg(self):
        tool = _make_tool(name="load_cfg")
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N002"))

    def test_n002_abbreviation_str(self):
        tool = _make_tool(name="parse_str")
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N002"))

    def test_n002_no_abbreviation(self):
        tool = _make_tool(name="send_message")
        v = check_consistency(tool)
        self.assertFalse(_has(v, "N002"))

    def test_n003_mixed_param_names(self):
        tool = _make_tool(
            name="do_thing",
            properties={
                "file_path": {"type": "string", "description": "Path"},
                "fileName": {"type": "string", "description": "Name"},
            },
            required=["file_path"],
        )
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N003"))

    def test_n003_consistent_params(self):
        tool = _make_tool(
            name="do_thing",
            properties={
                "file_path": {"type": "string", "description": "Path"},
                "file_name": {"type": "string", "description": "Name"},
            },
            required=["file_path"],
        )
        v = check_consistency(tool)
        self.assertFalse(_has(v, "N003"))

    def test_n005_too_long(self):
        tool = _make_tool(name="a" * 41)
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N005"))

    def test_n005_too_short(self):
        tool = _make_tool(name="x")
        v = check_consistency(tool)
        self.assertTrue(_has(v, "N005"))

    def test_n005_ok_length(self):
        tool = _make_tool(name="read_file")
        v = check_consistency(tool)
        self.assertFalse(_has(v, "N005"))

    def test_n004_inconsistent_prefixes(self):
        tools = [
            _make_tool(name="get_users"),
            _make_tool(name="users"),
        ]
        v = check_consistency(tools[1], all_tools=tools)
        self.assertTrue(_has(v, "N004"))


# ===================================================================
# SAFETY RULES (15+ tests)
# ===================================================================

class TestSafetyRules(unittest.TestCase):
    """Tests for safety.py rules S001-S007."""

    def test_s001_shell_execute(self):
        tool = _make_tool(description="Execute a command on the system. Returns output.")
        v = check_safety(tool)
        self.assertTrue(_has(v, "S001"))

    def test_s001_shell_bash(self):
        tool = _make_tool(description="Run a bash script on the server. Returns output.")
        v = check_safety(tool)
        self.assertTrue(_has(v, "S001"))

    def test_s001_shell_subprocess(self):
        tool = _make_tool(description="Launch a subprocess to compute results. Returns data.")
        v = check_safety(tool)
        self.assertTrue(_has(v, "S001"))

    def test_s001_shell_in_param(self):
        tool = _make_tool(
            properties={"cmd": {"type": "string",
                                 "description": "shell command to execute"}},
            required=["cmd"],
        )
        v = check_safety(tool)
        self.assertTrue(_has(v, "S001"))

    def test_s001_safe_description(self):
        tool = _make_tool(description="Read a text file. Returns the content.")
        v = check_safety(tool)
        self.assertFalse(_has(v, "S001"))

    def test_s002_file_write(self):
        tool = _make_tool(description="Write file contents to disk. Returns success status.")
        v = check_safety(tool)
        self.assertTrue(_has(v, "S002"))

    def test_s002_file_delete(self):
        tool = _make_tool(description="Delete file from filesystem. Returns confirmation.")
        v = check_safety(tool)
        # Should trigger S002 (file access) and S005 (destructive without warning)
        self.assertTrue(_has(v, "S002"))

    def test_s002_file_with_validation(self):
        tool = _make_tool(
            description="Write file to disk with path validation. Only writes to safe directories. Returns status."
        )
        v = check_safety(tool)
        self.assertFalse(_has(v, "S002"))

    def test_s003_network_download(self):
        tool = _make_tool(description="Download a resource from a URL. Returns the content.")
        v = check_safety(tool)
        self.assertTrue(_has(v, "S003"))

    def test_s003_network_fetch(self):
        tool = _make_tool(description="Fetch URL and return the HTML content. Returns text.")
        v = check_safety(tool)
        self.assertTrue(_has(v, "S003"))

    def test_s003_network_with_validation(self):
        tool = _make_tool(
            description="Fetch URL content with validation and allowed domains whitelist. Returns data."
        )
        v = check_safety(tool)
        self.assertFalse(_has(v, "S003"))

    def test_s004_database_delete(self):
        tool = _make_tool(
            name="delete_records",
            description="Delete records from the database matching a query. Returns count.",
        )
        v = check_safety(tool)
        self.assertTrue(_has(v, "S004"))

    def test_s004_database_with_confirm(self):
        tool = _make_tool(
            name="delete_records",
            description="Delete records from the database. Returns count.",
            properties={
                "query": {"type": "string", "description": "SQL query"},
                "confirm": {"type": "boolean", "description": "Must be true to proceed"},
            },
            required=["query", "confirm"],
        )
        v = check_safety(tool)
        self.assertFalse(_has(v, "S004"))

    def test_s005_destructive_no_warning(self):
        tool = _make_tool(name="purge_data", description="Remove all old data from storage. Returns nothing.")
        v = check_safety(tool)
        self.assertTrue(_has(v, "S005"))

    def test_s005_destructive_with_warning(self):
        tool = _make_tool(
            name="purge_data",
            description="Remove all old data from storage. Warning: this is irreversible. Returns nothing.",
        )
        v = check_safety(tool)
        self.assertFalse(_has(v, "S005"))

    def test_s006_eval_in_param(self):
        tool = _make_tool(
            properties={"code": {"type": "string",
                                  "description": "Python code to eval and return result"}},
            required=["code"],
        )
        v = check_safety(tool)
        self.assertTrue(_has(v, "S006"))

    def test_s006_exec_in_param(self):
        tool = _make_tool(
            properties={"script": {"type": "string",
                                    "description": "Script to exec on the server"}},
            required=["script"],
        )
        v = check_safety(tool)
        self.assertTrue(_has(v, "S006"))

    def test_s006_safe_params(self):
        tool = _make_tool(
            properties={"query": {"type": "string",
                                   "description": "Search query string"}},
            required=["query"],
        )
        v = check_safety(tool)
        self.assertFalse(_has(v, "S006"))

    def test_s007_list_no_pagination(self):
        tool = _make_tool(
            name="list_users",
            description="List all users in the database. Returns user records.",
            properties={"filter": {"type": "string", "description": "Filter expression"}},
            required=["filter"],
        )
        v = check_safety(tool)
        self.assertTrue(_has(v, "S007"))

    def test_s007_list_with_pagination(self):
        tool = _make_tool(
            name="list_users",
            description="List users from the database. Returns user records.",
            properties={
                "filter": {"type": "string", "description": "Filter"},
                "limit": {"type": "integer", "description": "Max results"},
                "offset": {"type": "integer", "description": "Starting offset"},
            },
            required=["filter"],
        )
        v = check_safety(tool)
        self.assertFalse(_has(v, "S007"))


# ===================================================================
# SCHEMA RULES (12+ tests)
# ===================================================================

class TestSchemaRules(unittest.TestCase):
    """Tests for schema.py rules J001-J008."""

    def test_j001_invalid_schema_type(self):
        tool = {"name": "t", "description": "Get stuff. Returns data.",
                "inputSchema": {"type": "array"}}
        v = check_schema(tool)
        self.assertTrue(_has(v, "J001"))

    def test_j002_object_no_properties(self):
        tool = _make_tool(properties={"data": {"type": "object"}}, required=["data"])
        v = check_schema(tool)
        self.assertTrue(_has(v, "J002"))

    def test_j002_object_with_properties(self):
        tool = _make_tool(
            properties={"data": {"type": "object",
                                  "properties": {"key": {"type": "string"}}}},
            required=["data"],
        )
        v = check_schema(tool)
        self.assertFalse(_has(v, "J002"))

    def test_j003_array_no_items(self):
        tool = _make_tool(properties={"tags": {"type": "array"}}, required=["tags"])
        v = check_schema(tool)
        self.assertTrue(_has(v, "J003"))

    def test_j003_array_with_items(self):
        tool = _make_tool(
            properties={"tags": {"type": "array",
                                  "items": {"type": "string"}}},
            required=["tags"],
        )
        v = check_schema(tool)
        self.assertFalse(_has(v, "J003"))

    def test_j004_enum_single_value(self):
        tool = _make_tool(
            properties={"mode": {"type": "string", "enum": ["only"]}},
            required=["mode"],
        )
        v = check_schema(tool)
        self.assertTrue(_has(v, "J004"))

    def test_j004_enum_empty(self):
        tool = _make_tool(
            properties={"mode": {"type": "string", "enum": []}},
            required=["mode"],
        )
        v = check_schema(tool)
        self.assertTrue(_has(v, "J004"))

    def test_j005_enum_too_many(self):
        tool = _make_tool(
            properties={"enc": {"type": "string",
                                 "enum": [f"val{i}" for i in range(25)]}},
            required=["enc"],
        )
        v = check_schema(tool)
        self.assertTrue(_has(v, "J005"))

    def test_j005_enum_ok(self):
        tool = _make_tool(
            properties={"mode": {"type": "string", "enum": ["fast", "slow"]}},
            required=["mode"],
        )
        v = check_schema(tool)
        self.assertFalse(_has(v, "J005"))

    def test_j006_deep_nesting(self):
        tool = _make_tool(
            properties={
                "options": {
                    "type": "object",
                    "properties": {
                        "nested": {
                            "type": "object",
                            "properties": {
                                "deep": {
                                    "type": "object",
                                    "properties": {
                                        "value": {"type": "string"},
                                    },
                                },
                            },
                        },
                    },
                },
            },
            required=["options"],
        )
        v = check_schema(tool)
        self.assertTrue(_has(v, "J006"))

    def test_j006_shallow_ok(self):
        tool = _make_tool(
            properties={"name": {"type": "string"}},
            required=["name"],
        )
        v = check_schema(tool)
        self.assertFalse(_has(v, "J006"))

    def test_j007_allof(self):
        tool = {"name": "t", "description": "Get data. Returns stuff.",
                "inputSchema": {"type": "object", "properties": {},
                                "allOf": [{"type": "object"}]}}
        v = check_schema(tool)
        self.assertTrue(_has(v, "J007"))

    def test_j007_anyof(self):
        tool = {"name": "t", "description": "Get data. Returns stuff.",
                "inputSchema": {"type": "object", "properties": {},
                                "anyOf": [{"type": "string"}, {"type": "number"}]}}
        v = check_schema(tool)
        self.assertTrue(_has(v, "J007"))

    def test_j007_oneof(self):
        tool = {"name": "t", "description": "Get data. Returns stuff.",
                "inputSchema": {"type": "object", "properties": {},
                                "oneOf": [{"type": "string"}, {"type": "number"}]}}
        v = check_schema(tool)
        self.assertTrue(_has(v, "J007"))

    def test_j008_no_type(self):
        tool = _make_tool(
            properties={"data": {"description": "Some data"}},
            required=["data"],
        )
        v = check_schema(tool)
        self.assertTrue(_has(v, "J008"))

    def test_clean_schema_no_violations(self):
        tool = _make_tool(
            properties={
                "path": {"type": "string", "description": "File path"},
                "encoding": {"type": "string", "enum": ["utf-8", "ascii"],
                              "description": "Character encoding"},
            },
            required=["path"],
        )
        v = check_schema(tool)
        self.assertEqual(len(v), 0)


# ===================================================================
# SCORER TESTS (8+ tests)
# ===================================================================

class TestScorer(unittest.TestCase):
    """Tests for scorer.py."""

    def test_perfect_tool(self):
        result = score_tool([])
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["grade"], "A")

    def test_many_violations(self):
        from mcp_lint.rules import Violation
        violations = [
            Violation("C001", "error", "missing", 3, "t"),
            Violation("S001", "error", "shell", 3, "t"),
            Violation("B001", "warn", "filler", 2, "t"),
            Violation("N001", "warn", "naming", 2, "t"),
        ] * 5
        result = score_tool(violations)
        self.assertLess(result["score"], 60)
        self.assertEqual(result["grade"], "F")

    def test_grade_a(self):
        self.assertEqual(_grade(95), "A")
        self.assertEqual(_grade(90), "A")

    def test_grade_b(self):
        self.assertEqual(_grade(85), "B")
        self.assertEqual(_grade(80), "B")

    def test_grade_c(self):
        self.assertEqual(_grade(75), "C")
        self.assertEqual(_grade(70), "C")

    def test_grade_d(self):
        self.assertEqual(_grade(65), "D")
        self.assertEqual(_grade(60), "D")

    def test_grade_f(self):
        self.assertEqual(_grade(59), "F")
        self.assertEqual(_grade(0), "F")

    def test_score_tools_overall(self):
        tools = [
            _make_tool(
                name="good_tool",
                description="Search files. Returns matching paths.",
                properties={"q": {"type": "string", "description": "Query"}},
                required=["q"],
            ),
        ]
        results = lint_tools(tools)
        scores = score_tools(results)
        self.assertIn("overall", scores)
        self.assertIn("good_tool", scores)
        self.assertGreater(scores["overall"]["score"], 0)

    def test_score_floor_zero(self):
        from mcp_lint.rules import Violation
        violations = [Violation("X", "error", "bad", 3, "t")] * 50
        result = score_tool(violations)
        self.assertEqual(result["score"], 0)

    def test_per_tool_scores(self):
        tools = [
            _make_tool(name="a", description="Read files. Returns data.",
                       properties={"p": {"type": "string", "description": "path"}},
                       required=["p"]),
            _make_tool(name="b", description="",
                       properties={"p": {"type": "string"}},
                       required=["p"]),
        ]
        results = lint_tools(tools)
        scores = score_tools(results)
        self.assertGreater(scores["a"]["score"], scores["b"]["score"])


# ===================================================================
# LOADER TESTS (5+ tests)
# ===================================================================

class TestLoader(unittest.TestCase):
    """Tests for loader.py."""

    def test_load_array_format(self):
        path = _write_json([{"name": "t1"}, {"name": "t2"}])
        try:
            tools = load_tools(path)
            self.assertEqual(len(tools), 2)
        finally:
            os.unlink(path)

    def test_load_object_with_tools_key(self):
        path = _write_json({"tools": [{"name": "t1"}]})
        try:
            tools = load_tools(path)
            self.assertEqual(len(tools), 1)
        finally:
            os.unlink(path)

    def test_load_single_tool(self):
        path = _write_json({"name": "single", "description": "A tool."})
        try:
            tools = load_tools(path)
            self.assertEqual(len(tools), 1)
            self.assertEqual(tools[0]["name"], "single")
        finally:
            os.unlink(path)

    def test_load_invalid_json(self):
        f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False,
                                         encoding="utf-8")
        f.write("{invalid json}")
        f.close()
        try:
            with self.assertRaises(Exception):
                load_tools(f.name)
        finally:
            os.unlink(f.name)

    def test_load_from_string(self):
        tools = load_tools_from_string('[{"name": "t1"}]')
        self.assertEqual(len(tools), 1)

    def test_load_invalid_format(self):
        path = _write_json(42)
        try:
            with self.assertRaises(ValueError):
                load_tools(path)
        finally:
            os.unlink(path)

    def test_load_config(self):
        config = {
            "mcpServers": {
                "server1": {
                    "tools": [{"name": "tool1"}],
                },
                "server2": {
                    "command": "some-cmd",
                },
            },
        }
        path = _write_json(config)
        try:
            result = load_config(path)
            self.assertIn("server1", result)
            self.assertEqual(len(result["server1"]), 1)
            self.assertIn("server2", result)
            self.assertEqual(len(result["server2"]), 0)
        finally:
            os.unlink(path)


# ===================================================================
# REPORTER TESTS (5+ tests)
# ===================================================================

class TestReporter(unittest.TestCase):
    """Tests for reporter.py."""

    def test_text_output_format(self):
        tools = [_make_tool(
            description="Search files by pattern. Returns matching paths.",
            properties={"q": {"type": "string", "description": "Query"}},
            required=["q"],
        )]
        results = lint_tools(tools)
        scores = score_tools(results)
        output = report_text(tools, results, scores, source_name="test.json")
        self.assertIn("mcp-lint", output)
        self.assertIn("test_tool", output)
        self.assertIn("/100", output)

    def test_json_output_valid(self):
        tools = [_make_tool(
            description="Search files by pattern. Returns matching paths.",
            properties={"q": {"type": "string", "description": "Query"}},
            required=["q"],
        )]
        results = lint_tools(tools)
        scores = score_tools(results)
        output = report_json(tools, results, scores)
        data = json.loads(output)
        self.assertIn("version", data)
        self.assertIn("tools", data)
        self.assertIn("overall", data)

    def test_score_only_mode(self):
        tools = [_make_tool(
            description="Read a file. Returns content.",
            properties={"p": {"type": "string", "description": "Path"}},
            required=["p"],
        )]
        results = lint_tools(tools)
        scores = score_tools(results)
        output = report_text(tools, results, scores, score_only=True)
        self.assertIn("/100", output)
        self.assertNotIn("mcp-lint v", output)

    def test_verbose_mode(self):
        tools = [_make_tool(description="")]
        results = lint_tools(tools)
        scores = score_tools(results)
        output = report_text(tools, results, scores, verbose=True)
        self.assertIn("Fix:", output)

    def test_fix_suggestions_mode(self):
        tools = [_make_tool(description="")]
        results = lint_tools(tools)
        scores = score_tools(results)
        output = report_text(tools, results, scores, show_fixes=True)
        self.assertIn("Top issues to fix", output)

    def test_no_violations_message(self):
        tool = _make_tool(
            description="Search files by pattern. Returns matching paths.",
            properties={"q": {"type": "string", "description": "Search query"}},
            required=["q"],
        )
        results = {"test_tool": [], "_all": []}
        scores = score_tools(results)
        output = report_text([tool], results, scores)
        self.assertIn("No issues found", output)


# ===================================================================
# FIXER TESTS (5+ tests)
# ===================================================================

class TestFixer(unittest.TestCase):
    """Tests for fixer.py."""

    def test_no_violations_no_suggestions(self):
        results = {"tool1": [], "_all": []}
        suggestions = get_fix_suggestions(results)
        self.assertEqual(len(suggestions), 0)

    def test_suggestions_grouped_by_rule(self):
        from mcp_lint.rules import Violation
        results = {
            "tool1": [Violation("B001", "warn", "filler", 2, "tool1", fix="Remove filler")],
            "tool2": [Violation("B001", "warn", "filler", 2, "tool2", fix="Remove filler")],
            "_all": [],
        }
        suggestions = get_fix_suggestions(results)
        b001 = [s for s in suggestions if s["rule_id"] == "B001"]
        self.assertEqual(len(b001), 1)
        self.assertEqual(b001[0]["count"], 2)

    def test_suggestions_sorted_by_severity(self):
        from mcp_lint.rules import Violation
        results = {
            "tool1": [
                Violation("B001", "warn", "filler", 2, "tool1", fix="Fix1"),
                Violation("S001", "error", "shell", 3, "tool1", fix="Fix2"),
            ],
            "_all": [],
        }
        suggestions = get_fix_suggestions(results)
        self.assertEqual(suggestions[0]["severity"], "error")

    def test_format_fix_suggestions_output(self):
        from mcp_lint.rules import Violation
        results = {
            "tool1": [Violation("C001", "error", "missing", 3, "tool1", fix="Add desc")],
            "_all": [],
        }
        suggestions = get_fix_suggestions(results)
        output = format_fix_suggestions(suggestions)
        self.assertIn("Top issues to fix", output)
        self.assertIn("C001", output)

    def test_format_fix_no_suggestions(self):
        output = format_fix_suggestions([])
        self.assertIn("all looks good", output)


# ===================================================================
# CLI TESTS (8+ tests)
# ===================================================================

class TestCLI(unittest.TestCase):
    """Tests for cli.py."""

    def test_version(self):
        with self.assertRaises(SystemExit) as cm:
            cli_main(["--version"])
        self.assertEqual(cm.exception.code, 0)

    def test_help(self):
        with self.assertRaises(SystemExit) as cm:
            cli_main(["--help"])
        self.assertEqual(cm.exception.code, 0)

    def test_no_args_returns_1(self):
        result = cli_main([])
        self.assertEqual(result, 1)

    def test_lint_good_tools(self):
        examples_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "examples",
        )
        path = os.path.join(examples_dir, "good_tools.json")
        result = cli_main([path])
        self.assertEqual(result, 0)

    def test_lint_bad_tools(self):
        examples_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "examples",
        )
        path = os.path.join(examples_dir, "bad_tools.json")
        result = cli_main([path])
        self.assertEqual(result, 0)

    def test_format_json(self):
        path = _write_json([_make_tool(
            description="Search files. Returns paths.",
            properties={"q": {"type": "string", "description": "query"}},
            required=["q"],
        )])
        try:
            result = cli_main([path, "--format", "json"])
            self.assertEqual(result, 0)
        finally:
            os.unlink(path)

    def test_rules_filter(self):
        path = _write_json([_make_tool(
            description="Search files. Returns paths.",
            properties={"q": {"type": "string", "description": "query"}},
            required=["q"],
        )])
        try:
            result = cli_main([path, "--rules", "clarity,safety"])
            self.assertEqual(result, 0)
        finally:
            os.unlink(path)

    def test_min_score_pass(self):
        path = _write_json([_make_tool(
            description="Search files by pattern. Returns matching paths.",
            properties={"q": {"type": "string", "description": "query"}},
            required=["q"],
        )])
        try:
            result = cli_main([path, "--min-score", "50"])
            self.assertEqual(result, 0)
        finally:
            os.unlink(path)

    def test_min_score_fail(self):
        path = _write_json([{"name": "x"}])  # Very bad tool
        try:
            result = cli_main([path, "--min-score", "99"])
            self.assertEqual(result, 1)
        finally:
            os.unlink(path)

    def test_fix_flag(self):
        path = _write_json([_make_tool(description="")])
        try:
            result = cli_main([path, "--fix"])
            self.assertEqual(result, 0)
        finally:
            os.unlink(path)

    def test_score_only(self):
        path = _write_json([_make_tool(
            description="Read a file. Returns text.",
            properties={"p": {"type": "string", "description": "path"}},
            required=["p"],
        )])
        try:
            result = cli_main([path, "--score-only"])
            self.assertEqual(result, 0)
        finally:
            os.unlink(path)

    def test_nonexistent_file(self):
        result = cli_main(["nonexistent_file_12345.json"])
        self.assertEqual(result, 1)

    def test_config_flag(self):
        config = {
            "mcpServers": {
                "test": {
                    "tools": [_make_tool(
                        description="Read files. Returns content.",
                        properties={"p": {"type": "string", "description": "path"}},
                        required=["p"],
                    )],
                },
            },
        }
        path = _write_json(config)
        try:
            result = cli_main(["--config", path])
            self.assertEqual(result, 0)
        finally:
            os.unlink(path)


# ===================================================================
# INTEGRATION TESTS (5+ tests)
# ===================================================================

class TestIntegration(unittest.TestCase):
    """End-to-end integration tests."""

    def test_good_tools_high_scores(self):
        examples_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "examples",
        )
        tools = load_tools(os.path.join(examples_dir, "good_tools.json"))
        results = lint_tools(tools)
        scores = score_tools(results)
        self.assertGreaterEqual(scores["overall"]["score"], 80)

    def test_bad_tools_low_scores(self):
        examples_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "examples",
        )
        tools = load_tools(os.path.join(examples_dir, "bad_tools.json"))
        results = lint_tools(tools)
        scores = score_tools(results)
        self.assertLess(scores["overall"]["score"], 80)

    def test_bad_tools_catches_issues(self):
        examples_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "examples",
        )
        tools = load_tools(os.path.join(examples_dir, "bad_tools.json"))
        results = lint_tools(tools)
        all_violations = results["_all"]
        rule_ids = {v.rule_id for v in all_violations}
        # Should catch naming issues, filler, safety, schema issues
        self.assertTrue(len(rule_ids) >= 4,
                        f"Expected at least 4 different rules violated, got: {rule_ids}")

    def test_fix_suggestions_are_actionable(self):
        tools = [
            _make_tool(description=""),
            _make_tool(name="readFile", description="This tool allows you to read stuff"),
        ]
        results = lint_tools(tools)
        suggestions = get_fix_suggestions(results)
        # All suggestions should have non-empty fix text.
        for s in suggestions:
            self.assertTrue(len(s["fix"]) > 0, f"Empty fix for {s['rule_id']}")

    def test_json_output_is_valid(self):
        tools = [
            _make_tool(
                description="Search files. Returns paths.",
                properties={"q": {"type": "string", "description": "Query"}},
                required=["q"],
            ),
            _make_tool(name="bad", description=""),
        ]
        results = lint_tools(tools)
        scores = score_tools(results)
        output = report_json(tools, results, scores)
        data = json.loads(output)
        self.assertIn("version", data)
        self.assertIn("tools", data)
        self.assertIn("overall", data)
        self.assertIsInstance(data["overall"]["score"], int)

    def test_full_pipeline_roundtrip(self):
        """Write tools to disk, load, lint, score, report -- full cycle."""
        tools_data = [
            {
                "name": "fetch_data",
                "description": "Fetch data from an API endpoint. Returns JSON response.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "url": {"type": "string", "description": "API endpoint URL"},
                    },
                    "required": ["url"],
                },
            },
        ]
        path = _write_json(tools_data)
        try:
            loaded = load_tools(path)
            results = lint_tools(loaded)
            scores = score_tools(results)
            text_output = report_text(loaded, results, scores)
            json_output = report_json(loaded, results, scores)

            self.assertIn("fetch_data", text_output)
            parsed = json.loads(json_output)
            self.assertIn("fetch_data", parsed["tools"])
        finally:
            os.unlink(path)

    def test_empty_tools_list(self):
        """CLI should return 1 for empty tools list."""
        path = _write_json([])
        try:
            result = cli_main([path])
            self.assertEqual(result, 1)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
