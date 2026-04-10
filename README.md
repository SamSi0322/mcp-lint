# mcp-lint

[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](https://github.com/mcp-lint/mcp-lint)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](#)

**ESLint for MCP servers. Lint your tool definitions before shipping.**

Catch quality issues, security risks, and protocol violations in your MCP tool
definitions with a single command. No dependencies, no configuration required.

---

## The Problem

The Model Context Protocol is everywhere -- over 2,600 MCP server implementations
and counting -- but there is no enforced quality standard for tool definitions.
The consequences are measurable:

- **97.1%** of MCP tool descriptions contain at least one quality "smell"
  (Feb 2026 academic study)
- **56%** of tool descriptions fail to clearly state the tool's purpose
- **66%** of MCP servers have at least one security finding
- Fixing description quality improves agent task success by **5.85 percentage
  points** on average
- LLMs rely on tool descriptions to decide *which* tool to call and *how* --
  a vague or incorrect description silently degrades every agent built on top
  of your server

`mcp-lint` gives you a fast, offline, zero-dependency linter that catches these
problems before they reach production.

---

## What It Checks

30 rules across 6 categories:

### Clarity -- Does the description clearly state what the tool does?

| Rule | Description |
|------|-------------|
| C001 | Missing tool description |
| C002 | Description doesn't explain what the tool does (no action verb) |
| C003 | Description is ambiguous (uses vague phrases without action) |
| C004 | Description doesn't mention return value or behavior |
| C005 | Tool name doesn't match description action verb |

### Completeness -- Are all parameters documented?

| Rule | Description |
|------|-------------|
| D001 | Parameter missing description |
| D002 | Parameter missing type |
| D003 | Required field not set on inputSchema |
| D004 | Optional parameter has no default documented |
| D005 | Enum parameter has no description of what values mean |
| D006 | No inputSchema defined |

### Conciseness -- Is the description free of filler and redundancy?

| Rule | Description |
|------|-------------|
| B001 | Description contains filler phrases |
| B002 | Description is excessively long (>100 words) |
| B003 | Parameter description repeats the parameter name |
| B004 | Redundant type information in description |
| B005 | Description contains marketing language |

### Consistency -- Do naming conventions follow patterns?

| Rule | Description |
|------|-------------|
| N001 | Tool name not snake_case |
| N002 | Tool name uses abbreviations |
| N003 | Parameter names inconsistent (mix of camelCase and snake_case) |
| N004 | Inconsistent naming across tools (some use prefix, others don't) |
| N005 | Tool name too long (>40 chars) or too short (<3 chars) |

### Safety -- Are dangerous patterns flagged?

| Rule | Description |
|------|-------------|
| S001 | Tool executes shell commands |
| S002 | File system access without path validation warning |
| S003 | Network requests without URL validation |
| S004 | Database modification without confirmation parameter |
| S005 | Destructive operation without side-effect warning |
| S006 | Parameter accepts arbitrary code / eval |
| S007 | List operation without pagination parameters |

### Schema -- Is the JSON Schema correct and LLM-friendly?

| Rule | Description |
|------|-------------|
| J001 | inputSchema is not a valid JSON Schema object |
| J002 | Property type 'object' has no properties defined |
| J003 | Array type has no items defined |
| J004 | Enum has fewer than 2 values |
| J005 | Enum has more than 20 values |
| J006 | Deeply nested schema (>3 levels) |
| J007 | Schema uses allOf/anyOf/oneOf (complex for LLMs) |
| J008 | Property has no type defined |

---

## Quick Start

```bash
pip install mcp-lint
```

Lint a tool definitions file:

```bash
mcp-lint tools.json
```

Lint an MCP client config (e.g., Claude Desktop):

```bash
mcp-lint --config claude_desktop_config.json
```

---

## Example Output

Given `examples/bad_tools.json` containing three intentionally flawed tools:

```
$ mcp-lint examples/bad_tools.json --verbose

mcp-lint v0.1.0 -- MCP Tool Quality Linter
===========================================

Linting: bad_tools.json (3 tools)

  readTheFile ............................... 73/100 [C]
    N001 [warn] Tool name 'readTheFile' is not snake_case
      Fix: Rename to snake_case: 'read_the_file'
    B001 [warn] Description contains filler: 'basically', 'simply', 'essentially'
      Fix: Remove filler phrases and start with a direct action verb.
    B002 [warn] Description is 103 words (max recommended: 100)
      Fix: Shorten the description to under 100 words.
    B005 [warn] Description contains marketing language: 'powerful', 'comprehensive'
      Fix: Remove marketing buzzwords. Describe what the tool actually does.
    D001 [warn] Parameter 'file_path' has no description
      Fix: Add a 'description' to parameter 'file_path' explaining what it does.
    D005 [info] Enum parameter 'enc' has no description of what values mean
      Fix: Add a description to 'enc' explaining what each enum value does.
    J005 [warn] Property 'enc' has 21 enum values (max recommended: 20)
      Fix: Consider using a description instead of a large enum.

  x ........................................... 47/100 [F]
    C001 [error] Missing tool description
      Fix: Add a description that clearly states what the tool does.
    N005 [warn] Tool name is 1 chars (min recommended: 3)
      Fix: Use a more descriptive name (at least 3 characters).
    S001 [error] Tool may execute shell commands (found 'shell command')
      Fix: Add explicit warnings about command execution risks.
    D004 [info] Optional parameter 'workDir' -- default value not documented
      Fix: Document the default value for 'workDir' in its description.
    J008 [warn] Property 'workDir' has no type defined
      Fix: Add a 'type' to property 'workDir'.

  super_advanced_multi_purpose_data_processing.. 57/100 [F]
    C004 [info] Description doesn't mention return value or behavior
      Fix: Add what the tool returns.
    N005 [warn] Tool name is 58 chars (max recommended: 40)
      Fix: Shorten the tool name to under 40 characters.
    B005 [warn] Description contains marketing language: 'advanced'
      Fix: Remove marketing buzzwords. Describe what the tool actually does.
    D001 [warn] Parameter 'data' has no description
      Fix: Add a 'description' to parameter 'data' explaining what it does.
    J002 [warn] Property 'data' is type 'object' but has no properties defined
      Fix: Define 'properties' for the object 'data'.
    J006 [warn] Schema nesting depth: 4 at 'options.nested.deep.value' (max: 3)
      Fix: Flatten the schema to reduce nesting depth for LLM compatibility.
    J003 [warn] Property 'items' is type 'array' but has no 'items' defined
      Fix: Define 'items' for the array 'items' to specify element type.
    J008 [warn] Property 'meta' has no type defined
      Fix: Add a 'type' to property 'meta'.

===========================================
Overall Score: 59/100 [F]
  Errors: 3 | Warnings: 18 | Info: 4
```

---

## Scoring

Each tool starts at **100 points**. Violations are deducted based on severity:

| Severity | Penalty | Meaning |
|----------|---------|---------|
| error    | -3      | Serious issue -- missing description, shell injection risk |
| warning  | -2      | Quality problem -- filler text, missing types, bad naming |
| info     | -1      | Suggestion -- missing return info, undocumented defaults |

The final score maps to a letter grade:

| Grade | Score Range |
|-------|-------------|
| A     | 90 -- 100   |
| B     | 80 -- 89    |
| C     | 70 -- 79    |
| D     | 60 -- 69    |
| F     | 0 -- 59     |

The **overall score** is the average of all individual tool scores.

---

## CLI Reference

```
usage: mcp-lint [-h] [--version] [--config PATH] [--verbose] [--rules CATEGORIES]
                [--format {text,json}] [--fix] [--score-only] [--min-score N]
                [file]
```

| Flag | Description |
|------|-------------|
| `file` | Path to a JSON file containing MCP tool definitions |
| `--version` | Print version and exit |
| `--config PATH` | Path to an MCP client config file (e.g., `claude_desktop_config.json`) |
| `-v`, `--verbose` | Show detailed output with fix suggestions per violation |
| `--rules CATEGORIES` | Comma-separated list of rule categories to check (`clarity,completeness,conciseness,consistency,safety,schema`) |
| `--format {text,json}` | Output format (default: `text`) |
| `--fix` | Show fix suggestions at the end of the report |
| `--score-only` | Print only the score line (e.g., `72/100 [C]`) |
| `--min-score N` | Exit with code 1 if the overall score is below N |

### Examples

Lint only safety and schema rules:

```bash
mcp-lint tools.json --rules safety,schema
```

Get JSON output for programmatic consumption:

```bash
mcp-lint tools.json --format json
```

Quick score check:

```bash
mcp-lint tools.json --score-only
# 72/100 [C]
```

---

## CI Integration

Use `--min-score` to fail your CI pipeline when tool quality drops below a
threshold:

```yaml
# GitHub Actions
- name: Lint MCP tools
  run: mcp-lint tools.json --min-score 70
```

```yaml
# GitLab CI
lint-mcp:
  script:
    - pip install mcp-lint
    - mcp-lint tools.json --min-score 70
```

The command exits with code 1 when the score is below the threshold, and code 0
otherwise. Pair with `--format json` for machine-readable output in CI dashboards.

---

## Python API

Use `mcp-lint` programmatically for custom integrations, test suites, or
build scripts:

```python
from mcp_lint.loader import load_tools
from mcp_lint.linter import lint_tools
from mcp_lint.scorer import score_tools

# Load tool definitions from a JSON file
tools = load_tools("tools.json")

# Lint all tools (returns dict: tool_name -> list of Violations)
results = lint_tools(tools)

# Score the results
scores = score_tools(results)

# Check overall score
overall = scores["overall"]
print(f"Score: {overall['score']}/100 [{overall['grade']}]")
print(f"Errors: {overall['errors']}, Warnings: {overall['warnings']}")

# Inspect individual tool results
for tool in tools:
    name = tool["name"]
    for violation in results[name]:
        print(f"  {violation.rule_id} [{violation.severity}] {violation.message}")
```

Lint a single tool dict directly:

```python
from mcp_lint.linter import lint_tool

tool = {
    "name": "get_user",
    "description": "Retrieve a user by ID. Returns the user object.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {"type": "string", "description": "The user's unique ID"}
        },
        "required": ["user_id"],
    },
}

violations = lint_tool(tool)
# [] -- no issues
```

Run only specific categories:

```python
results = lint_tools(tools, categories=["safety", "schema"])
```

---

## License

MIT
